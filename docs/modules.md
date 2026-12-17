# 辅助模块与运行日志说明（BBR / LogBox / eBPF）

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

## 🧩 辅助模块

每次构建都会把三个 Magisk / KernelSU 模块打包进 Release：

| 模块 | 作用 |
|---|---|
| `NTsync-perm.zip` | 把 `/dev/ntsync` 标成 `u:object_r:ntsync_device:s0`，并允许 `untrusted_app` / `shell` 读写与 ioctl；Termux / Winlator / Wine 不再被 SELinux 拦 |
| `BBR-enable.zip` | 运行时把拥塞控制切到 BBR（`fq` + `tcp_fastopen=3` + `tcp_mtu_probing=1`），不需要重刷内核 |
| `LogBox.zip` | 查看/导出/清理内核、崩溃、ANR、tombstone、dropbox、KSU 日志；带 WebUI 和 `logctl` CLI |

安装：KernelSU / SukiSU / Magisk 管理器 → 模块 → 从本地安装 → 选 zip → 重启。

### NTsync 权限

```bash
adb shell ls -lZ /dev/ntsync
# 期望：u:object_r:ntsync_device:s0
adb shell dmesg | grep ntsync
```

### BBR 运行时切换

```bash
adb shell cat /proc/sys/net/ipv4/tcp_congestion_control   # bbr
adb shell cat /proc/sys/net/core/default_qdisc            # fq
```

### LogBox 日志工具

安装 `LogBox.zip` 后，管理器模块页有 WebUI；也可以在 Termux / ADB 里用 CLI：

```bash
su -c /data/adb/modules/logbox/bin/logctl status
su -c /data/adb/modules/logbox/bin/logctl errors --all
su -c /data/adb/modules/logbox/bin/logctl list
su -c /data/adb/modules/logbox/bin/logctl export --all
su -c /data/adb/modules/logbox/bin/logctl clean --all --yes
```

- `errors` 单独看内核 BUG/Oops/WARNING、crash buffer、FATAL/ANR/Watchdog、tombstone/ANR/dropbox
- `export` 导出到 `/sdcard/Download/LogBox/<时间>/`，并生成 `logbox-<时间>.tar.gz`
- `clean` 必须先加 `--yes`，会先备份到 `/data/adb/logbox/backups/`，再清理 dmesg / logcat / tombstones / ANR / dropbox / KSU 日志
- WebUI 按钮对应同样的操作，清理前会弹确认

可在 `/data/adb/bbr.conf` 覆盖参数：

```sh
BBR_QDISC=fq
BBR_CC=bbr
BBR_FASTOPEN=3
BBR_MTU_PROBING=1
BBR_SLOW_START_AFTER_IDLE=0
```

### 编译期默认 BBR

不想装模块、希望开机即 BBR，用 `enable_bbr_default=true` 构建。它会把 Kconfig 的默认算法切到 `DEFAULT_BBR`，并把默认队列设为 `fq`（`DEFAULT_FQ`）。两者都是 choice 推导出来的，不涉及结构体，kABI / 模块 CRC 不受影响。

### 非特权 eBPF 与 Spectre 警告

默认构建与官方 `boot.img` 完全一致，开机后 `kernel.unprivileged_bpf_disabled = 0`，并打印：

```text
WARNING: Unprivileged eBPF is enabled, data leaks possible via Spectre v2 BHB attacks!
```

`spectre_v2` 也因此报告 `Vulnerable: Unprivileged eBPF enabled` —— `cpu_show_spectre_v2()` 是每次读取时按 `_unprivileged_ebpf_enabled()` 现算的，不是缓存值。

这一点**不能靠内核 config 改掉**。本仓库曾加入 `enable_bpf_hardening`（合入 `CONFIG_BPF_UNPRIV_DEFAULT_OFF=y`），并跑通了 CI 验证构建；2026-12-12 刷入真机后确认它在 Android 上是空转的，因此已移除：

- 该符号只把 `sysctl_unprivileged_bpf_disabled` 的初值改成 2：

```c
int sysctl_unprivileged_bpf_disabled __read_mostly =
	IS_BUILTIN(CONFIG_BPF_UNPRIV_DEFAULT_OFF) ? 2 : 0;
```

- 开机的 `netbpfload`（`/apex/com.android.tethering/bin/netbpfload`，以 root 运行）会主动把它写回 0，`NetBpfLoad.cpp` 里写得很直白：

```c
if (runningAsRoot) {
    // Linux 5.16-rc1 changed the default to 2 (disabled but changeable),
    // but we need 0 (enabled)
    if (writeProcSysFile("/proc/sys/kernel/unprivileged_bpf_disabled", "0\n") &&
        isAtLeastKernelVersion(5, 13, 0)) return 1;
}
```

- 6.4 之后内核改成"只要有人 write 就打印警告"，所以那条 WARNING 是 **netbpfload 写 0 触发的**，与 config 默认值无关；每次开机恰好一条正是这个原因。
- Google 的 `gki_defconfig` 也显式写了 `# CONFIG_BPF_UNPRIV_DEFAULT_OFF is not set`，与平台 loader 保持一致。

bugreport 里能直接看到顺序：`KernelSU: ... exec: '/apex/com.android.tethering/bin/netbpfload'` → `NetBpfLoad: ... detected 5 of 5` → `WARNING: Unprivileged eBPF is enabled`，随后 BPF map 正常创建，没有 AVC / EPERM。

**如果确实想收紧**，只能在 netbpfload 之后运行时写 2（root shell，或模块 `service.sh` —— `late_start` 必然晚于 netbpfload）：

```bash
echo 2 > /proc/sys/kernel/unprivileged_bpf_disabled
```

- 用 `2` 不用 `1`：`1` 在本次开机内不可逆（`locked_state = unpriv_enable == 1`），`2` 之后仍可 `echo 0` 改回。
- 效果：`spectre_v2` 变成 `Mitigation: CSV2, BHB`；但**开机那条 WARNING 仍会打印一次**（netbpfload 已先写 0），所以它只改变运行期状态，不改变开机日志。
- 拦截范围只有两条命令（`kernel/bpf/syscall.c` 的 `__sys_bpf`）：

```c
capable = bpf_capable() || !sysctl_unprivileged_bpf_disabled;
if (!capable && (cmd == BPF_MAP_CREATE || cmd == BPF_PROG_LOAD))
	return -EPERM;
```

  `BPF_OBJ_GET` / `LOOKUP_ELEM` / `UPDATE_ELEM` / `GET_NEXT_KEY` / `PROG_QUERY` 都不受影响，而 Android 的消费者恰好只需要这些：`bpfloader`、`netd` 以 root 身份创建并 pin 对象，`system_server`、`statsd`、`gpuservice`、`lmkd`、`com.android.networkstack`、`MediaProvider` 只是取用已 pin 的对象。真机上这 6 个进程的 `CapEff` 都没有 CAP_BPF，写 2 后 `dumpsys netstats detail`（48 条 uid 记录）、每进程 GPU 内存、lmkd、wlan 计数器全部正常，无 EPERM、无 AVC、无进程重启；写回 0 后恢复原状。
- 该 sysctl 属 `proc_bpf` SELinux 类型，普通 shell 连读都读不到（AVC denied），只有 root / `ksu` 域能改，所以它拦的其实只是"以普通 App 身份自己加载 eBPF"这类行为。
- 与平台意图相左，**不建议做成默认**；需要时自行写模块按需开启即可。

更细的日志判定见 [`docs/known-logs.md`](known-logs.md)。
