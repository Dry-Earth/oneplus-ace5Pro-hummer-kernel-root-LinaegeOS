# 全功能构建与真机验证（含 CVE-2026-43499）

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

## 🧪 全功能构建与真机验证

记录"全部开启"版本（`-full`）从编译到真机的验证路径。

### 编译时做了什么

| 功能 | 构建动作 | 校验点 |
|---|---|---|
| cgroup 限制 | `fix_cgroup_limits_kabi_6.6.89.patch` + `scripts/apply_cgroup_kabi_patch.py` 重定位 + `hummer_cgroup_test.config` | `pids_cgrp_id` / `CGROUP_SUBSYS_COUNT_ACTIVE` / `cfs_rq_bandwidth` / `CONFIG_CFS_BANDWIDTH=y` |
| NTsync | `ntsync_base.patch` + `ntsync_compat_android15-6.6.patch` + `hummer_ntsync.config` | `drivers/misc/ntsync.c` / `CONFIG_NTSYNC=y` |
| TTL / NTFS3 | `hummer_extras.config` | `CONFIG_NETFILTER_XT_TARGET_HL=y` / `CONFIG_NTFS3_FS=y` |
| USB 串口 | `hummer_usbserial.config` | `USB_SERIAL` + `FTDI_SIO` / `CH341` / `CP210X` / `PL2303` |
| BBR 默认 | `hummer_bbr.config`（选 `DEFAULT_BBR` + `DEFAULT_FQ`） | `DEFAULT_TCP_CONG="bbr"` / `DEFAULT_NET_SCH="fq"` |
| nftables | `scripts/apply_nftables_netns_patch.py` + `hummer_nftables.config` | `net->nft` 0 处 / `gencursor` 在 `nftables_pernet` / `NF_TABLES=y` |
| 辅助模块 | `modules/ntsync`、`modules/bbr` 打 zip | 随 Release 上传 |

### CRC 结果

| 配置 | 模块 CRC |
|---|---|
| 容器 + 扩展（TTL / NTFS3 / USB 串口） | **0 / 593** |
| 容器 + cgroup kABI 补丁 | **0 / 593** |
| 容器 + NTsync | **0 / 593** |
| 容器 + nftables（`gencursor` → `nftables_pernet`） | **0 / 593**（0 个已有符号 CRC 变化，新增 63 个符号） |
| 容器 + NoMount（内建 `CONFIG_NOMOUNT=y`） | **0 / 593**（0 个已有符号变化，0 个新增导出符号） |

`-full` 是这些功能的组合，`-full-nft` 再叠加 nftables；每一项单独验证都是 0 变化，真机 `dmesg` 也没有任何 `disagrees about version`。

### 真机验证（`-full` 内核）

```bash
# 内核配置
zcat /proc/config.gz | grep -E 'CFS_BANDWIDTH|CGROUP_PIDS|NTSYNC|NTFS3|TARGET_HL|USB_SERIAL_FTDI_SIO|USB_SERIAL_CH341|DEFAULT_TCP_CONG'

# BBR
cat /proc/sys/net/ipv4/tcp_congestion_control    # bbr
cat /proc/sys/net/core/default_qdisc             # fq（旧版 -full 可能仍是 pfifo_fast）

# 容器
droidspaces check
cat /sys/fs/cgroup/cgroup.controllers            # 应包含 pids
ls /dev/cpuctl | grep cfs_quota

# NTsync / TTL / NTFS3
ls -lZ /dev/ntsync
grep -w TTL /proc/net/ip_tables_targets
grep -w ntfs3 /proc/filesystems

# USB 串口
ls /sys/bus/usb-serial/drivers                   # ftdi_sio ch341-uart cp210x pl2303
```

实测结果：

- SUSFS v2.4.0 / KernelSU 正常
- Droidspaces `check` 全绿
- cgroup 限制：`--cpus=0.5` → `50000/100000`，`--pids-limit=64` → `pids.max=64`
- NTsync `/dev/ntsync`、TTL target、NTFS3、CH341/CP210x/PL2303 驱动全部注册
- 关键模块（`msm_drm` / `msm_kgsl` / `qca_cld3_*` / `sched_walt`）全部加载
- 0 条 CRC 拒绝，0 次 BUG/panic

