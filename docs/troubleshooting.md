# 疑难排查记录

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

## 🧪 疑难排查记录

> FinaSU 专属问题（管理器配对、NoMount 元模块、SUSFS 隐藏规则、共享设置被外部修改、`adb shell su` 不可用等）见 [FinaSU 使用指南](finasu.md)。

这一节记录迁移到 SukiSU + SUSFS 过程中真实踩过的问题，方便以后对照日志排查。

### 1. 模块 WebUI 白屏（SUSFS 开启后）

**现象**

- 不开 SUSFS 的 SukiSU 内核：模块 WebUI 正常。
- 开 SUSFS 后：管理器能打开、root 授权正常，但点开任意模块 WebUI 是纯白屏。
- 不是 WebUI 资源缺失，也不是管理器包名/签名问题。

**排查过程**

1. `adb shell dumpsys activity activities` 确认 WebUI Activity 已启动，intent 是 `ksu://webui?id=...&token=...`，root 也授权成功（`allow root for: 10215`）。
2. `adb logcat` 过滤 `SuFilePathHandler` / `avc: denied` / `WebView`，发现 WebUI 打开瞬间出现：

   ```
   E/SELinux ( 8382): selinux_android_setcontext: Error setting context for app with
       uid 99002, seinfo default:targetSdkVersion=36:partition=product:complete: Invalid argument
   F/webview_zygote( 8382): JNI FatalError called: ...
   ```

   即 WebView 的沙箱渲染进程（`isolated_app`，uid 9900x）在 `webview_zygote` 里 `setcon` 失败（`EINVAL`），渲染进程直接 abort → 白屏。
3. 对比两个内核的 `.config`：无 SUSFS 版是官方 `main` 驱动；SUSFS 版是 `builtin-new` + `CONFIG_KSU_SUSFS_INLINE_HOOK=y`。
4. 读 SUSFS 补丁源码，定位到 `security/selinux/hooks.c` 里的 `handle_selinux_setprocattr()`：它对**所有 uid >= 10000** 的 `current` 写入都改走 `susfs_selinux_setprocattr()`。
5. 读 `susfs_security_context_to_sid()` 的重复实现，发现类型查找里调用 `susfs_is_sus_type_rcu()`：

   ```c
   bool susfs_is_sus_type_rcu(u32 type_value) {
       struct st_susfs_sus_type_hlist *entry = NULL;
       hash_for_each_possible_rcu(SUS_TYPE_HLIST, entry, node, type_value) {
           return true;      // ← 只比哈希桶，从来没比 type_value
       }
       return false;
   }
   ```

**根因**

`SUS_TYPE_HLIST` 里存了 `ksu`、`ksu_file` 这些动态创建的 type。`hash_for_each_possible_rcu()` 会把**同一个哈希桶里的任意 entry**都遍历出来，而这个函数直接 `return true`，没有比较 key。于是只要 `isolated_app` 的 type 值和某个敏感 type 撞桶，它就被误判成“敏感类型”，`susfs_security_context_to_sid()` 返回 `-EINVAL`，`setcon` 失败，渲染进程 abort。

这也解释了为什么行为是**确定性的**：type 值由策略决定，每次开机都一样。

**修复**

构建时自动打两处补丁（`build.yml` 的 `Fix SUSFS setprocattr...` 步骤）：

1. `susfs_is_sus_type_rcu()` 增加真实比较：

   ```c
   struct st_susfs_sus_type_hlist {
       struct hlist_node node;
       u32 type_value;          // 新增
   };

   hash_for_each_possible_rcu(SUS_TYPE_HLIST, entry, node, type_value) {
       if (entry->type_value == type_value)
           return true;
   }
   ```

2. 兜底：SUSFS 路径对普通 app 的 `setcon` 返回 `EINVAL` 时，回退到内核原生 `selinux_setprocattr()`，并打一条可检索的日志：

   ```c
   ret = susfs_selinux_setprocattr(name, value, size);
   if (ret != -EINVAL)
       return ret;
   pr_info_ratelimited("susfs: setprocattr EINVAL fallback uid=%u ctx='%.*s'\n", ...);
   return selinux_setprocattr(name, value, size);
   ```

   回退不会放开越权转换：SELinux 仍会检查 `PROCESS__DYNTRANSITION`。

