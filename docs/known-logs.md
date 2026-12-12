# 三条良性日志判定：pmic / fsck.f2fs / unprivileged eBPF

真机 `dmesg` 里经常能看到下面三条。它们都不是本仓库编译的 `Image` 引入的故障，**不需要修**；本文记录原文、触发原因、影响和可选处理方式，避免以后重复排查。

| 日志关键字 | 来源 | 性质 | 建议 |
|---|---|---|---|
| `pmic_arb_wait_for_done` | 原厂 SPMI/PMIC 模块 | 硬件节点不应答导致的 probe 超时 | 不要修 |
| `fsck.f2fs: linker: Warning` | AOSP 用户态 linker | 启动早期 linker 配置未就绪 | 不要修 |
| `Unprivileged eBPF is enabled` | arm64 Spectre-BHB 缓解代码 | 安全姿态提示 | 可选加固（构建开关 `enable_bpf_hardening`） |

---

## 1. `pmic_arb_wait_for_done`

### 原始日志

```text
spmi spmi-0: pmic_arb_wait_for_done: 0xd 0x104: transaction failed (0x3)
WARNING: CPU: 6 PID: 81 at drivers/spmi/spmi-pmic-arb.c:312
  pmic_arb_wait_for_done+0x134/0x16c [spmi_pmic_arb]
...
pmic-spmi: probe of 0-0d failed with error -5
```

### 原因

Qualcomm SPMI/PMIC 仲裁器访问从地址 `0x0d` 的寄存器 `0x104` 时等不到完成位，状态 `0x3` 表示 transaction failure，驱动因此打印 `WARN`，probe 返回 `-EIO`（-5）。

- 设备树里声明了 `qcom,spmi-pmic` 节点（`0x04` / `0x0d`），但这块板上的 PMIC 组合并不在该地址响应。
- `spmi_pmic_arb` / `qcom_spmi_pmic` 属于 **vendor_dlkm 里的原厂模块**，本仓库只编译 `Image`，不参与这些模块的构建。
- `CONFIG_MFD_SPMI_PMIC=m` 也是从官方 `boot.img` 提取的配置，官方 stock boot 同样会打印。

### 影响

无。真机日志里两次 WARN 对应两个不存在的从地址：

```text
[0.449464] spmi spmi-0: pmic_arb_wait_for_done: 0xd 0x104: transaction failed (0x3)
[0.449580] pmic-spmi: probe of 0-0d failed with error -5
[0.450932] spmi spmi-0: pmic_arb_wait_for_done: 0x4 0x104: transaction failed (0x3)
[0.451028] pmic-spmi: probe of 0-04 failed with error -5
```

而真正在板上的那颗 `pmk8550@0` probe 成功，后面这些设备全都正常注册：

```text
[0.453100] rtc-pm8xxx ...:qcom,pmk8550@0:rtc@6100: registered as rtc0
[1.726075] input: pmic_pwrkey as .../pon_hlos@1300:pwrkey/input/input2
[1.735893] input: pmic_resin  as .../pon_hlos@1300:resin/input/input3
[2.211081] qcom-hv-haptics ...:qcom,pmih010x@7:...: haptics revision: ...
```

充电、电量、温度走 `pmic_glink` / `qcom_spmi_adc5_gen3`，`dumpsys battery` 与 `power_supply` 节点都正常。该 WARN 只在对应启动时把内核标记为 `W`（taint 512），见文末 taint 说明。

### 结论

**不要修。** 为消掉它去关闭 `CONFIG_MFD_SPMI_PMIC`、修改 DTB 或屏蔽 `spmi-pmic-arb`，可能连带影响电源管理，收益为负。

---

## 2. `fsck.f2fs` 的 linker 警告

### 原始日志

2026-12-11 `-full` 版真机 `/data/adb/ksu/log/dmesg.log` 原文（`/metadata` 那次）：

```text
[0.666203] fsck.f2fs: linker: Warning: failed to find generated linker configuration from "/linkerconfig/ld.config.txt"
[0.666204] fsck.f2fs: WARNING: linker: Warning: failed to find generated linker configuration from "/linkerconfig/ld.config.txt"
[0.666912] fsck.f2fs: Info: Automatic fix mode enabled.
[0.666990] fsck.f2fs: Info: not exist /proc/version!
[0.667093] fsck.f2fs: Info: MKFS version
[0.667094] fsck.f2fs:   "6.6.144-4k-g6350e8af3f4c"
[0.667095] fsck.f2fs: Info: FSCK version
[0.667095] fsck.f2fs:   from "6.6.144-4k-g01ee97578159"
[0.667095] fsck.f2fs:     to "6.6.144-4k-g01ee97578159"
[0.667096] fsck.f2fs: Info: superblock features = 499 :  encrypt extra_attr project_quota quota verity
[0.669821] F2FS-fs (sda10): Mounted with checkpoint version = 796636c9
```

