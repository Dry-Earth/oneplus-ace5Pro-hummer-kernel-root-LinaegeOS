# NTsync 与扩展功能（nftables / NoMount / USB 串口）

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

## 🎮 NTsync（默认开启）

NTsync 是内核里的 Windows NT 同步原语模拟（`/dev/ntsync`），Wine / Proton / Winlator 用它替代用户态 futex 轮询，降低游戏和 Windows 程序的 CPU 开销。

- 来源：`Goldzxcbug/Droidspaces_Kernel_patch` 的 `NTsync/ntsync_base.patch` + `NTsync/ntsync_compat_android15-6.6.patch`（pin 到 `dc0f76be...`）
- 应用后新增 `drivers/misc/ntsync.c`、`include/uapi/linux/ntsync.h`，并启用 `CONFIG_NTSYNC=y`（本流水线只编译 `Image`，所以用 `=y` 而不是 `=m`）
- 驱动里没有任何 `EXPORT_SYMBOL`，不改变现有导出符号，对模块 CRC 无影响
- 关闭：`enable_ntsync=false`

刷入后验证：

```bash
adb shell ls -l /dev/ntsync        # 应存在（crw-rw-rw-）
adb shell dmesg | grep -i ntsync
```

在容器里用 Wine/Proton 时设置 `WINENTSYNC=1`。如果普通 app 访问被 SELinux 拦截，需要在容器内以 root 运行，或补 sepolicy。

**CRC 验证（2026-12-01）**：`droidspaces-ntsync` 模式构建的 `vmlinux` 与 593 个原厂模块比对 **0 失配**；与 stock 相比 0 个已有符号 CRC 变化，只新增 42 个 droidspaces 相关导出符号。

---

## 🧰 扩展功能（默认开启）

`enable_extras=true` 时合入 `config/hummer_extras.config`。两项都是**纯增量**：只新增代码和导出符号，不改结构体 / 枚举 / 函数签名。

| 功能 | 配置符号 | 用途 | 验证 |
|---|---|---|---|
| **TTL target** | `NETFILTER_XT_TARGET_HL` | 热点共享：`iptables -t mangle -A POSTROUTING -j TTL --ttl-set 64` | 同上 |
| **NTFS3** | `NTFS3_FS` | 外接 NTFS 移动硬盘读写 | `mount -t ntfs3 /dev/block/sda1 /mnt` |

> TTL 的真实符号是 `NETFILTER_XT_TARGET_HL`；`IP_NF_TARGET_TTL` 只是兼容 selector，不要写错。

### nftables（可选，默认关闭）

`enable_nftables=true` 时合入 `config/hummer_nftables.config`，并在构建期应用 `scripts/apply_nftables_netns_patch.py`。默认关闭；开启且未指定 `tag_suffix` 时自动使用 `-nft-test`（prerelease，不占 Latest）。

**为什么不能直接开**：`CONFIG_NF_TABLES` 会往 `struct net` 里插入 `struct netns_nftables nft;`（16 字节），后面所有字段偏移改变。实测直接开会导致 **2658 个导出符号 CRC 变化、431 / 593 个原厂模块拒绝加载**。

**我们的做法**：这个内核的 nf_tables 已经把绝大部分 per-net 状态放在 `struct nftables_pernet`（`net_generic`）里，`struct net` 只剩一个 8 位 `gencursor`。补丁把它挪进 `struct nftables_pernet`，并删掉 `struct net` 里的 `nft` 成员，`struct net` 与官方完全一致。

CRC 实测（`droidspaces-nftables`）：

| 指标 | 结果 |
|---|---|
| 原厂模块 CRC 失配 | **0 / 593** |
| 已有符号 CRC 变化 | **0** |
| 新增导出符号 | 63 |

**刻意关闭**：

- `CONFIG_NFT_SYNPROXY` → 会 `select CONFIG_SYN_COOKIES`，改变 `struct tcp_request_sock_ops`，导致 119 个符号 CRC 变化（`__skb_get_hash`，影响 `mac80211` / `qca_cld3`）；
- `CONFIG_NF_FLOW_TABLE` / `CONFIG_NFT_FLOW_OFFLOAD` → 会往 `struct net` 加 `struct netns_ft ft`，同样破坏 ABI。