**验证**

- `boot.img` 里能搜到 `setprocattr EINVAL fallback` 字符串（确认补丁进了编译产物）。
- 刷入后 `webview_zygote` 与 `sandboxed_process0`（uid 99000）存活，`selinux_android_setcontext` 错误 0 条。
- **`EINVAL fallback` 命中 0 次** → 说明第 1 个修复（哈希比较）已经把问题从根上解决，回退只是保险。
- 截图确认 WebUI 完整渲染；重启后复测仍然正常。

**经验**

- WebView 白屏优先看 `selinux_android_setcontext` 和 `webview_zygote`，不要先怀疑 WebUI 资源或管理器签名。
- SUSFS 的 `setprocattr` 替换是对**所有 app uid** 生效的，影响面比想象大。
- 判断“是不是 SUSFS 引起”的最快方法是编一版 `enable_susfs=false` 对比。

### 2. 构建期踩过的坑

| 问题 | 现象 | 处理 |
| --- | --- | --- |
| Make 里塞括号 | `compat.mk: invalid syntax in conditional` | `$(shell grep -q "avc_has_perm(struct selinux_state" ...)` 里的 `(` 会被 Make 当成函数括号；改成不含括号的探测串 |
| 6.6.144 的 SELinux 探测 | `struct selinux_state` 还在，但 `avc_has_perm()` 已不再接收它 | 探测点改为 `avc_has_perm(struct selinux_state`（`security/selinux/include/avc.h`） |
| SUSFS 补丁 hunk 冲突 | `patch` 步骤直接失败 | patch 步骤 `set -e`，失败即停，不会产出半成品；升级内核时先跑一次验证 |
| 版本串多 `+` | `uname -r` 和官方不一致，模块 vermagic 不匹配 | 检出后 `rm -rf .git`，并显式传 `KERNELRELEASE` |
| 缺 BTF | 卡一加 logo | 配置必须从官方 `boot.img` 提取，不能用仓库里的 `device.config` |

### 3. 启动日志里的三类良性告警（pmic / fsck / eBPF）

真机日志里最常见的三条都不是故障，完整判定见 [`docs/known-logs.md`](known-logs.md)。

#### 3.1 `pmic_arb_wait_for_done`

```
spmi spmi-0: pmic_arb_wait_for_done: 0xd 0x104: transaction failed (0x3)
WARNING: CPU: 6 PID: 81 at drivers/spmi/spmi-pmic-arb.c:312
pmic-spmi: probe of 0-0d failed with error -5
```

- **含义**：设备树里的 `qcom,spmi-pmic` 节点（SPMI 从地址 0x04 / 0x0d）没有响应，通用驱动读 revision 超时后打 `WARN`，probe 返回 `-EIO`。
- **来源**：`spmi_pmic_arb` / `qcom_spmi_pmic` 是 `vendor_dlkm` 里的原厂模块，我们只编译 `Image`，没动它们；`.config` 也来自官方 `boot.img`（`CONFIG_MFD_SPMI_PMIC=m`）。官方 stock boot 同样会打印。
- **影响**：无。充电、电量、温度、振动等走 `qti_pmic_glink` / `qcom_spmi_adc5_gen3` 等驱动，功能正常；触发它的那次启动会额外置 `W` taint。
- **处理**：忽略。不建议为消掉它去关 `CONFIG_MFD_SPMI_PMIC` 或删 DT 节点。

#### 3.2 `fsck.f2fs` 的 linker 警告

```
fsck.f2fs: linker: Warning: failed to find generated linker configuration from "/linkerconfig/ld.config.txt"
fsck.f2fs: Info: No error was reported
```