### 真机验证（`-full-nft` 内核，2026-12-02）

在 `-full` 基础上只增加 nftables，Release tag：

```
lineage-24.0-20261127-hummer-sukisu-susfs-full-nft-test
```

与 `-full` 的 `.config` 逐项对比：**只有 40 行差异，全部是 nftables 相关**（cgroup / USB / BBR 完全一致）。

| 检查 | 结果 |
|---|---|
| 内核 | `6.6.144-4k-g01ee97578159`，构建时间 `Wed Dec 2 08:46:21 UTC 2026` |
| `CONFIG_NF_TABLES` / `INET` / `NETDEV` | 全部 `=y` |
| `CONFIG_NFT_NAT` / `NFT_COMPAT` | `=y` |
| `SYN_COOKIES` / `NFT_SYNPROXY` / `NF_FLOW_TABLE` | 未设置 |
| nftables 内核符号 | **1041 个**（`nf_tables_newtable`、`nft_do_chain`、`nft_do_chain_ipv4` 等） |
| 原厂模块 CRC 拒绝 | **0**（570 个模块加载） |
| 关键模块 | `msm_drm` / `msm_kgsl` / `qca_cld3_peach_v2` / `camera` / `oplus_chg_v2` / `sched_walt` 全部加载 |
| cgroup CPU | `quota=50000 / period=100000`，3 秒忙循环 `nr_throttled=29/30`、`throttled_time≈1.43s` |
| cgroup PID | `pids.max=1` 时第 2 个进程无法加入，`pids.current=1` |
| NTSync / TTL / NTFS3 | 全部注册 |
| USB 串口 | `ch341-uart` / `cp210x` / `pl2303` 已注册 |
| BBR | 默认 `bbr` + `fq` |
| 日志 | 无 nftables 报错；WARNING 仅为已知的 `pmic_arb_wait_for_done` 等 |

**nftables 实际下发规则**（用临时 Debian `nft 1.1.7` + Kali 的 glibc，在 `unshare -n` 新网络命名空间里执行，不影响主机）：

```nft
table inet nftverify {
	set s {
		type ipv4_addr
		elements = { 192.0.2.1 }
	}
	chain input {
		type filter hook input priority filter; policy accept;
		tcp dport 12345 counter packets 0 bytes 0 accept
	}
}
```

创建 table / chain / rule / set / element → 查询 → 删除，全部成功；退出 netns 后规则自动消失。测试用的 `nft` 二进制、`libnftables`、脚本和临时 cgroup 已全部清理。

详细的补丁原理、CRC 数据和测试步骤见 [`docs/nftables.md`](nftables.md)。

### 真机验证（NoMount 内建，2026-12-03）

在 `-full-nft` 基础上加入 NoMount 内建，Release tag：

```
lineage-24.0-20261127-hummer-sukisu-susfs-full-nomount-nft
```

| 检查 | 结果 |
|---|---|
| 内核 | `6.6.144-4k-g01ee97578159`，构建时间 `Thu Dec 3 04:25:21 UTC 2026` |
| `CONFIG_NOMOUNT` | `=y` |
| `/proc/modules` | 没有 `nomount`（内建，非 LKM） |
| dmesg | 只有 `Key type nomount registered` / `boot completed safely`，没有 `Loading LKM` |
| `nm version` | `23` |
| `nm rule add/list/del` | 正常，虚拟文件可读、无 mount |
| `nm uid add/del` | 正常，无重启/panic |
| SUSFS | `ksud susfs status` = `true` |
| 全开功能 | BBR/fq、cgroup、nftables、TTL/NTFS3、USB 串口、NTSync 全部正常 |

完整实现过程、使用教程和注意事项见 [`docs/nomount.md`](nomount.md)。

### 真机验证（FinaSU 全开版，2026-12-17）

构建并发布 FinaSU 全开版 `lineage-24.0-20261211-hummer-finasu-susfs-full`（`manager=fina` + 全部 `enable_*`）：