两点说明：

- Warning 出现两次是**同一条消息**：linker 自己往 `/dev/kmsg` 写一次，fs_mgr 又以 `WARNING:` 前缀转发一次。
- `MKFS version` 比 `FSCK version` 旧（`g6350e8af3f4c` vs `g01ee97578159`），说明 `/data` 是更早那个内核版本格式化的；f2fs 向后兼容，只是信息行。

### 原因

`fsck.f2fs` 是动态链接的 Android 程序，使用 bootstrap linker（`/system/bin/bootstrap/linker64`）。init / fs_mgr 在启动早期、或在独立 mount namespace 中调用它时，init 生成的 `/linkerconfig/ld.config.txt` 尚未生成或不可见，linker 回退到默认搜索路径并打印 Warning。

- 这是 AOSP 自带行为，不是内核日志，也不代表文件系统损坏。
- 判定 fsck 正常的依据：没有任何 `Info: Fix ...` / `Corrupt` 行，随后 `F2FS-fs (sda10)` 与 `F2FS-fs (dm-56)` 都打印 `Mounted with checkpoint version = ...`，`/metadata` 与 `/data` 挂载成功。

### 影响

无。要彻底消除只能调整 init 的调用时机或把 fsck 静态链接，没有实际收益。

### 结论

**忽略。**

---

## 3. unprivileged eBPF 的 Spectre 提示

### 原始日志

```text
WARNING: Unprivileged eBPF is enabled, data leaks possible via Spectre v2 BHB attacks!
```

### 原因

来自 arm64 的 `arch/arm64/kernel/proton-pack.c`：

```c
#ifdef CONFIG_BPF_SYSCALL
#define EBPF_WARN "Unprivileged eBPF is enabled, data leaks possible via Spectre v2 BHB attacks!\n"
void unpriv_ebpf_notify(int new_state)
{
	if (spectre_v2_state == SPECTRE_VULNERABLE ||
	    spectre_bhb_state != SPECTRE_MITIGATED)
		return;

	if (!new_state)
		pr_err("WARNING: %s", EBPF_WARN);
}
#endif
```

触发条件是两个同时成立：

1. `kernel.unprivileged_bpf_disabled = 0`，即允许非特权进程加载 eBPF 程序；
2. CPU 的 Spectre-BHB 缓解处于 `SPECTRE_MITIGATED`。

eBPF 程序运行在内核上下文，理论上可绕过 BHB 缓解做 Spectre-v2 侧信道读取，因此内核打印这条提示并在 `spectre_v2` sysfs 中报告 vulnerable。它**不是错误**，不会触发 panic，也不影响功能。

当前内核配置没有开启 `CONFIG_BPF_UNPRIV_DEFAULT_OFF`，所以设备上读到：

```text
kernel.unprivileged_bpf_disabled = 0
```

### 影响

仅为理论攻击面。Android 自身的 netd / bpfloader / statsd 等以 root/system 身份加载 BPF，不依赖非特权开关（真机 `/sys/fs/bpf` 下的 map 目录都在，netd PID 正常）。

有一个可观测的连带效果：`spectre_v2` 的状态会被这条降级成 vulnerable。2026-12-12 真机实测：

```text
/sys/devices/system/cpu/vulnerabilities/spectre_v1: Mitigation: __user pointer sanitization
/sys/devices/system/cpu/vulnerabilities/spectre_v2: Vulnerable: Unprivileged eBPF enabled
/sys/devices/system/cpu/vulnerabilities/spec_store_bypass: Mitigation: Speculative Store Bypass disabled via prctl
```

也就是说，BHB 缓解本身是开着的（`CONFIG_MITIGATE_SPECTRE_BRANCH_HISTORY=y`、`CPU features: detected: Spectre-BHB`），只是因为非特权 eBPF 没关，内核不敢宣称 `spectre_v2` 已缓解。把 `unprivileged_bpf_disabled` 设为 `2` 之后这一行会回到 Mitigation。

### 可选加固

**推荐方式：构建开关 `enable_bpf_hardening=true`**（合入 `config/hummer_bpf_hardening.config`，只有一个符号）：

```text
CONFIG_BPF_UNPRIV_DEFAULT_OFF=y
```

开机初值就是 2（`IS_BUILTIN(CONFIG_BPF_UNPRIV_DEFAULT_OFF) ? 2 : 0`）。默认构建仍然跟随官方 config（值为 0），该开关是本仓库唯一一处主动偏离官方 config 的地方，已登记进配置守卫白名单；手动开启且未填 `tag_suffix` 时自动用 `-bpfhard` tag，不占 Latest。定时 20:00 的全开版会自动带上。