- **含义**：`fsck.f2fs` 是动态链接的 Android 程序，init / fs_mgr 在启动早期或独立 mount namespace 里调用它时，`/linkerconfig/ld.config.txt` 还没生成/不可见，bootstrap linker 回退到默认路径。
- **影响**：无，属于 AOSP 自带行为；`No error was reported` 说明 fsck 已正常完成。
- **处理**：忽略。

#### 3.3 unprivileged eBPF 的 Spectre 提示

```
WARNING: Unprivileged eBPF is enabled, data leaks possible via Spectre v2 BHB attacks!
```

- **含义**：`kernel.unprivileged_bpf_disabled=0` 且 Spectre-BHB 缓解处于 `MITIGATED` 时，arm64 `proton-pack.c` 打印的安全姿态提示。eBPF 可运行在内核上下文，理论上能绕过 BHB 缓解做侧信道读取。
- **影响**：仅为理论攻击面，不影响功能；Android 自身的 netd / bpfloader 以 root/system 运行，不依赖该开关。
- **处理**：可以不动。注意**改内核 config 没用**：即使开了 `CONFIG_BPF_UNPRIV_DEFAULT_OFF=y`，开机的 `netbpfload` 也会以 root 把 `unprivileged_bpf_disabled` 写回 0（详见前文「非特权 eBPF 与 Spectre 警告」）。要加固只能在 netbpfload 之后运行时 `echo 2 > /proc/sys/kernel/unprivileged_bpf_disabled`（`2` 可回退，`1` 本次开机内不可逆）；WARNING 仍会出现一次。

---

### 4. kABI / 模块 CRC 验证（CFS_BANDWIDTH / CGROUP_PIDS）

Droidspaces 官方文档明确说，GKI 上开启 `CONFIG_CFS_BANDWIDTH`（`--cpus`）和 `CONFIG_CGROUP_PIDS`（`--pids-limit`）会破坏 kABI、导致原厂模块拒绝加载。为了不靠猜，我们用实际构建 + 手机模块做了验证，并顺带评估了社区补丁仓库 `Goldzxcbug/Droidspaces_Kernel_patch` 里的修复方案。

**方法**（工具：`.github/workflows/crc-test.yml`、`scripts/extract_vmlinux_crc.py`、`scripts/compare_vmlinux_crc.py`、`scripts/apply_cgroup_kabi_patch.py`）：

1. 用官方 `boot.img` 的 `.config` 并行构建五个变体的 `vmlinux`：
   - `stock`：纯官方配置
   - `droidspaces`：官方 + 容器支持（SYSVIPC kABI 补丁 + namespace/netfilter）
   - `droidspaces-cgroup`：再加 `CONFIG_CFS_BANDWIDTH=y` / `CONFIG_CGROUP_PIDS=y`
   - `droidspaces-cgroup-kabi`：同上，再应用 `Goldzxcbug/Droidspaces_Kernel_patch` 的 `cgroup_limits/fix_cgroup_limits_kabi_6.6.89.patch`
   - `droidspaces-ntsync`：容器 + NTsync 驱动
2. 从 `vmlinux` 的 `__crc_*` 符号提取每个导出符号的 CRC（`vmlinux-crc.txt`）。
3. 从手机拉取 `/vendor_dlkm/lib/modules` + `/system_dlkm/lib/modules`（593 个 `.ko`），解析每个模块 `__versions` 段里的 `(symbol, crc)`。
4. 逐条比对。CRC 不一致的模块启动时会报 `disagrees about version of symbol`，拒绝加载。

**结果**：

| 配置 | 模块 CRC 不匹配 | 冲突条目 |
|---|---|---|
| stock | **0 / 593** | 0 |
| stock + 容器支持 | **0 / 593** | 0 |
| stock + 容器 + CFS_BANDWIDTH + CGROUP_PIDS | **524 / 593** | 7045 |
| stock + 容器 + 两个限制 + kABI 补丁 | **0 / 593** | **0** |
| stock + 容器 + NTsync | **0 / 593** | 0 |
| stock + 容器 + NTsync + 扩展（TTL / NTFS3 / USB 串口） | **0 / 593** | 0 |