所以这个版本支持 table / chain / rule / NAT / set / map / log / counter 等常用功能，但**没有 synproxy 表达式，也没有硬件 flow offload**。

**使用**：

```bash
# 内核支持确认
zcat /proc/config.gz | grep -E '^CONFIG_NF_TABLES=|^CONFIG_NFT_NAT='
nft list ruleset
nft add table inet test
nft add chain inet test c '{ type filter hook input priority 0; }'
nft add rule inet test c tcp dport 22 counter accept
```

LineageOS 默认不带 `nft` 命令，可以从 Magisk 模块或容器（Kali）里使用；内核支持本身不会改变 netd 的 iptables 行为。

完整的补丁原理、CRC 对比、构建开关和真机测试记录见 [`docs/nftables.md`](nftables.md)。

### NoMount（默认开启）

`enable_nomount=true` 时把上游 `kernel/src` 复制到 `fs/nomount/` 并启用 `CONFIG_NOMOUNT=y`。内核侧提供 VFS 路径重定向；用户态的 `nm`、`metamount.sh`、WebUI 仍来自 NoMount 元模块。

- 内建后，NoMount 元模块检测到内核 API，会**跳过自己的 `nomount.ko`**
- 不再依赖预编译 LKM 与内核版本匹配，避免 `no symbol version for module_layout` 和 LKM 兼容问题
- CRC：**0 / 593**，已有符号 0 变化，新增导出符号 **0**（NoMount 不导出符号）
- 内核代码 GPL-2.0，固定 commit `dcd77d03…`（v2.3.1）
- 用户态元模块 GPL-3.0，不随本仓库或 Release 分发，需要用户自行安装
- `enable_nomount=false` 可关闭；关闭时不会复制源码、也不会出现 `CONFIG_NOMOUNT`

**使用**：安装 NoMount 元模块 → 重启 → 确认 `nm version` 有输出、dmesg 里没有 `Loading LKM`；带 `system/` 的普通模块会由 `metamount.sh` 自动注入。手动规则用 `nm rule ...`，重启不保留。

**注意**：只能有一个 metamodule（不能再装 `meta-overlayfs`）；不要对同一个路径同时用 SUSFS `sus_path` 和 `nm rule`，也不要对同一个 App 同时配两套 UID 过滤。

详细说明见 [`docs/nomount.md`](nomount.md)。

### USB 串口（可选，默认关闭）

`enable_usb_serial=true` 时额外合入 `config/hummer_usbserial.config`：

```ini
CONFIG_USB_SERIAL=y
CONFIG_USB_SERIAL_FTDI_SIO=y
CONFIG_USB_SERIAL_CH341=y
CONFIG_USB_SERIAL_CP210X=y
CONFIG_USB_SERIAL_PL2303=y
```

- 开启后 FTDI (`ftdi_sio`)、CH340/CH341、CP210x、PL2303 全部内建，不依赖 `vendor_dlkm`
- **为什么 FTDI 也要内建**：官方 config 是 `USB_SERIAL=m` + `FTDI_SIO=m`，但内建子驱动必须先有内建的 `USB_SERIAL`；一旦 `USB_SERIAL=y`，厂商的 `ftdi_sio.ko` 自动加载时会先尝试 `modprobe usbserial`，而 `usbserial` 已内建，加载会因 `File exists` 中止，导致 FTDI 不可用。所以这里直接把 FTDI 一起编进内核。
- 不开这个开关时保持官方行为：`USB_SERIAL=m` + `FTDI_SIO=m`，FTDI 仍由 `vendor_dlkm` 的 `ftdi_sio.ko` 提供，CDC-ACM（Arduino / ESP32）由内核自带 `cdc_acm` 负责
- 开启后 tag 自动加 `-usb`（或 `-cgroup-usb`），不会覆盖默认稳定版

验证：

```bash
ls -l /dev/ttyUSB* /dev/ttyACM*
dmesg | grep -iE 'ch341|cp210|pl2303|ftdi'
```