不想重编内核也可以运行时改，效果等价（同一个变量、同一个值）：

```bash
# root shell
echo 2 > /proc/sys/kernel/unprivileged_bpf_disabled
```

- 用 `2` 而不是 `1`：`1` 在本次开机内不可逆（`locked_state = unpriv_enable == 1`）；`2` 之后仍可 `echo 0` 改回。
- 持久化写法（任意开机执行的模块 `service.sh`）：

```sh
#!/system/bin/sh
[ -w /proc/sys/kernel/unprivileged_bpf_disabled ] && \
    echo 2 > /proc/sys/kernel/unprivileged_bpf_disabled
```

### 实际影响范围（很窄）

`__sys_bpf()` 只对没有 `CAP_BPF` 的调用者拦两条命令：

```c
capable = bpf_capable() || !sysctl_unprivileged_bpf_disabled;
if (!capable && (cmd == BPF_MAP_CREATE || cmd == BPF_PROG_LOAD))
	return -EPERM;
```

`BPF_OBJ_GET` / `LOOKUP_ELEM` / `UPDATE_ELEM` / `GET_NEXT_KEY` / `PROG_QUERY` 一律不受影响。Android 的用法正好落在这个安全区内：`bpfloader`、`netd` 以 root 创建并 pin 全部对象到 `/sys/fs/bpf`，其余消费者只取用已 pin 的对象。

2026-12-12 真机实测（hummer，6.6.144，运行时写 `2`）：

| 检查项 | 结果 |
|---|---|
| `spectre_v2` | `Vulnerable: Unprivileged eBPF enabled` → **`Mitigation: CSV2, BHB`** |
| `dumpsys netstats detail` | 48 条 uid 记录，前后一致 |
| `dumpsys gpu --gpumem` | 每进程 GPU 内存正常返回 |
| `netd` / `statsd` / `system_server` / `lmkd` | PID 不变，无重启 |
| logcat EPERM / AVC denied / FATAL | 0 |
| 写回 `0` | 恢复原状，并**重新打印**那条 WARNING（`unpriv_ebpf_notify(0)`），证明完全可逆 |

当时持有 bpf fd 的 6 个进程（`android.system.suspend-service` uid 1000、`gpuservice` uid 1072、`system_server` uid 1000、`com.android.networkstack.process` uid 1073、`com.android.providers.media.module` uid 10165、`lmkd` uid 1069）`CapEff` 里都没有 CAP_BPF（bit 39），即它们全都属于"非特权 bpf 用户"，但只用 `OBJ_GET` + 读写元素，所以在 `2` 下照常工作。

另外这个 sysctl 是 `proc_bpf` SELinux 类型：普通 shell 连读都会被 AVC 拒绝，所以它拦到的实际上只有"以普通 App 身份自己加载 eBPF"这类行为。

### 结论

**可以不动，也可以开 `enable_bpf_hardening`。** 不动 = 与所有 GKI Android 设备一致；开了 = 少一个理论攻击面、`spectre_v2` 报告变好看，代价是与官方 config 多一处已登记的偏离。功能上两者在本机没有可观测差异。

---

## 复现与检查

```bash
# 当前内核是否允许非特权 BPF
cat /proc/sys/kernel/unprivileged_bpf_disabled

# 本次启动的日志
dmesg | grep -E 'pmic_arb_wait_for_done|fsck\.f2fs|Unprivileged eBPF'

# 通过 LogBox 导出的日志
grep -rE 'pmic_arb_wait_for_done|fsck\.f2fs|Unprivileged eBPF' \
    /sdcard/Download/LogBox/ 2>/dev/null

# 本次启动的 taint
cat /proc/sys/kernel/tainted
```

## taint 说明

`taint=4608` = `0x1200`：

| 位 | 值 | 宏 | 含义 |
|---|---|---|---|
| bit 9 | 512 | `TAINT_WARN` | 本次启动出现过 `WARNING`，就是 `pmic_arb_wait_for_done` 那条 |
| bit 12 | 4096 | `TAINT_OOT_MODULE` | 加载了树外 / 未签名模块（vendor_dlkm 原厂模块、KSU 等） |

证据在日志里：第一次 pmic WARN 那行内核还是 `Not tainted`，第二次开始变成 `Tainted: G W` —— 512 位正是它置上的。

> 旧版本文档曾把 512 记成 "staging driver"，是错的；staging 是 bit 10 = 1024（`TAINT_CRAP`），本机没有置。