不加补丁时受影响的关键模块：`msm_drm`（显示）、`msm_kgsl`（GPU）、`qca_cld3_*`（Wi-Fi）、`camera`、`ufs_qcom`（存储）、`cfg80211` / `mac80211` / `bluetooth` / `oplus_chg_v2` 等。

在 vmlinux 层面看得更清楚：只开两个选项会让 **5976 个导出符号**的 CRC 变化；加上 kABI 补丁后，这 5976 个全部回到 stock 的值（**0 差异**），只新增 45 个符号（SYSVIPC / namespace / pids 相关）。

NTsync 则是完全增量：与 stock 相比 **0 个已有符号的 CRC 变化**，只多出 droidspaces 配置带来的 42 个导出符号（`ip_set_*`、`macvlan_*`、`*kuid` 等）；`ntsync.c` 本身没有 `EXPORT_SYMBOL`。

扩展（TTL target / NTFS3 / USB 串口）同样完全增量：**0 个已有符号 CRC 变化**，只新增 64 个导出符号（含 droidspaces 的 42 个）。作为对照，nftables 会让 2658 个符号 CRC 变化、431 个模块失配，所以没有启用（见「为什么没有 nftables」）。

**补丁做了什么**：

- `enum cgroup_subsys_id` 保持冻结：pids 不进入枚举，而是用 `pids_cgrp_id = CGROUP_SUBSYS_COUNT` 追加一位，内部遍历改用 `CGROUP_SUBSYS_COUNT_ACTIVE`
- `struct cgroup` 的 `subsys[]` 不扩容，pids 槽位放在私有尾部内存
- `struct task_group` / `cfs_rq` / `rq` 布局完全不动；CFS 带宽状态放在 `task_group` 之后的私有 slab 区，root 状态和 rq 的 CSD 状态用独立静态存储
- 保留全部 `ANDROID_KABI_RESERVE`（上游特别提到 SM8750 厂商模块会占用 `task_group` reserve 1）

这样 genksyms 看到的类型图与官方冻结时一致，模块 CRC 也就一致。

**适用条件与风险**：

- 要求 KMI 冻结时这两个选项为 `n`（我们的官方 config 符合）；已开启的内核不能套用
- 上游目标是 6.6.89 OnePlus 13。我们在 LineageOS 6.6.144 上实测：13 个文件全部应用成功，只有 `include/linux/cgroup-defs.h` 一个 hunk 需要重定位（我们的内核多插了 `CSS_COUNTERS_SIZE` / `CGROUP_ROOT_BACKPORT_PADDING_SIZE` 宏），由 `scripts/apply_cgroup_kabi_patch.py` 用锚点处理
- CRC 只覆盖 ABI 类型，不覆盖调度器运行时行为。1755 行调度器改动已通过真机验证（见下），但仍建议继续观察调度、续航与偶发卡顿
- 因此**默认配置仍不启用**这两个选项；验证通过后再决定是否合入稳定版

**真机验证（2026-12-01，OnePlus Ace 5 Pro / hummer）**：

用 `enable_cgroup_limits=true` + `tag_suffix=-cgroup-kabi-test` 构建并刷入（boot `796de867…`）：

| 检查项 | 结果 |
|---|---|
| 内核 | `6.6.144-4k-g01ee97578159 #1 SMP PREEMPT Tue Dec 1 09:41:20 UTC 2026`（与构建时间一致） |
| 模块 CRC 拒绝 | `dmesg \| grep "disagrees about version"` 无输出 |
| 关键模块 | `msm_drm` / `msm_kgsl` / `qca_cld3_peach_v2` / `oplus_chg_v2` / `sched_walt` 全部加载 |
| WALT | `sched_walt`（479232 字节）正常加载，未因调度器补丁失败 |
| BUG / Oops | 0 |
| SUSFS | `susfs is initialized! version: v2.4.0`，KernelSU 扩展注册成功 |
| `droidspaces check` | CPU limit / CPU accounting / Process limit 三项由红变绿，全部 ✓ |
| CPU 限制 | 容器 `--cpus=0.5` → 宿主机 `cpu.cfs_quota_us=50000`、`cpu.cfs_period_us=100000`；压测 4 秒后 `nr_throttled=73/112`、`throttled_time≈3.37s` |
| PID 限制 | 容器 `--pids-limit=64` → `pids.max=64`，容器内 `nproc=1` |
| Wi-Fi / 显示 / 充电 | 正常（Wi-Fi 已连接，电池 30.3°C） |
| taint | 4608，与稳定版一致（`pmic_arb_wait_for_done` WARN + OOT 模块） |