| 检查 | 结果 |
|---|---|
| 内核 | `6.6.144-4k-g01ee97578159`，内核完整版本 `v2.0.6-2021267c@HEAD` |
| 上游 | FinaSU `v2.0.6` @ `2021267c6a532ebe46354cfeb6211baf15919d13` |
| 管理器 | `FinaSU-manager.apk`（官方 `FinaSU_v2.0.6_33434-release.apk`，`me.yuki.fina` v2.0.6 / 33434-7） |
| APK 签名校验 | v2 证书 `0x2cc / 2d89b50aaf1db013c2b6738f973f48b62ea21a3a8d7216bfec3521065d448458`，与内核 `KSU_EXPECTED_SIZE/HASH` 一致 |
| 钩子 / SUSFS | 主页显示 `SUSFS Inline Syscall Redirect`、`SUSFS v2.4.0 · Built-In · 无需应用` |
| 内置能力配置 | `finasu_capabilities.py` 自动发现 19 个 `KSU*` 开关：14 项启用 / 5 项有意关闭，最终 `.config` 断言一致 |
| Inline 兼容 | 上游 `kernel/tools/check_susfs_inline.sh` 校验全部 `ksu_handle_*` 直调点通过 |
| SELinux / Seccomp / Zygisk | 强制执行 / 过滤模式 / `内置 FolkZygisk · 已注入` |
| 模块挂载与模块列表 | `Built-in (Magic Mount)`；只保留 `zygisk_lsposed`、`droidspaces`；`/data/adb/modules_update` 为空 |
| FTDI / USB 串口 | `/proc/config.gz`：`CONFIG_USB_SERIAL=y`、`FTDI_SIO=y`、`CH341=y`、`CP210X=y`、`PL2303=y`；`/sys/module/ftdi_sio`、`usbserial` 已注册 |
| NoMount / SUSFS Kconfig | `CONFIG_NOMOUNT=y`、`CONFIG_KSU_SUSFS=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y`，`/sys/module/nomount` 已注册 |
| 旧模块残留清理 | 删除旧 `susfs_config`（SUSFS Manager 残留）与旧模块日志；确认 `/data/adb/susfs_manager`、`/data/adb/nomount` 无残留 |
| 功能设置同步 | 旧模块造成的 `AVC 日志伪装` 运行值漂移已重新保存对齐，功能页警告消失 |

> FinaSU 的 SUSFS 隐藏规则、管理器设置、NoMount 元模块处理和更多排错见 [FinaSU 使用指南](finasu.md)。

### 已知细节

- `CONFIG_DEFAULT_TCP_CONG` / `CONFIG_DEFAULT_NET_SCH` 是 Kconfig choice 推导出来的字符串，构建时必须选 `DEFAULT_BBR` / `DEFAULT_FQ`，不能直接赋值。
- 早期 `-full` 构建只改了 `DEFAULT_TCP_CONG`，默认 qdisc 仍是 `pfifo_fast`；`hummer_bbr.config` 已补上 `DEFAULT_FQ`，之后的 BBR 构建默认就是 `fq`。
- CI 的 clang 下载增加了 `gzip -t` 完整性校验和整体重试，避免下载截断导致 `tar` 失败。
- nftables 的 ABI 补丁只删除 `struct net` 里的 `nft` 成员、把 `gencursor` 挪进已有的 `nftables_pernet`；**不要**再顺手打开 `NFT_SYNPROXY`（会 select `SYN_COOKIES`）或 `NF_FLOW_TABLE`，否则 CRC 会重新变化。
- LineageOS 默认不带 `nft` 命令；内核支持不等于系统自动使用 nftables，netd 仍然走 iptables-legacy。需要 `nft` 时从 Magisk 模块或容器里使用。
- `droidspaces --volatile` 在 f2fs 上不能用（OverlayFS lowerdir 不支持），临时容器测试要用 rootfs 镜像或非 volatile 模式。

---

## 🔒 CVE-2026-43499（用户命名空间）

该 CVE 位于 `rtmutex` 的 proxy-lock 路径，影响启用 user namespace 的内核。我们的 `6.6.144` **已经包含上游 stable 回合的修复**：

- `kernel/locking/rtmutex.c`：`remove_waiter()` 使用 `waiter_task` + `scoped_guard(raw_spinlock, &waiter_task->pi_lock)`，并处理 `!waiter_task`
- `kernel/locking/rtmutex_api.c`：`if (unlikely(ret < 0)) remove_waiter(...)`

构建流程里加了硬校验：上面两处特征不存在时直接失败，防止将来内核来源变化后悄悄丢掉修复。不需要额外打补丁。