注意：`--cpus` / `--pids-limit` 会写进容器的 `container.config`（`cpu_quota` / `cpu_period` / `pids_limit`），不需要时删掉这三行即可。

**关于该仓库的其他补丁**：

- `GKI/6.6/GKI-6.6-sysvipc_kabi_3_4_5.patch`：和我们使用的 Droidspaces 官方 `6_7_8` 补丁重复，占用 reserve 槽位不同，**不要混用**
- `OKI/6.6/Kernel_6.6.patch`：除 LXC 支持外，还包含 `info->sig_ok = true` 和让 `check_version()` 在 CRC 失配时返回成功，等于关闭模块签名与 CRC 校验。这与本项目"配置/ABI 严格校验"的路线冲突，**不采用**
- `NTsync/`、`CVE-UserNS/`：与本项目无关

**工具用法**：Actions → `CRC test (cgroup limits kABI)` → Run workflow，会并行构建五个变体并上传各自的 `vmlinux-crc.txt`；本地用 `scripts/compare_vmlinux_crc.py` 对比设备模块。

要生成可刷入的验证内核：Actions → `Build hummer kernel` → Run workflow，设置 `enable_cgroup_limits=true`、`tag_suffix=-cgroup-kabi-test`、`publish_release=true`。构建会应用补丁、开启两个限制，并发布成 prerelease（不会覆盖稳定版）。

---

### 5. 真机长期运行健康检查（2026-12-02）

**背景**：`-full` 内核连续运行 11 小时（`6.6.144-4k-g01ee97578159`，期间一次手动重启），做了一次完整日志体检。结论：**没有内核级错误**，只有下面几类"看起来吓人、实际良性"的日志。

**检查结果**

| 检查项 | 结果 |
|---|---|
| `Oops` / `BUG:` / `Kernel panic` / `Unable to handle` | 0 |
| `hung task` / `RCU stall` / `soft lockup` | 0 |
| `WARNING:` | 1（`sched_walt`，见下） |
| 模块 `disagrees about version` / `Unknown symbol` | **0** |
| OOM / GPU fault / UFS / MMC 错误 | 0 |
| `pstore` / `last_kmsg` | 空 |
| `ro.boot.bootreason` | `reboot,`（手动重启，不是 panic / watchdog） |
| 运行特性 | NTSYNC / NTFS3 / TTL / CGROUP_PIDS / BBR / SUSFS 在设备 `/proc/config.gz` 中均为 `y` |

#### 良性日志判定

| 日志 | 是什么 | 要不要处理 |
|---|---|---|
| `WARNING ... rq->balance_callback && ... [sched_walt]` | 高通 WALT 的厂商 hook 在 `try_to_wake_up()` 里 pin rq 锁，撞上上游 `rq_pin_lock()` 的调试断言（`kernel/sched/sched.h:1654`）。11 小时只出现 1 次，由 GPU `msm_kgsl` 唤醒触发 | **不用**。只 taint `W`，没有 Oops；我们没改 `kernel/sched`，模块 CRC 也是 0/593 |
| `load average: 11.xx` 但 CPU 几乎全空闲 | 8 个 `cpudmof/N` + `adci_thread` + `usbtemp_kthread` 长期处于不可中断睡眠（D 状态），Linux 会把它们算进 loadavg | **不用**。`ps -A -o STAT,PID,NAME \| grep '^D'` 可看到，是 OPLUS DMOF 的设计 |
| `WARNING ... pmic_arb_wait_for_done` | 原厂 SPMI PMIC 驱动 probe 超时 | **不用**，见上一节 |
| `avc: denied { accept } ... comm="droidspaces" ... permissive=1` | droidspaces 自己的策略缺 `accept` 规则，实际已被 permissive 放行 | 不影响使用；介意日志可加 `allow droidspacesd droidspacesd:unix_stream_socket accept;` |
| `/dev/ntsync` 标签是 `gpu_device` | 没装 `NTsync-perm.zip`；权限 666，功能正常 | 想改成 `ntsync_device` 就装该模块 |
| `/proc/kallsyms` 搜不到 `susfs` 符号 | `CONFIG_KSU_SUSFS_HIDE_KSU_SUSFS_SYMBOLS=y`，符号被主动隐藏 | **不用**，是设计如此 |
| `net.core.default_qdisc = pfifo_fast` | Android init 用 sysctl 覆盖了编译默认值；`fq` 已内建，BBR 本身有内部 pacing | 想要 `fq` 就装 `BBR-enable.zip`，或手动 `echo fq > /proc/sys/net/core/default_qdisc` |
| `/data/system/dropbox/system_server_pre_watchdog@...` | 上次开机时 I/O pressure 46%，`StorageManagerService` monitor 阻塞 15 秒；watchdog 没有杀进程 | 偶发可忽略；频繁出现再查存储/后台更新 |
| `/data/tombstones` 里的 `me.bmax.apatch` / `org.cromite.cromite` | 用户态崩溃，时间早于本次开机 | 建议卸载 APatch：当前是 SukiSU 内核，APatch 管理器没有对应补丁，会持续崩溃 |

#### 复现这次检查

```bash
adb root

# 内核坏味道（全部应为 0）
adb shell "dmesg | grep -cE 'Oops|BUG:|Kernel panic|Unable to handle|hung task|RCU stall|soft lockup'"

# 模块 CRC 拒绝（应为 0）
adb shell "dmesg | grep -cE 'disagrees about version|invalid module format|Unknown symbol'"

# taint / 启动原因
adb shell "cat /proc/sys/kernel/tainted; getprop ro.boot.bootreason"

# 假负载来源
adb shell "ps -A -o STAT,PID,NAME | grep '^D'"

# 用户态崩溃（确认时间是否早于本次开机）
adb shell "ls -l /data/tombstones"
```

`taint = 4608` = `4096`（OOT 模块）+ `512`（WARN），与稳定版一致。

---

### 6. `CONFIG_HUMMER_DTB` / `CONFIG_OPLUS_DEVICE_DTBS` 要不要传？

**结论：只编 `Image` 时不需要。**

这两个不是内核 Kconfig，而是 **`android_kernel_oneplus_sm8750-devicetrees` 仓库的 make 变量**：

```make
# devicetrees/oplus/Makefile
else ifeq ($(CONFIG_HUMMER_DTB),y)
OPLUS_SUN_BOARDS += hummer-24811-sun-overlay.dtbo
```

- `CONFIG_HUMMER_DTB=y`：选择 hummer 机型 overlay（`hummer-24811-sun-overlay.dtbo`）。
- `CONFIG_OPLUS_DEVICE_DTBS=y`：在 sm8550 / sm8650 的 `qcom/audio|display|camera` Kbuild 里控制设备 DTB 是否参与构建；**当前 sm8750 devicetrees 没有引用它**。设备树 `BoardConfigCommon.mk` 仍会通过 `TARGET_KERNEL_ADDITIONAL_FLAGS` 传，属于无害遗留。
- 两者只影响 `make dtbs` 的产物（`dtbo` / DTB），不影响 `arch/arm64/boot/Image`。本项目只替换 `boot.img` 里的 `Image`，`dtbo` / `vendor_boot` 保持官方，所以传了也是 no-op。
- 哪天真要自己构建 dtbo，再用：

  ```bash
  make dtbs CONFIG_HUMMER_DTB=y CONFIG_OPLUS_DEVICE_DTBS=y
  ```
