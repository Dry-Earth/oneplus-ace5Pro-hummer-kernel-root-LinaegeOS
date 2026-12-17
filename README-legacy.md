# Hummer Kernel (GKI 6.6)

[![Build Kernel](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/actions/workflows/build.yml/badge.svg)](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/actions)
[![License: GPL-2.0](https://img.shields.io/badge/License-GPL%202.0-blue.svg)](https://opensource.org/licenses/GPL-2.0)
[![Android](https://img.shields.io/badge/Android-17-green.svg)](https://www.android.com/)

面向 OnePlus Ace 5 Pro（hummer / PKR110）的自定义内核，基于 LineageOS 24.0 官方内核树构建，Root 方案为官方 **SukiSU Nova**（默认）或 **FinaSU built-in**（`manager=fina`），可选叠加 **SUSFS v2.4.0**。

> [!IMPORTANT]
> **本内核仅适用于 LineageOS 24.0（Android 17）。** crDroid、ColorOS 等其他系统请勿刷入——底包与 LineageOS 严格对齐。

---

## 目录

- [项目特性](#-项目特性)
- [编译规格](#-编译规格)
- [相关仓库](#-相关仓库)
- [工作流使用指南](#-工作流使用指南)
- [FinaSU 使用指南（含隐藏规则与设置）](#finasu-使用指南)
- [SUSFS 使用指南](#-susfs-使用指南)
- [容器支持（Droidspaces，可选）](#-容器支持droidspaces可选)
- [NTsync（默认开启）](#-ntsync默认开启)
- [扩展功能（默认开启）](#-扩展功能默认开启)
- [辅助模块](#-辅助模块)
- [全功能构建与真机验证](#-全功能构建与真机验证)
- [CVE-2026-43499（用户命名空间）](#-cve-2026-43499用户命名空间)
- [疑难排查记录](#-疑难排查记录)
- [刷入指南](#-刷入指南)
- [基带分区备份与应急恢复](#-基带分区备份与应急恢复)
- [致谢与第三方组件](#-致谢与第三方组件)
- [常见问题（FAQ）](#-常见问题faq)
- [版本历史](#-版本历史)

---

## 📌 项目特性

- **LineageOS 官方底包**：由官方 `build-manifest.xml` 锁定内核 / modules / devicetrees 的精确 commit，与手机当前 nightly 严格对齐；也可以直接填官方 `boot.img` 链接。
- **页大小跟随官方**：直接沿用官方 `boot.img` 里的 `CONFIG_ARM64_4K_PAGES=y`（4KB 页 + 3 级页表），不自行更改，确保与 `vendor_dlkm` 原厂模块的 ABI 一致。
- **Root 方案（SukiSU Nova）**：直接编译官方 [SukiSU-Nova/SukiSU-Nova](https://github.com/SukiSU-Nova/SukiSU-Nova) 驱动；管理器固定使用官方最新 release 的 `arm64-v8a` APK（签名证书 `0x35c / 947ae944...`），内核与管理器天然配套。
- **FinaSU 选项（`manager=fina`，每天 21:00 自动全开版）**：自动跟随官方 [LyraVoid/FinaSU](https://github.com/LyraVoid/FinaSU) 最新 release（当前 `v2.0.6`），编译 built-in 内置驱动（SUSFS Inline 后端），自动开启全部内置内核能力与全部 SUSFS 子项 + NoMount；管理器自动使用同一 release 的官方 APK（签名证书 `0x2cc / 2d89b50a...`），内核与管理器签名校验值配套。
- **隐蔽增强（SUSFS，可选）**：开关控制。开启时使用官方 `builtin-new` 驱动 + SUSFS v2.4.0 Inline 钩子；关闭时用官方 release 驱动，不引入任何 SUSFS 代码。
- **规范的内核标识**：版本串格式与官方构建一致（如 `6.6.144-4k-g01ee97578159`，`nobody@android-build`），每次构建按 manifest 的 kernel commit 自动生成。
- **真机验证**：`6.6.144-4k-g01ee97578159`（20261127）已实测 root、模块 WebUI、SUSFS v2.4.0、重启持久性全部正常。

---

## ⚙️ 编译规格

| 配置项 | 规格说明 |
| :--- | :--- |
| **内核基线** | LineageOS 24.0 内核树（Linux 6.6.144） |
| **内核版本串** | `6.6.144-4k-g<sha12>`（按 manifest 自动生成） |
| **目标架构** | `aarch64` / `arm64` |
| **Page Size** | 4 KB（`CONFIG_ARM64_4K_PAGES=y`，`CONFIG_PGTABLE_LEVELS=3`，沿用官方 `boot.img` 配置） |
| **工具链** | AOSP clang，**版本自动跟随官方**：manifest 里 `platform/prebuilts/clang/host/linux-x86` 的 commit + 官方 `boot.img` 内核 banner 的 `based on rXXXXX`（当前为 r596125 / clang 22.0.2） |
| **Root 驱动** | 默认 SukiSU Nova 官方仓库（SUSFS 关：release tag；SUSFS 开：`builtin-new`）；`manager=fina` 时为 FinaSU 官方最新 release 的 built-in 驱动（当前 `v2.0.6` @ `2021267c…`，SUSFS Inline，全部内置能力） |
| **SUSFS** | v2.4.0（可选，`gki-android15-6.6` @ `b41077f9`） |
| **管理器** | 默认：SukiSU Nova 官方最新 release 的 `arm64-v8a` APK（构建时解析 + `digest` 校验）；`manager=fina`：FinaSU 官方最新 release 的 APK（构建时解析 tag/commit/APK/SHA-256 + 签名证书 `0x2cc / 2d89b50a...` 校验） |
| **打包** | magiskboot 重打包 boot.img + AnyKernel3 zip |

---

## 📚 相关仓库

| 仓库 | 作用 | 本项目如何使用 |
|---|---|---|
| [LineageOS/android_kernel_oneplus_sm8750](https://github.com/LineageOS/android_kernel_oneplus_sm8750) | 内核源码（`lineage-24.0`，6.6.144） | **必需**：CI 从官方 manifest 解析 commit 后检出，应用补丁并编译 `Image` |
| [LineageOS/android_kernel_oneplus_sm8750-modules](https://github.com/LineageOS/android_kernel_oneplus_sm8750-modules) | 厂商外置模块源码（audio / camera / graphics / bt 等） | **不参与构建**（只出 `Image`，模块由官方 ROM 的 `vendor_dlkm` / `system_dlkm` 提供）；用于对照模块清单和 CRC |
| [OnePlusAce5Pro-development/android_device_oneplus_sm8750-common](https://github.com/OnePlusAce5Pro-development/android_device_oneplus_sm8750-common) | sm8750 通用设备树（`seventeen` 分支） | **参考**：页大小、boot 布局、官方内核配置来源、模块 load 列表 |
| [OnePlusAce5Pro-development/android_device_oneplus_hummer](https://github.com/OnePlusAce5Pro-development/android_device_oneplus_hummer) | hummer 机型设备树（`uwu-17.0` 分支） | **参考**：机型编译 flags、super 分区、props、firmware |

> 设备树仓库不参与本项目的构建；构建仍然以官方 `build-manifest.xml` + 官方 `boot.img` 为准。

### 从设备树确认到的参数

| 参数 | 设备树里的值 | 我们的实现 |
|---|---|---|
| 页大小 | `BOARD_KERNEL_PAGESIZE := 4096` | 跟随官方 `boot.img`，配置守卫强制一致 |
| Image 名 | `BOARD_KERNEL_IMAGE_NAME := Image` | 编译 `arch/arm64/boot/Image` |
| GKI Image | `BOARD_USES_GENERIC_KERNEL_IMAGE := true` | 一致 |
| boot 布局 | `dtbo` / `init_boot` / `vendor_boot`，`BOARD_INIT_BOOT_HEADER_VERSION := 4` | 只重打包 `boot.img`，其余保持官方 |
| 官方内核配置 | `gki_defconfig` + `vendor/sun_perf.config` + `vendor/oplus/sun_perf.config` | 直接从官方 `boot.img` 提取最终 `.config` |
| 模块加载 | `modules.load`（362）+ `modules.load.system_dlkm`（77），去重 439 | CRC 对照覆盖设备上全部 **593** 个模块；另有 `Module coverage` 任务自动比对两者 |
| 附加编译 flags | `CONFIG_HUMMER_DTB=y`（devicetrees/oplus/Makefile）、`CONFIG_OPLUS_DEVICE_DTBS=y`（sm8750 此版本未引用） | 都只影响 dtbo/DTB 构建；我们只编 `Image` 并保持官方 dtbo，不需要传 |

### 对我们最有用的三点

1. **参数校验**：页大小、Image 名、`boot/init_boot/vendor_boot` 布局都和我们的实现一致。
2. **模块对照**：设备树列出的 439 个模块全部存在于设备上；我们的 CRC 测试覆盖 593 个，没有漏测。`crc-test.yml` 里的 **`Module coverage`** 任务会自动拉取设备树的 `modules.load` 列表，与 `config/device-tree-modules.txt`（基线）和 `config/device-modules.txt`（设备快照）比对；设备树增删模块或期望模块在设备上缺失时会直接失败。
3. **附加编译 flags**：`CONFIG_HUMMER_DTB=y` 和 `CONFIG_OPLUS_DEVICE_DTBS=y` 是 **devicetrees 仓库的 make 变量**，不是内核 Kconfig。`CONFIG_HUMMER_DTB` 在 `oplus/Makefile` 里选择 `hummer-24811-sun-overlay.dtbo`；`CONFIG_OPLUS_DEVICE_DTBS` 在 sm8550 / sm8650 的 `qcom/audio|display|camera` Kbuild 里使用，**sm8750 当前 devicetrees 没有引用它**（设备树仍会传，属无害遗留）。两者都只影响 dtbo/DTB 构建；我们只编 `Image`、`dtbo`/`vendor_boot` 保持官方，所以不需要传。哪天真要自己构建 dtbo，再加到 `make dtbs` 即可。

### 为什么不直接编译这些仓库

- `kernel` / `modules` 的 commit 由官方 manifest 自动解析，不需要手动 clone。
- 设备树仓库只用于核对参数和排查问题，不参与构建。
- 厂商模块（audio / camera / graphics 等）由官方 ROM 的 `vendor_dlkm` / `system_dlkm` 提供；我们只替换 `Image`，避免模块与内核版本错配。

---

## 🤖 工作流使用指南

仓库里只有配置和 workflow；内核源码在构建时按官方 `build-manifest.xml` 现拉。主工作流只有一条：**`.github/workflows/build.yml`**（`Build hummer kernel (LineageOS 24 + SukiSU Nova / FinaSU)`）。

### 触发方式

| 方式 | 说明 |
| --- | --- |
| **定时** | 每天 `10:00 UTC`（北京 `18:00`）默认版、`11:00 UTC`（`19:00`）cgroup 版、`12:00 UTC`（`20:00`）SukiSU 全开版、`13:00 UTC`（`21:00`）FinaSU 全开版；ROM 或管理器有更新就自动编、自动发 Release |
| **手动** | Actions → `Build hummer kernel (LineageOS 24 + SukiSU Nova / FinaSU)` → Run workflow |

### 手动输入

| 输入 | 默认 | 说明 |
| --- | --- | --- |
| `build_date` | 空 | 例如 `20261127`；留空 = 最新 24.0 nightly |
| `manifest_url` | 空 | 直接贴 `.../full/hummer/20261127/build-manifest.xml`，优先于 `build_date` |
| `boot_img_url` | 空 | 直接贴官方 `.../boot.img`，优先于上面两项；会自动反推 manifest 和日期 |
| `manager` | `sukisu` | 管理器/驱动：`sukisu` = SukiSU Nova（默认）；`fina` = FinaSU built-in + 全部内置能力（SUSFS Inline）。`fina` 必须 `enable_susfs=true` 且 `enable_nomount=true` |
| `enable_susfs` | `true` | 是否集成 SUSFS v2.4.0 |
| `sukisu_ref` | `latest` | SukiSU 分支/标签；`latest` 跟随官方最新 release。开启 SUSFS 时强制用 `builtin-new` |
| `susfs_commit` | `b41077f9...` | SUSFS 补丁 commit（`gki-android15-6.6`） |
| `enable_droidspaces` | `true` | 是否集成 Droidspaces 容器支持（SYSVIPC kABI 补丁 + namespace/netfilter 配置） |
| `enable_cgroup_limits` | `false` | 实验：启用 `CFS_BANDWIDTH` / `CGROUP_PIDS`（`--cpus` / `--pids-limit`），自动应用 cgroup-limits kABI 补丁。**必须配合 `tag_suffix`**，否则拒绝运行 |
| `enable_ntsync` | `true` | 集成 NTsync（`/dev/ntsync`，Wine / Proton / Winlator） |
| `enable_extras` | `true` | 扩展：TTL target / NTFS3 |
| `enable_usb_serial` | `false` | 额外 USB 串口驱动（FTDI / CH341 / CP210x / PL2303）；开启时自动用 `-usb` tag |
| `enable_bbr_default` | `false` | 默认拥塞控制设为 BBR（否则保持 cubic）；也可用 `BBR-enable` 模块运行时切换 |
| `enable_nftables` | `false` | 集成 nftables（`NF_TABLES` + `NFT_*`，内建；保持 `struct net` ABI，不含 synproxy / flow offload）。开启且未给后缀时自动用 `-nft-test`（prerelease） |
| `enable_nomount` | `true` | 集成 NoMount 内核（`CONFIG_NOMOUNT=y`，VFS 路径重定向）；`nm` / 元模块仍需单独安装 |
| `tag_suffix` | 空 | Release tag 后缀。`-cgroup` = cgroup 正式变体（不占 Latest）；`*-test` = prerelease；其他值原样用于验证构建 |
| `publish_release` | `true` | 是否创建 GitHub Release（定时任务恒为发布） |
| `force` | `false` | 即使同 tag 的 Release 已存在也重编 |

### 构建流程

```
resolve 任务（约 10 秒）
 ├─ 解析 LineageOS nightly / manifest / boot.img
 ├─ 解析 kernel / modules / devicetrees 的精确 commit
 ├─ 解析管理器包：SukiSU Nova 最新 release（tag + arm64 APK + sha256 digest）或 FinaSU 最新 release（tag + commit + APK + sha256 digest）
 └─ 检查同 tag 的 Release 是否存在（存在则跳过）

build 任务（约 13–20 分钟）
 ├─ 释放磁盘 / 安装依赖
 ├─ 按 commit 检出 kernel、modules、devicetrees（去掉 .git，避免版本串多 "+"）
 ├─ 按 manager 克隆 SukiSU Nova 驱动或 FinaSU（setup.sh --dir）并软链到 drivers/kernelsu
 ├─ [FinaSU] 从 FinaSU/kernel/Kconfig 自动生成全能力 fragment（全部 KSU* 能力开关开启）
 ├─ [SUSFS] 拉 susfs4ksu 补丁 → 打 50 补丁 → 应用两处修复（见下文）
 ├─ [容器] SYSVIPC kABI 补丁；[cgroup 限制] 追加 cgroup-limits kABI 补丁
 ├─ [NTsync] 应用 ntsync 驱动补丁（drivers/misc/ntsync.c + UAPI）
 ├─ [扩展] 合并 TTL / NTFS3；[USB 串口] FTDI / CH341 / CP210x / PL2303
 ├─ [BBR] 可选把默认拥塞控制改为 bbr
 ├─ [nftables] 应用 struct net ABI 补丁 + NF_TABLES / NFT_* 配置（可选）
 ├─ [NoMount] 复制 fs/nomount 源码 + CONFIG_NOMOUNT=y（默认开）
 ├─ 打包辅助模块（NTsync-perm.zip / BBR-enable.zip）
 ├─ 校验 CVE-2026-43499 修复仍在（6.6.144 上游已包含）
 ├─ 下载官方 boot.img（带 sha256 校验）
 ├─ 用 magiskboot 解包 + extract-ikconfig 提取真实 .config（含 BTF）
 ├─ 从官方内核 banner 解析 clang 版本（based on rXXXXX）→ 按 manifest clang commit 恢复/下载对应工具链
 ├─ 合并 config/hummer_sukisu[_susfs].config 或 config/hummer_finasu.config → olddefconfig
 ├─ 校验关键 CONFIG 和 KERNELRELEASE
 ├─ headers_install + 编译 Image（fina 传 KSU_REQUIRE_PREINIT=1 + 管理器签名校验值）
 ├─ magiskboot 重打包 boot.img + 打包 AnyKernel3
 ├─ 下载并校验官方管理器 APK（FinaSU 额外校验 v2 签名证书与内核校验值一致）
 ├─ 写 build-info.txt / kernel.config
 ├─ 上传 artifact
 └─ 发布 Release（定时任务或 publish_release=true）
```

> **配置守卫**：构建会把最终 `.config` 与从官方 `boot.img` 提取的 `.config` 逐项比对；除 `CONFIG_LOCALVERSION`、`CONFIG_LOCALVERSION_AUTO` 和 `CONFIG_TMPFS_XATTR` 外，任何官方选项被打开/关闭都会让构建失败。页大小 / 页表级别（`CONFIG_ARM64_4K_PAGES`、`CONFIG_PGTABLE_LEVELS`）也会单独校验，确保与 `vendor_dlkm` 原厂模块 ABI 一致。各 `enable_*` 开关打开时，它需要的符号会显式登记进守卫白名单（`expected_value`）——比如 `enable_extras` 登记 `CONFIG_NTFS3_FS=y`，`enable_nomount` 登记 `CONFIG_NOMOUNT=y`。白名单之外的偏离一律失败。

### 产物与命名

| 产物 | 命名 |
| --- | --- |
| boot.img | `boot-<日期>-sukisu-susfs.img` / `boot-<日期>-sukisu.img` / `boot-<日期>-finasu-susfs.img` |
| AnyKernel3 | `AK3-<内核版本串>-hummer-<变体>-<日期>.zip` |
| 管理器 | `SukiSU-Nova-manager.apk`（默认）/ `FinaSU-manager.apk`（fina） |
| 元数据 | `build-info.txt`、`kernel.config`、`stock.config` |
| Actions artifact | `hummer-<变体>-<日期>` |
| Release tag | `lineage-24.0-<日期>-hummer-<变体>` |

变体有三种：`sukisu-susfs`（默认）、`sukisu`（关 SUSFS）和 `finasu-susfs`（FinaSU built-in + 全部内置能力）。tag 不同，互不覆盖。

每个 Release 的正文都有 `### SHA-256` 小节，列出 AK3 zip、辅助模块 zip（LogBox / NTsync-perm / BBR-enable）、`boot.img` 和管理器 APK 的校验值，刷前对一下即可，不用自己下载后再算。GitHub 侧也保存了同样的值，可以交叉验证：

```bash
gh api repos/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/releases/tags/<tag> \
  --jq '.assets[] | [.name, .digest] | @tsv'
```

在默认变体基础上还可以发几个**可选变体**：

| 版本 | tag | Latest | 说明 |
|---|---|---|---|
| 默认（推荐） | `lineage-24.0-<日期>-hummer-sukisu-susfs` | ✅ | SUSFS + Droidspaces + NTsync + 扩展 |
| FinaSU 默认版（手动 `manager=fina`） | `lineage-24.0-<日期>-hummer-finasu-susfs` | ❌ | 最新 FinaSU built-in（SUSFS Inline）+ 全部内置能力 + NoMount；不占 Latest |
| **FinaSU 全开版（定时 21:00）** | `lineage-24.0-<日期>-hummer-finasu-susfs-full` | ❌ | 自动启用 `build.yml` 里所有 `enable_*` + 最新 FinaSU 全部内置能力（当前含 cgroup、USB、BBR、nftables）；不占 Latest |
| 可选 cgroup 变体 | `lineage-24.0-<日期>-hummer-sukisu-susfs-cgroup` | ❌ | 同上 + `--cpus` / `--pids-limit` |
| 可选 USB 串口变体 | `lineage-24.0-<日期>-hummer-sukisu-susfs-usb` | ❌ | 默认 + FTDI / CH341 / CP210x / PL2303 |
| cgroup + USB | `lineage-24.0-<日期>-hummer-sukisu-susfs-cgroup-usb` | ❌ | 两者都带 |
| **全开版（定时 20:00）** | `lineage-24.0-<日期>-hummer-sukisu-susfs-full` | ❌ | 自动启用 `build.yml` 里所有 `enable_*`（当前：SUSFS、Droidspaces、cgroup、NTSync、extras、USB、BBR、nftables、NoMount） |
| nftables 测试 | `lineage-24.0-<日期>-hummer-sukisu-susfs-nft-test` | ❌ | 默认 + nftables（不含 synproxy / flow offload） |
| 全开 + nftables | `lineage-24.0-<日期>-hummer-sukisu-susfs-full-nft-test` | ❌ | 全开 + nftables |
| 全开 + NoMount + nftables | `lineage-24.0-<日期>-hummer-sukisu-susfs-full-nomount-nft` | ❌ | 全开 + nftables + NoMount 内建 |

> 定时 20:00（SukiSU）和 21:00（FinaSU）的“全开”都会自动读取 `workflow_dispatch` 下所有 `enable_*` 输入并全部置为 `true`；以后新增 `enable_*` 不需要再改全开列表（但仍需把功能接入 resolve / build 步骤）。FinaSU 新版新增的内置能力 Kconfig 开关也会从 `FinaSU/kernel/Kconfig` 自动发现并全部开启。同日期同 tag 的 Release 已存在且管理器未变时仍会跳过。

带 `tag_suffix` 的版本都是正式 Release（不是 prerelease），但**不占用 Latest 标记**；只有 `*-test` 后缀才是 prerelease。默认版用空 suffix 构建，占 Latest；`finasu-susfs` 即使不带 suffix 也不会抢占 Latest（Latest 始终留给默认 SukiSU 版），可用 `-test` 后缀发 prerelease 验证构建。

cgroup / USB 变体用 `tag_suffix=-cgroup` / `-usb` 构建；USB 串口如果手动开启而没填 suffix，会**自动加 `-usb`**，不会覆盖默认版。

想一次开启全部功能（cgroup + USB 串口 + BBR 默认），手动触发并设置 `tag_suffix=-full`：

```
enable_cgroup_limits=true
enable_usb_serial=true
enable_bbr_default=true
tag_suffix=-full
```

`-full` 是正式 Release，但不占 Latest；现在由定时任务每天 20:00（SukiSU）和 21:00（FinaSU）自动发布（也可以手动触发）。

定时任务每天跑四次：

- `0 10 * * *`（北京时间 18:00）→ SukiSU 默认版
- `0 11 * * *`（北京时间 19:00）→ SukiSU cgroup 变体
- `0 12 * * *`（北京时间 20:00）→ SukiSU 全开版
- `0 13 * * *`（北京时间 21:00）→ FinaSU 全开版（最新 FinaSU + 所有 `enable_*`）

四套都会先看同 tag 的 Release 是否存在，并比较现有 Release 里的管理器版本（`build-info.txt` 的 `manager` / `manager_release` / `manager_apk_sha256`）：

- **LineageOS 没出新 nightly、管理器也没更新** → 跳过
- **LineageOS 出新 nightly** → tag 日期变化，四套都会重建
- **SukiSU Nova 或 FinaSU 发了新 release** → 即使日期相同，也会重建并覆盖同 tag 的 Release
- **FinaSU 新 release 新增内置能力 / Kconfig 开关** → 自动启用并重建

所以“ROM 或管理器有更新就发新版”。手动触发时仍然自己勾选。

### 什么时候跳过 / 什么时候发布

- `resolve` 阶段发现同 tag 的 Release 已存在且 `force=false` → 先比较 Release 里的 `build-info.txt`：管理器类型、release 版本和管理器 APK SHA-256 都没变才跳过；SukiSU Nova / FinaSU 更新都会触发重建。
- 定时任务：每天四次（SukiSU 默认版 / cgroup 版 / 全开版、FinaSU 全开版），`github.event_name == 'schedule'` → 成功后**一定发布**。
- 手动任务：`publish_release=true` 才发布；填 `false` 只上传 artifact，适合验证构建。
- 编译失败不会产生 Release。

### 更新策略

- **LineageOS 更新**：不用改任何 pin，manifest 换了就自动跟随。手机先 OTA 到同一 nightly。
- **SukiSU Nova 更新**：管理器自动跟随官方最新 release；驱动按 `sukisu_ref`。管理器只是版本升级、签名没变时旧内核仍可用。
- **FinaSU 更新**：自动跟随官方最新稳定 release（tag / commit / APK / SHA-256）；驱动 Kbuild 无条件编入的内核能力随源码自动更新，Kconfig 里新增的能力开关由 `scripts/finasu_capabilities.py` 自动全部开启。若上游改了接入契约（例如移除 SUSFS Inline 调用点或更换管理器签名证书），构建会 fail-safe 失败、不会发出坏包，届时再按报错更新对应 pin。
- **SUSFS / AnyKernel3 / Magisk**：改对应 commit / sha256。SUSFS 与内核版本强相关，建议先验证再发；FinaSU 侧的 Inline 兼容性每次构建都会用上游 `check_susfs_inline.sh` 校验。
- 所有第三方源码都钉到 commit，下载的 APK 校验 sha256；`actions/checkout` 不持久化凭据。

#### 人工钉定清单

| 项目 | 位置（`.github/workflows/build.yml`） | 当前值 | 更新方式 | 自动？ |
|---|---|---|---|---|
| **SUSFS** | input `susfs_commit` | `b41077f9…` | 改默认值，或触发时填 input | 手动 |
| **SukiSU 驱动** | input `sukisu_ref` | `latest`（SUSFS 时实际是 `builtin-new` 分支 tip） | 填 tag / commit 可固定；分支 tip 会移动 | 半自动 |
| **SukiSU 管理器 APK** | `resolve` 时从官方 latest release 解析 | 当前 v3.0.0，`1202adb8…` | 不需要手动 | 自动 |
| **FinaSU** | `resolve` 时从官方 latest release 解析 | 当前 `v2.0.6` @ `2021267c…`；APK `7bdb0440…` | 不需要手动；只有上游更换管理器签名证书时才改 `FINASU_EXPECTED_SIZE/HASH` | 自动 |
| **NoMount 内核** | `NOMOUNT_COMMIT`（step env + build env） | `dcd77d03…`（v2.3.1） | 改 env；用户态元模块需单独更新 | 手动 |
| **Droidspaces SYSVIPC 补丁** | `DROIDSPACES_COMMIT`（step env） | `77e63323…` | 改 step env | 手动 |
| **cgroup kABI 补丁** | `CGROUP_KABI_COMMIT`（step env） | `dc0f76be…` | 改 step env | 手动 |
| **NTsync 补丁** | `NTSYNC_COMMIT`（step env） | `dc0f76be…` | 改 step env | 手动 |
| **AnyKernel3** | `AK3_REPO` + `AK3_COMMIT` | `osm0sis/AnyKernel3` @ `41f04bdb…` | 改 env | 手动 |
| **Magisk（仅 magiskboot）** | `MAGISK_APK_URL` + `MAGISK_SHA256` | v31.1 / `89cefac0…` | 同时改 URL 和 SHA | 手动 |
| **clang** | 自动：manifest clang commit + 官方 boot.img banner；fallback `CLANG_REV` / `CLANG_SHA` | fallback `clang-r596125` / `29182889…` | 一般不用动；改 fallback 才需要编辑 env | 自动（带 fallback） |
| **内核 / modules / devicetrees** | `resolve_build.py` 解析 manifest | 当前 `01ee9757…` / `95464088…` / `d77b6851…` | 不需要手动 | 自动 |

注意：

- cgroup 和 NTsync 共用 Goldzxcbug 仓库的同一个 commit（`dc0f76be…`），改一个要同步另一个。
- 改任何 pin 后，建议先跑一次 `CRC test (cgroup limits kABI)` 确认 **0 / 593**，再发正式版。
- clang 的 manifest commit 和版本目录都自动解析；只有官方内核缺少 banner 时才会用到 fallback。
- 定时构建自动跟随 LineageOS nightly、SukiSU Nova 最新 release 和 FinaSU 最新 release；SUSFS / NoMount / Droidspaces / Goldzxcbug / AnyKernel3 / Magisk 仍是固定 pin，上游更新不会自动触发构建。要升级就改 pin，再手动 Run 或等新的 nightly。
- SukiSU Nova / FinaSU 管理器发新 release 会触发重建（skip 逻辑会比较 `manager_release` 和 `manager_apk_sha256`）；但 SukiSU 驱动在 SUSFS 下跟的是 `builtin-new` 分支 tip，只有真正构建时才解析，不会单独触发。

## FinaSU 使用指南

### 目录

- [自动构建与自动更新](#自动构建与自动更新)
- [刷入与首次设置](#刷入与首次设置)
- [全部内置能力](#全部内置能力)
- [SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则)
- [NoMount 与旧元模块](#nomount-与旧元模块)
- [模块与日志清理建议](#模块与日志清理建议)
- [常见问题](#常见问题)
- [已验证记录（2026-12-17 真机）](#已验证记录2026-12-17-真机)

---

### 自动构建与自动更新

FinaSU 既有手动入口（把 `manager` 选为 `fina`），也有每天 21:00（北京时间）的自动全开版定时任务：

- **自动跟随版本**：`resolve` 阶段通过 `repos/LyraVoid/FinaSU/releases/latest` 自动取最新稳定 release 的 tag、tag 对应 commit、唯一的管理器 APK（`<app>_v<version>_<code>-<type>.apk`）及其 SHA-256 digest；`/releases/latest` 自动跳过 prerelease / draft。当前为 `v2.0.6`（commit `2021267c6a532ebe46354cfeb6211baf15919d13`，APK `7bdb0440…`）。构建时保留 `.git` 让 `KSU_VERSION_FULL` 报告真实 tag/commit。
- **定时全开版**：`0 13 * * *`（北京时间 21:00）自动以 `manager=fina` 构建，`full_profile.py` 把 workflow 所有 `enable_*` 开关置为 `true`，tag 为 `lineage-24.0-<日期>-hummer-finasu-susfs-full`（正式 Release，不占 Latest）。手动触发同样可选 `manager=fina` + 任意开关组合，例如 `tag_suffix=-fina-test` 发 prerelease 验证。
- **自动跟随内置能力**：FinaSU 的 `kernel/Kbuild` 无条件编入的功能对象随新 release 源码自动更新；Kconfig 里的 `KSU*` 能力开关由 `scripts/finasu_capabilities.py` 在每次构建时从 `FinaSU/kernel/Kconfig` 自动发现并全部置 `y`（仅 `KSU_HOOK_TRACEPOINT`、`KSU_DEBUG`、`KSU_DISABLE_MANAGER`、`KSU_DISABLE_POLICY`、`KSU_X86_PATCH_SYSCALL_DISPATCHER` 及未来 `*_DEBUG*` / `KSU_DISABLE_*` 保持关闭），构建校验阶段还会断言最终 `.config` 与 Kconfig 一致。因此 FinaSU 新 release 新增能力开关不需要手改配置。
- **接入方式**：`FinaSU/kernel/setup.sh --dir <FinaSU>` 把 `drivers/kernelsu` 软链到 FinaSU `kernel/`；基础配置用 `config/hummer_finasu.config`，再叠加自动生成的全能力 fragment。
- **全部内置能力**：`CONFIG_KSU=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y`（不启用 Tracepoint）、`CONFIG_KSU_DYNAMIC_MANAGER=y`，Kbuild 无条件编入 sucompat、kernel_umount、sulog、adb_root、selinux_hide、avc_spoof、shell_su_adb_only、uts_view、mount_view_filter、module_blacklist、netisolate、preinit、supercall、SELinux hooks、app profile / allowlist 等内核能力；SUSFS 10 个子项（含 `ENABLE_LOG` / `SPOOF_CMDLINE_OR_BOOTCONFIG`）全开，NoMount 内建（`CONFIG_NOMOUNT=y`，`enable_nomount=false` 会被拒绝）。
- **签名校验**：编译时传入 `KSU_REQUIRE_PREINIT=1`、`KSU_EXPECTED_SIZE=0x2cc`、`KSU_EXPECTED_HASH=2d89b50a…`，与官方管理器 APK 的 v2 签名证书一致；下载 APK 后还会用 `scripts/verify_apk_signer.py` 重新校验 APK v2 签名证书的长度和 SHA-256（并拒绝 v3/v3.1），上游更换签名证书时构建会直接失败，不会发出管理器无法识别的包。构建前先 `headers_install` 生成 preinit runner 需要的目标 UAPI 头。
- **SUSFS 兼容**：仍使用 `susfs_commit`（默认 `b41077f9…`，SUSFS v2.4.0）；构建时运行 FinaSU 的 `kernel/tools/check_susfs_inline.sh`，缺少任一 `ksu_handle_*` 直调点即失败，不会回退 Tracepoint。SUSFS 的 `setprocattr` 修复同样会应用。
- **运行时开关**：这些能力都会编进内核，具体开关和规则在 FinaSU 管理器里管理（Folk Mount、FolkZygisk、Sui、NoMount/UTS View/net-isolate 等用户态能力也都在管理器里）。FinaSU 管理器自带的 `force_feature` 可以在管理器里强制某些内核特性默认值（被强制的项管理器会标 `[FORCED]` 且禁止覆盖），构建脚本不预设这些值，避免替用户锁定 `adb_root` / `shell_su_adb_only` 等敏感默认。
- **产物**：`boot-<日期>-finasu-susfs.img`、`FinaSU-manager.apk`；Full FinaSU Release tag `lineage-24.0-<日期>-hummer-finasu-susfs-full`，默认 FinaSU tag `lineage-24.0-<日期>-hummer-finasu-susfs`（可加 `-test` 发 prerelease）。`fina` 要求 `enable_susfs=true`、`enable_nomount=true`，不满足会在 resolve 阶段直接报错。

#### 更新时机

- 每天 21:00 的 FinaSU 全开版任务会检查 LineageOS 最新 nightly 和 FinaSU 最新正式 release；**LineageOS 出新 nightly 或 FinaSU 发新 release** 都会触发构建并更新同名 Release。
- FinaSU 只跟最新**正式 release**，不跟 main 分支未发版的 commit，也不跟 prerelease / draft。
- FinaSU 新 release 若新增 `KSU*` 能力开关，会在构建时自动开启；若上游移除 SUSFS Inline 直调点、更换管理器签名证书或引入不兼容的接入契约，构建会 fail-safe 失败，不会发出坏包。
- SUSFS 补丁仍固定为 v2.4.0（`b41077f9…`），不会自动跟随 FinaSU 文档里的 SUSFS pin；若未来 FinaSU 需要更新版 SUSFS，构建检查会失败，需要人工更新 `susfs_commit` 后验证。

#### FinaSU 变体与命名

| 版本 | tag | Latest | 说明 |
|---|---|---|---|
| FinaSU 默认版（手动 `manager=fina`） | `lineage-24.0-<日期>-hummer-finasu-susfs` | ❌ | 最新 FinaSU built-in（SUSFS Inline）+ 全部内置能力 + NoMount；不占 Latest |
| FinaSU 全开版（定时 21:00） | `lineage-24.0-<日期>-hummer-finasu-susfs-full` | ❌ | 在默认 FinaSU 基础上自动启用 workflow 所有 `enable_*`（当前含 Droidspaces、cgroup 限制、NTsync、extras、USB 串口、BBR 默认、nftables）；不占 Latest |
| FinaSU 测试版 | 加 `tag_suffix=-fina-test` 等 `*-test` 后缀 | ❌ | prerelease，仅用于验证构建 |

产物：`boot-<日期>-finasu-susfs.img`、`AK3-<内核版本串>-hummer-finasu-susfs-<日期>.zip`、`FinaSU-manager.apk`（原始下载文件是官方 `<app>_v<版本>_<构建号>-release.apk`，仓库 Release 里统一命名为 `FinaSU-manager.apk`）。

> 当前全开版包含 `enable_cgroup_limits=true`（实验性的 `CFS_BANDWIDTH` / `CGROUP_PIDS` cgroup 限制）；如果只求稳定、不需要 `--cpus` / `--pids-limit`，优先用 FinaSU 默认版或手动关闭 `enable_cgroup_limits` 的构建。全开版与默认版使用同一份 FinaSU 管理器/签名校验值。

---

### 刷入与首次设置

#### 刷入前确认

1. 手机当前 ROM 必须是 LineageOS 24.0，且与 Release 的 `BUILD_DATE` / 内核版本串对应（例如 `6.6.144-4k-g01ee97578159`）；先 OTA 到同一 nightly 再刷内核。
2. 备份当前 `boot` 分区（Kernel Flasher / Recovery 备份，或保留官方同版本 `boot.img` 以便回滚）。
3. 刷入方式：Kernel Flasher / ReKernelFlasher 刷 `AK3-*.zip`，或 Recovery / fastboot 刷 `boot-<日期>-finasu-susfs.img`；首次刷入如 AVB 报错，按 [刷入指南](docs/flash-and-recovery.md) 补 `fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img`。

#### 管理器（必须配套）

- 从**同一个 Release** 下载并安装 `FinaSU-manager.apk`（官方包名 `me.yuki.fina`，当前 `v2.0.6` / versionCode `33434`）。
- 内核按官方 FinaSU 管理器签名证书校验（`0x2cc / 2d89b50a…`），管理器 APK 不要单独升级，也不要混用 SukiSU Nova / KernelSU 管理器；等下一次内核构建一起更新。
- 不需要安装旧 NoMount 元模块或 SUSFS Manager 模块（见下文各节）。

#### 首次开机检查

打开 FinaSU 管理器 → **主页**，确认：

- 管理器版本：`v2.0.6 (33434-x)`
- 内核版本：与本 Release 一致（如 `6.6.144-4k-g01ee97578159`）
- 内核完整版本：`v2.0.6-<commit>@HEAD`（保留 `.git` 的版本信息）
- 钩子类型：`SUSFS Inline Syscall Redirect`
- SUSFS：`v2.4.0 · Built-In · 无需应用`
- SELinux：`强制执行`（enforcing）
- 模块挂载：显示当前使用的 Folk Mount provider（内置 Magic Mount、内置 VFS/NoMount 或 metamodule）

命令行核对编译项（`/proc/config.gz` 普通 shell 可读）：

```bash
adb shell "zcat /proc/config.gz | grep -E '^CONFIG_KSU_HOOK_SUSFS_INLINE=|^CONFIG_KSU_SUSFS=|^CONFIG_NOMOUNT=|^CONFIG_USB_SERIAL_FTDI_SIO='"
```

应看到 `CONFIG_KSU_HOOK_SUSFS_INLINE=y`、`CONFIG_KSU_SUSFS=y`、`CONFIG_NOMOUNT=y`、`CONFIG_USB_SERIAL_FTDI_SIO=y`（全开版还包含 CH341/CP210x/PL2303 与 `CONFIG_USB_SERIAL=y`）。

> 注意：FinaSU 默认不授予 `com.android.shell` root（超级用户里显示 `UMOUNT`），所以 `adb shell su` 报 `inaccessible or not found` 是正常现象。需要 root shell 时在 FinaSU **超级用户 → Shell → 超级用户** 临时打开，用完建议关回去。

#### 功能页建议初始状态

设置 → **功能**：

| 项目 | 建议 | 说明 |
|---|---|---|
| 卸载模块（总开关） | 开 | 允许 App 按 Profile 卸载模块挂载 |
| 默认卸载模块 | 开 | 未自定义 Profile 的 App 默认看不到模块修改 |
| 自定义卸载挂载点 | 按需 | 一般不用填 |
| FinaSU Hide | 按需开 | 隐藏一部分 Bootloader 解锁相关属性 |
| 隐藏挂载记录 | 开 | 从 App/隔离进程的 `/proc` 挂载视图移除 root 与模块挂载记录 |
| AVC 日志伪装 | 开 | 隐藏 SELinux 审计日志中的 KSU 目标上下文 |
| SU 日志 | 按需 | 记录 root 事件到日志文件；不想留操作记录可关闭 |
| 允许任意应用成为动态管理器 | 关（默认） | 实验选项，日常不需要打开 |
| FolkZygisk | 按需开 | 使用 Zygisk 模块（如 LSPosed）或 Sui 时开启；开启通常需重启 |
| Sui | 按需开 | 使用 Shizuku API 后端时开启，依赖 FolkZygisk |
| Folk Mount | 自动即可 | 需要 NoMount VFS 时再选内置 (VFS)/NoMount |
| NoMount | 按需 | 见 [NoMount 与旧元模块](#nomount-与旧元模块) |

#### 刷入后首次准备清单

1. 安装同 Release 的 `FinaSU-manager.apk`，打开授权 root 给常用 root 应用；不需要 root 的 App 保持默认/UMOUNT。
2. 主页核对：内核版本串、`v2.0.6-<commit>@HEAD`、`SUSFS Inline Syscall Redirect`、`SUSFS v2.4.0 · Built-In`、SELinux/Seccomp 状态。
3. 设置 → 功能：按上表打开 `卸载模块总开关`、`默认卸载模块`、`隐藏挂载记录`、`AVC 日志伪装`；需要 Zygisk 模块（如 LSPosed）就开启 `FolkZygisk` 后重启；需要 Shizuku 后端再开 `Sui`。
4. 卸载旧的 `nomount` 元模块（如果装过）；如果只想用内置 Magic Mount，保持 Folk Mount = 自动即可；要用 NoMount VFS 再按 [NoMount 与旧元模块](#nomount-与旧元模块) 切换。
5. 卸载旧的 `susfs_manager` 模块（如果装过），按 [SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则) 在 FinaSU 中配置隐藏规则，开启 `开机自动应用`，保存 → 立即应用 → 重启。
6. 清理 `/sdcard/Download` 里的旧安装包/内核 zip，按需关闭 `SU 日志` 并清理 `/data/adb/ksu/log` 旧日志。
7. 用 `adb shell` 或 root 终端核对内核配置（见下文命令）。

---

### 全部内置能力

#### FinaSU 官方"内置能力"

FinaSU 上游把这些称为 built-in capabilities（随 FinaSU 发布的 `ksud` 和管理器提供运行时支持，不是单独安装的普通模块）：

| 能力 | 所在层 | 说明 |
|---|---|---|
| **Folk Mount** | 管理器 / ksud | 模块挂载引擎：内置 Magic Mount、Metamodule、内置 VFS/NoMount、关闭等模式 |
| **FolkZygisk** | 管理器 / ksud | 内置 Zygisk 提供者，供 Zygisk 模块和 Sui 使用 |
| **Sui** | 管理器 / ksud | Shizuku API 后端，依赖可用的 Zygisk 提供者（内置 FolkZygisk 或兼容外部提供者） |
| **NoMount** | 内核 + 管理器/ksud | VFS 路径重定向后端；本仓库内核内建 `CONFIG_NOMOUNT=y`，用户态规则由 FinaSU 提供 |
| **UTS View** | 内核 + 管理器 | 按应用伪装 `uname` 内核信息（对应内核 `uts_view` 能力） |
| **网络隔离（net-isolate）** | 内核 + 管理器 | 按 UID 阻止应用建立新的网络连接（对应内核 `netisolate` 钩子） |
| **SUSFS** | 内核补丁 + FinaSU 接入 | 内核隐藏能力；需源码集成 SUSFS 补丁（本仓库固定 v2.4.0）并开启 FinaSU 的 SUSFS 管理 |

#### 编译进内核的全部能力

- **内核特性开关（`policy/feature.c`，全部可用）**：`su_compat`、`kernel_umount`、`sulog`、`adb_root`、`selinux_hide`、`avc_spoof`、`shell_su_adb_only`、`dynamic_manager_grants`、`uts_view`、`mount_view_filter`。
- **Kbuild 无条件编入的对象**：`module_blacklist`、`netisolate`、LSM hook、setuid hook、syscall inline hook、`tp_marker`、`init_module_filter`、supercall / dispatch / perm、allowlist、app profile、feature、uid policy、boot_event、ksud_integration、btf_parser、SELinux inode/rules/sepolicy、sulog event/fd、preinit runner、APK 签名校验 / 包监听 / throne tracker / dynamic manager、SUSFS extension。
- **SUSFS 10 个子项全开**：`SUS_PATH`、`SUS_MOUNT`、`SUS_KSTAT`、`SPOOF_UNAME`、`ENABLE_LOG`、`HIDE_KSU_SUSFS_SYMBOLS`、`SPOOF_CMDLINE_OR_BOOTCONFIG`、`OPEN_REDIRECT`、`SUS_MAP`、`PRIORITY_UID_FILTER`。
- **关键 Kconfig**：`CONFIG_KSU=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y`、`CONFIG_KSU_DYNAMIC_MANAGER=y`、`CONFIG_NOMOUNT=y`；未启用 Tracepoint / `KSU_MANUAL_HOOK`。
- 未添加 `CONFIG_KSU_NOPRINTK`；`force_feature` 不通过 boot cmdline 预设，敏感特性（如 `adb_root`、`shell_su_adb_only`）保持默认关闭，由管理器里手动开关。

> 这些能力是编进内核的**能力**；实际是否生效仍取决于 FinaSU 管理器里的运行时开关、App Profile 和 SUSFS 规则。

#### 各内置能力的开启方式与注意事项

- **FolkZygisk**：设置 → 功能 → FolkZygisk 打开 → 重启。主页显示 `内置 FolkZygisk · 已注入` 后，Zygisk 模块（如 LSPosed）才可用；已安装外部 Zygisk 提供者时它可能让位，按页面"运行详情"确认实际 provider。
- **Sui**：先确保 FolkZygisk 已注入，再在功能页开启 Sui → 重启；主页 Sui 显示已启用后，在 Sui 页面给目标应用授权 Shizuku API。Sui 本身不是 Zygisk 提供者。
- **Folk Mount**：设置 → 功能 → Folk Mount，可选 自动 / 内置 (Magic Mount) / 仅 Metamodule / 内置 (VFS)/NoMount / 关闭；修改只对下次启动生效，主页"模块挂载"显示本次实际 provider。日常用自动即可。
- **NoMount**：由 Folk Mount 的 VFS 模式驱动（不是单独开关），详见 [NoMount 与旧元模块](#nomount-与旧元模块)。
- **UTS View（内核信息伪装）**：设置 → 功能 → 内核信息伪装（UTS View）；可按应用或全局设置 `release` / `version` 等字段。字段必须保持自洽，错误组合可能引发兼容问题；UTS View 与 SUSFS 的"伪装 uname"不能同时占用身份伪装通道。
- **网络隔离（net-isolate）**：设置 → 功能 → 网络隔离；选择普通隔离等模式并勾选目标应用，保存后立即更新内核规则。已有连接不保证立刻断开；不要误选系统组件或自身进程。
- **SUSFS**：设置 → 功能 → SUSFS，按 [SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则) 配置。

---

### SUSFS 使用与隐藏规则

#### 管理方式

- 主页应显示 `SUSFS v2.4.0 · Built-In · 无需应用`。
- 打开 **设置 → 功能 → SUSFS**，确认概览：
  - `SUSFS Provider：Built-In v2.4.0 · GKI`
  - 管理方式：**FinaSU 管理**（使用独立 FinaSU 配置，保存在 `/data/adb/ksu/finasu-susfs/`，不安装 `ksu_susfs`，不修改第三方设置）
- **不要**同时安装旧 SUSFS Manager 模块（`susfs_manager`）或第三方 `ksu_susfs`；不要在未停用其他写入方时切到"外部管理"。
- FinaSU 的 SUSFS 规则和内置 **FinaSU Hide** 是两套不同东西：FinaSU Hide 负责隐藏 Bootloader/调试相关属性；`/proc/cmdline`、`/proc/bootconfig` 的伪装要靠 SUSFS 的"伪装 cmdline / bootconfig"。

#### 第一步：功能页推荐开关

见[功能页建议初始状态](#功能页建议初始状态)。核心四项：`卸载模块（总开关）` 开、`默认卸载模块` 开、`隐藏挂载记录` 开、`AVC 日志伪装` 开；`FinaSU Hide` 按需；`SU 日志` 按需（想少留痕迹就关）。

#### 第二步：SUSFS → 概览

- 打开 **开机自动应用**（默认关闭；安全模式会跳过所有应用操作）。
- 每次修改配置后：**保存 → 立即应用**；涉及规则移除、动态 kstat 等操作需要重启，按页面提示即可。
- 可用 **导出 JSON** 备份配置；换内核/重刷后可用 **导入 JSON** 恢复 FinaSU 配置（只替换 FinaSU 保存的配置，不会清除第三方规则）。

#### 第三步：SUSFS → 基础设置

| 项目 | 建议值 | 说明 |
|---|---|---|
| 隐藏 SUSFS 挂载 | 启用 | 隐藏 SUSFS 相关挂载痕迹 |
| SUSFS 日志 | 关闭 | 关闭 SUSFS 内核日志，减少日志痕迹；排查问题时可临时开启 |
| AVC 伪装 | 启用 | 隐藏 SELinux 审计日志中的 KSU 目标上下文 |
| 伪装 uname | 不管理 / 使用真实字段 | 本内核版本串与官方格式一致，通常不需要伪装；它与 UTS View 不能同时占用身份伪装通道 |
| 伪装 cmdline / bootconfig | 可选（见下文） | 仅保存替换文本；不读取实时值，删除配置不会自动还原已生效伪装 |
| App UID 检测阻断 | 先留空 | 只有明确有 App 通过 priority/ioprio 接口探测时，再选择要保护的应用 |

#### 第四步：SUSFS → 路径隐藏（隐藏规则）

打开 **路径隐藏 → 添加规则 → 批量添加规则**，每行填一条绝对路径。针对本仓库当前默认模块（`zygisk_lsposed`、`droidspaces`）和 FinaSU/LSPosed 运行目录，推荐：

```text
/data/adb/ksu
/data/adb/ksu/log
/data/adb/ksu/bin
/data/adb/ksu/lib
/data/adb/ksu/zygisk
/data/adb/ksu/finasu-susfs
/data/adb/ksu/module_configs
/data/adb/ksud
/data/adb/lspd
/data/adb/modules
/data/adb/modules/zygisk_lsposed
/data/adb/modules/droidspaces
/data/adb/modules_update
```

填写说明：

- 默认保持 **仅解析一次路径** 即可；如果模块更新/重建后发现隐藏失效，再编辑规则打开 **对新应用进程重复生效**。
- FinaSU 提示路径规则不是递归隐藏整个目录，所以 `/data/adb/ksu`、`/data/adb/modules` 下的关键子目录也一并列出。
- 这些规则作用于非 root 应用进程（由 SUSFS 的路径隐藏钩子处理）；不会影响 root/shell 里模块脚本自己的文件访问。
- 不要通过 SUSFS 隐藏 FinaSU 管理器包名（路径规则不管包名，且可能影响管理器）；也不要添加不存在的路径（如已删除的 `/data/adb/metamodule`）。
- 如果添加后 FinaSU 管理器或某个 App 行为异常，先移除对应规则（尤其是 `/data/adb/ksu`），重启验证。

#### 第五步：其他标签页

- **文件伪装 → 隐藏内存映射**：先留空。只有检测 App 在 `/proc/pid/maps` 里确实看到某个具体文件路径时，再把那个**文件路径**加进去（不要填目录）。
- **文件伪装 → 文件元数据伪装（kstat）**：先留空；需要伪装 stat 元数据时再加，且通常需要下次正常启动生效。
- **重定向**：留空。`OPEN_REDIRECT` 会改变文件打开目标，配置错误容易影响 App，无明确需求不要加。
- **扩展**：Built-In provider 通常不提供 LKM 专属扩展，留空即可。

#### 第六步：保存、应用、重启与验证

1. 点 **保存**，再点 **立即应用**；
2. 重启手机（部分操作需要重启或在下次正常启动生效）；
3. 回 **设置 → 功能 → SUSFS → 概览**，确认上次应用回执没有失败项；
4. 用目标检测 App/场景自行验证；FinaSU 提示"内核已确认"只代表内核接受了操作，不等于隐藏效果已被独立证明。

#### 关于"伪装 cmdline / bootconfig"（可选进阶）

- 当前内核 `/proc/cmdline` 中会带 `oplusboot.verifiedbootstate=orange`、`oplusboot.secure_type=3` 等解锁标志；普通系统属性可由 **功能 → FinaSU Hide** 处理，但它**不修改** `/proc/bootconfig` 和 `/proc/cmdline`。
- **FinaSU Hide 能做什么**：对已存在的属性进行伪装/清理（如 `ro.boot.vbmeta.device_state`、`ro.boot.verifiedbootstate`、`ro.boot.flash.locked`、`ro.boot.veritymode`、对应的 `vendor.boot.*`、`ro.boot.warranty_bit` / `ro.warranty_bit` / `ro.vendor.boot.warranty_bit` / `ro.vendor.warranty_bit`、`ro.secureboot.lockstate`、`ro.boot.realmebootstate`、`ro.boot.realme.lockstate`、`ro.debuggable`、`ro.adb.secure`、`ro.secure`，并删除存在的 `service.adb.root`）；不存在的属性不会凭空创建。
- **FinaSU Hide 不能做什么**：不解决 Play Integrity / keybox / 硬件密钥认证，不改 `/proc/bootconfig`、`/proc/cmdline`，也不隐藏 USB 调试、无线调试或 ADB Root 期间的 `adbd` root 身份；需要这些配合 SUSFS 伪装和日常使用习惯。
- 如果检测面需要 `cmdline`/`bootconfig` 也伪装：
  1. 先给 Shell 临时 root（或使用 root 终端），读取真实 `/proc/bootconfig`（GKI 下 SUSFS 的 `SPOOF_CMDLINE_OR_BOOTCONFIG` 目标是 `/proc/bootconfig`）：

     ```bash
     adb shell su -c 'cat /proc/bootconfig' > bootconfig-original.txt
     ```

     FinaSU 默认没给 `Shell` root，`su` 会报不可用；在 FinaSU **超级用户 → Shell → 超级用户** 临时打开即可，用完关回去。
  2. 检查其中与解锁相关的字段：

     ```bash
     grep -E 'verifiedboot|vbmeta|flash\.locked|verity|warranty|secureboot|realmeboot|lockstate' bootconfig-original.txt
     ```

  3. 只修改解锁相关字段并保持其他字段格式不变（例如 `androidboot.verifiedbootstate` 从 `orange` 改为 `green`、`androidboot.vbmeta.device_state` 从 `unlocked` 改为 `locked`、`androidboot.flash.locked` 从 `0` 改为 `1`、`androidboot.veritymode` 保持 `enforcing`；`oplusboot.*` 字段按真实内容处理，不要留下自相矛盾的组合）；
  4. 打开 **SUSFS → 基础设置 → 伪装 cmdline / bootconfig**，粘贴修改后的文本（非空、少于 8192 UTF-8 字节，允许换行/制表符，不能包含其他控制字符），保存并应用/重启；
  5. 重启后验证：用 root 读取 `/proc/bootconfig` 确认已替换，并检查检测 App 的效果；要恢复真实值：点 **恢复真实 cmdline / bootconfig** 并立即应用。
- 不确定格式时不要凭感觉写：把真实 `/proc/bootconfig` 内容发给我，可以帮你生成一份要粘贴的替换文本。

#### 共享设置被外部修改警告

如果功能页出现 **"共享设置已被外部修改"**（例如 `AVC 日志伪装: 关闭 → 开启`），说明旧模块/旧管理器在 FinaSU 保存设置后又改了内核运行值：

1. 在 FinaSU 功能页把对应开关关闭再打开，重新保存当前想要的值；
2. 如果仍未消掉，用 root 执行 `/data/adb/ksu/bin/ksud feature set <名称> <0|1>` 重新对齐基线；
3. 刷新页面确认警告消失。

#### 旧 SUSFS Manager / NoMount 残留清理

如果之前装过 `susfs_manager` 或 `nomount` 模块，卸载后建议检查并清理：

```bash
## 1. 确认模块目录已无旧模块（或只剩你正常使用的模块）
ls /data/adb/modules /data/adb/modules_update

## 2. 确认旧 SUSFS Manager 残留（FinaSU 不使用这些文件）；确认不需要后删除
ls -l /data/adb/ksu/susfs_config \
      /data/adb/ksu/log/susfs_post_fs_data.log \
      /data/adb/ksu/log/susfs_post_mount.log \
      /data/adb/ksu/log/susfs_service.log \
      /data/adb/ksu/log/susfs_boot_completed.log \
      /data/adb/ksu/log/mount.log 2>/dev/null

rm -f /data/adb/ksu/susfs_config \
      /data/adb/ksu/log/susfs_post_fs_data.log \
      /data/adb/ksu/log/susfs_post_mount.log \
      /data/adb/ksu/log/susfs_service.log \
      /data/adb/ksu/log/susfs_boot_completed.log \
      /data/adb/ksu/log/mount.log

## 3. 可顺便清理旧的轮转日志（当前启动的日志仍在使用，按需清理）
ls -l /data/adb/ksu/log
```

- FinaSU 自己使用 `/data/adb/ksu/finasu-susfs/` 保存 SUSFS 配置，不要删除它。
- `/data/adb/ksu/log` 下当前启动的 `dmesg.log`、`logcat.log`、`sulog-YYYY-MM-DD.log` 是 FinaSU 运行日志，会持续写入；不想留 root 操作记录时在功能页关闭 **SU 日志**，并用 LogBox 或手动清理日志。
- `/sdcard/Download` 里的旧安装包/内核 zip（如旧的 `hummer-sukisu-*.zip`、`SukiSU_Nova_*.apk`、`lsp.zip`、`FinaSU-manager.apk`）任何有存储权限的 App 都能看到，介意的话直接删除。

---

### NoMount 与旧元模块

- 本仓库内核内建 NoMount 内核支持（`CONFIG_NOMOUNT=y`，上游 `maxsteeel/nomount` v2.3.1 @ `dcd77d03…`）；FinaSU 管理器自带 NoMount 用户态后端（规则生成、例外 UID、热注入/撤回等），**不需要安装旧的 `nomount` 元模块**。
- FinaSU 检测到 `/data/adb/modules/nomount` 这类上游元模块（id 为 `nomount`、带 `bin/nm` 或 `lkm/nomount.ko`）时，会把注入权让给它，主页"模块挂载"显示 `Metamodule · NoMount · v2.3.1`，FinaSU 内置 NoMount 后端会 stand down（不再自己写规则）。
- 因此：
  - **想用 FinaSU 内置 NoMount（推荐）**：卸载/停用旧的 `nomount` 元模块 → 在 FinaSU **设置 → 功能 → Folk Mount** 配置好后选择内置 (VFS)/NoMount → 重启 → 主页确认"模块挂载"不再是 Metamodule，NoMount 驱动 Ready 且规则数正常。
  - **保留旧元模块**：FinaSU 也能兼容共存，但 NoMount 规则由旧元模块的 `nm` 写入，FinaSU 的 NoMount 例外 UID / 热操作不会接管。
- 从 Magic Mount 切换到 NoMount 前注意默认可见性相反：NoMount 默认**所有 App 都能看到**注入的文件，只有"例外 UID"里的 App 看到原生视图；先配置好例外 App 再切换。
- 如果卸载元模块后不切换模式，FinaSU 的自动模式会回落到内置 Magic Mount，模块照常生效，不会丢 root。
- 页面显示"NoMount 已生成 0 / 0 条规则"不一定是故障：当前若没有模块提供可注入的 `system/` 文件，或在用 Magic Mount，规则数就是 0。NoMount 的完整内核实现和通用说明见 [NoMount 内建详解](docs/nomount.md)。

---

### 模块与日志清理建议

- 正常模块列表应只显示你需要的模块；本项目实测环境只保留 `zygisk_lsposed`、`droidspaces`。
- `susfs_manager` 不是 FinaSU 或本仓库自带的模块；它是第三方 **SuSFS Manager Auto Configuration Module**（ShirkNeko）的自动配置模块，只会在模块列表里出现，SUSFS 本体已编进内核。如果不用 SUSFS Manager 应用，建议停用/卸载该模块，SUSFS 规则统一在 FinaSU 管理。
- 检查挂载状态：主页"模块挂载"显示 `Built-in (Magic Mount)` 或你选择的 NoMount VFS；`/data/adb/metamodule` 在卸载旧元模块后应不存在。
- 每次切换内核/刷机后，FinaSU 的 SUSFS 配置保存在 `/data/adb/ksu/finasu-susfs/`，可跨刷内核保留（但换管理器/清 `/data/adb` 前先导出 JSON）。

---

### 常见问题

**Q：FinaSU 和 SukiSU 管理器能混用吗？**
A：不能。FinaSU 内核按官方 FinaSU 管理器签名（`0x2cc / 2d89b50a…`）校验，必须使用同一 Release 的 `FinaSU-manager.apk`（`me.yuki.fina`）；SukiSU 内核用 SukiSU 管理器。管理器不要单独升级，等下一次内核构建一起更新。

**Q：旧的 NoMount 元模块要卸载吗？**
A：不是强制，但要用 FinaSU 内置 NoMount 就卸载/停用；保留的话 FinaSU 会让旧模块接管注入，内置 NoMount 后端不工作。详见 [NoMount 与旧元模块](#nomount-与旧元模块)。

**Q：模块列表里怎么多了 `susfs_manager`？**
A：那是第三方 SUSFS Manager 的自动配置模块残留（或你手动装的），不是 FinaSU 带来的；不用 SUSFS Manager 的话停用/卸载，规则改用 FinaSU 的 SUSFS 页面配置。

**Q：为什么 `adb shell su` 报错 `inaccessible or not found`？**
A：FinaSU 默认没有给 `Shell`（UID 2000）ROOT 权限，超级用户页显示 `UMOUNT`。需要时在 FinaSU **超级用户 → Shell → 超级用户** 临时打开（用完建议关掉）；这不是 root 丢失。

**Q：怎么确认 FTDI / NoMount / SUSFS 真的编进内核了？**
A：

```bash
adb shell "zcat /proc/config.gz | grep -E '^CONFIG_KSU_HOOK_SUSFS_INLINE=|^CONFIG_NOMOUNT=|^CONFIG_USB_SERIAL=|^CONFIG_USB_SERIAL_FTDI_SIO='"
adb shell "ls -d /sys/module/ftdi_sio /sys/module/usbserial /sys/module/nomount"
```

**Q：FinaSU Hide 开了，为什么 `/proc/bootconfig` 还能看到解锁状态？**
A：FinaSU Hide 只处理部分系统属性（bootloader 解锁相关属性等），不改 `/proc/bootconfig` / `/proc/cmdline`；这部分要在 SUSFS → 基础设置里配置"伪装 cmdline / bootconfig"。

**Q：改了 SUSFS 规则没生效？**
A：确认概览里已点 **保存 → 立即应用**，且需要重启的项已重启；再看"上次应用回执"是否有失败/跳过项。若从其他管理器切过来，不要保留两个写入方。

**Q：怎么备份/恢复 SUSFS 配置？**
A：SUSFS 页面 → **导出 JSON** 保存；恢复时用 **导入 JSON**，导入后保存并按提示立即应用或重启。旧 SUSFS Manager 的规则不会自动迁移。

**Q：怎么开启 FolkZygisk / Sui / UTS View / 网络隔离？**
A：都在 FinaSU **设置 → 功能** 里：FolkZygisk 开启后重启；Sui 依赖已注入的 FolkZygisk；UTS View 按应用或全局配置内核字段并保持自洽；网络隔离选择模式和目标应用后立即写内核规则。详见 [各内置能力的开启方式与注意事项](#各内置能力的开启方式与注意事项)。

**Q：为什么 FinaSU 全开版比默认版多了什么？**
A：全开版把 workflow 所有 `enable_*` 打开（Droidspaces、cgroup 限制、NTsync、extras、USB 串口/FTDI、BBR 默认、nftables、NoMount），其中 cgroup 限制是实验项；默认版更保守。两者 FinaSU 内核能力和 SUSFS 子项相同。

**Q：FinaSU 全开版已经验证过什么？**
A：见 [已验证记录](#已验证记录2026-12-17-真机)。

---

### 已验证记录（2026-12-17 真机）

构建与真机检查结果（FinaSU 全开版 `lineage-24.0-20261211-hummer-finasu-susfs-full`）：

- **构建**：`manager=fina` + 全部 `enable_*`，成功编译并发布正式 Release；内核 `6.6.144-4k-g01ee97578159`（`v2.0.6-2021267c@HEAD`）。
- **上游版本**：FinaSU `v2.0.6` @ `2021267c6a532ebe46354cfeb6211baf15919d13`；管理器 APK `FinaSU_v2.0.6_33434-release.apk`（`FinaSU-manager.apk`），v2 签名证书 `0x2cc / 2d89b50aaf1db013c2b6738f973f48b62ea21a3a8d7216bfec3521065d448458` 与内核校验值一致。
- **内核配置守卫**：官方 `boot.img` 配置逐项比对通过；FinaSU 全能力自动发现并校验通过（14 项启用 / 5 项有意关闭）；SUSFS 10 子项、`CONFIG_NOMOUNT=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y` 等全部生效。
- **FinaSU Inline 检查**：上游 `kernel/tools/check_susfs_inline.sh` 通过，所有 `ksu_handle_*` 直调点存在。
- **真机状态**：FinaSU 管理器识别为受信官方管理器（`me.yuki.fina` v2.0.6 / 33434-7）；主页显示 `SUSFS Inline Syscall Redirect`、`SUSFS v2.4.0 · Built-In`、SELinux 强制执行、Seccomp 过滤；FolkZygisk 已注入；模块挂载 `Built-in (Magic Mount)`。
- **功能配置**：`/proc/config.gz` 确认 `CONFIG_USB_SERIAL=y`、`CONFIG_USB_SERIAL_FTDI_SIO=y`、`CONFIG_USB_SERIAL_CH341=y`、`CONFIG_USB_SERIAL_CP210X=y`、`CONFIG_USB_SERIAL_PL2303=y`、`CONFIG_NOMOUNT=y`、`CONFIG_KSU_SUSFS=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y`；`/sys/module/ftdi_sio`、`/sys/module/usbserial`、`/sys/module/nomount` 已注册。
- **SUSFS 与旧模块清理**：确认卸载 `susfs_manager` / `nomount` 后 `/data/adb/modules` 只剩正常模块、`/data/adb/modules_update` 为空；清理了旧 `susfs_config` 与旧模块日志；同步了功能页 `AVC 日志伪装` 运行值与 FinaSU 配置基线。

---

### 参考

- 上游仓库：[LyraVoid/FinaSU](https://github.com/LyraVoid/FinaSU)（当前跟踪最新正式 release，当前 `v2.0.6`）
- 上游内置能力文档：`https://github.com/LyraVoid/FinaSU/tree/main/website/docs/en/builtin`
- 本仓库工作流与更新策略：[工作流使用指南](docs/workflow.md)
- 通用 SUSFS 命令行/验证：[SUSFS 使用指南](docs/susfs.md)
- 刷入与回滚：[刷入指南与基带分区备份恢复](docs/flash-and-recovery.md)
- 排查记录：[疑难排查记录](docs/troubleshooting.md)

---

## 🛡️ SUSFS 使用指南

### 开 / 关 SUSFS

- **构建时**：`enable_susfs=true` → 官方 `builtin-new` 驱动 + SUSFS v2.4.0 全子项；`false` → 官方 release 驱动，无 SUSFS。
- **运行时**：SUSFS 功能已经编进内核，管理器里只是开关和规则。用 `ksud susfs status` 看总开关，`ksud susfs features` 看编进去的子功能。
- **全量 UID 校验**：SUSFS 变体默认开启 `CONFIG_KSU_ENABLE_FULL_UID_CHECKS=y`，sucompat 对每个非 root uid 都显式查 allowlist，不再依赖“seccomp 已关”的隐含前提；无 SUSFS 变体的驱动没有这个选项。

### 管理器里能做什么

SukiSU 管理器的 SUSFS 页面（设置 → **拓展功能**，不同版本位置可能略有差异）提供可视化开关和规则管理：SUS_PATH、SUS_MOUNT、SUS_KSTAT、SPOOF_UNAME、SUS_MAP、OPEN_REDIRECT、SPOOF_CMDLINE 等。管理器的配置会持久化，重启后保留。

如果找不到页面，先用命令行确认内核侧：

```bash
adb root
adb shell /data/adb/ksu/bin/ksud susfs status       # true
adb shell /data/adb/ksu/bin/ksud susfs version      # v2.4.0
adb shell /data/adb/ksu/bin/ksud susfs implementation  # builtin
```

### 命令行速查

```bash
K=/data/adb/ksu/bin/ksud

$K susfs status                     # 总开关
$K susfs version                    # v2.4.0
$K susfs variant                    # GKI
$K susfs features                   # 列出编译进内核的子功能

$K susfs add-sus-path /path         # 隐藏路径（对 uid >= 10000 的进程）
$K susfs set-sus-path-uid-filter "com.a,com.b"   # 只对这些包生效
$K susfs add-sus-map <...>          # 隐藏内存映射
$K susfs add-sus-kstat <...>        # 伪造文件 stat
$K susfs add-open-redirect <...>    # open 重定向
$K susfs set-uname <release> <version>           # 伪造 uname
$K susfs set-cmdline-or-bootconfig <file>        # 伪造 /proc/bootconfig
$K susfs hide-sus-mnts-for-non-su-procs 1        # 对非 su 进程隐藏挂载
$K susfs enable-log 0|1                          # SUSFS 内核日志
$K susfs config list | set | remove | clear | reset   # 持久化配置
$K susfs module install|remove|status            # 开机自动应用的模块
```

> `add-*` / `set-uname` 这类是**运行时规则**，重启后清空；需要开机自动生效时用 `config set` + `module install`，或在管理器里配置。

### 验证 SUSFS 真的在工作

**1. 版本与功能**

```bash
adb shell /data/adb/ksu/bin/ksud susfs version        # v2.4.0
adb shell /data/adb/ksu/bin/ksud susfs features       # 10 项
```

**2. SUS_PATH 隐藏（本次实测方法）**

```bash
adb root
adb shell "echo secret > /data/user/0/com.sukisu.nova/probe.txt"
adb shell "chown 10215:10215 /data/user/0/com.sukisu.nova/probe.txt"
adb shell "/data/adb/ksu/bin/ksud susfs add-sus-path /data/user/0/com.sukisu.nova/probe.txt"

# root 能看
adb shell cat /data/user/0/com.sukisu.nova/probe.txt

# app uid 看不到（No such file or directory）
adb shell "/data/adb/ksu/bin/busybox setuidgid 10215 cat /data/user/0/com.sukisu.nova/probe.txt"

adb shell "rm -f /data/user/0/com.sukisu.nova/probe.txt"
```

**3. uname 伪装**

```bash
adb shell "/data/adb/ksu/bin/ksud susfs set-uname '6.6.144-test' '#1 SMP test'"
adb shell uname -r        # 6.6.144-test
# 恢复
adb shell "/data/adb/ksu/bin/ksud susfs set-uname '6.6.144-4k-g01ee97578159' '#1 SMP PREEMPT Sun Nov 29 05:36:01 UTC 2026'"
```

**4. 内核日志**

```bash
adb logcat -b kernel -d | grep -i susfs
# 能看到 susfs_show_version / CMD_SUSFS_ADD_SUS_PATH -> ret: 0 等
```

### 注意事项

- `set-uname` 会**影响所有进程**（包括 root shell），验证完记得恢复，否则版本串会一直不对。
- `SUS_PATH` 只对 `uid >= 10000` 的进程隐藏；`shell`（2000）和 root 仍然可见，这是设计行为，便于排查。
- 过度隐藏（例如把 `/data/adb`、管理器自身路径加进 SUS_PATH）可能导致模块 WebUI、管理器功能异常，规则从最小开始加。
- SUSFS 的 50 补丁会替换 SELinux 的 `setprocattr`，和 WebView 有已知冲突，本仓库已在构建时打好修复（见下一节）。

---

## 🧩 容器支持（Droidspaces，可选）

默认开启（`enable_droidspaces=true`）。开启时，构建会：

- 应用官方 Droidspaces 仓库的 **SYSVIPC kABI 补丁**
  （`001.GKI-below-6.12-fix_sysvipc_kabi_6_7_8.patch`，pin 到 `77e63323...`）。
  没有这个补丁，开启 `CONFIG_SYSVIPC` 会改变 `task_struct` 布局，vendor 模块 CRC 失配，开机会 bootloop。
- 合并 `config/hummer_droidspaces.config`：
  - **必开**：`SYSVIPC`、`POSIX_MQUEUE`、`IPC_NS`、`PID_NS`、`DEVTMPFS`、`NETFILTER_XT_MATCH_ADDRTYPE`
  - **推荐**：`USER_NS`、`IP6_NF_NAT` / `IP6_NF_TARGET_MASQUERADE`、`MACVLAN`、`NETFILTER_XT_TARGET_LOG`、`NETFILTER_XT_MATCH_RECENT`、`IP_SET` 系列、`TMPFS_POSIX_ACL`
- 构建时会校验这些选项、kABI 补丁是否生效；未开启 `enable_cgroup_limits` 时强制 `CONFIG_CFS_BANDWIDTH` / `CONFIG_CGROUP_PIDS` 保持关闭。

关于限制（官方 GKI 路线的取舍）：

- `--cpus`（CFS_BANDWIDTH）和 `--pids-limit`（CGROUP_PIDS）默认**不可用**，在 App 里会置灰；
- 需要时用 `enable_cgroup_limits=true` 构建：会自动应用 cgroup-limits kABI 补丁，593 个原厂模块 0 失配，真机已验证两项限制生效（详见「kABI / 模块 CRC 验证」）；
- 内存限制可用（`CONFIG_MEMCG` 本来就开着）；
- 其余 namespace、NAT、macvlan、overlay、FUSE/TUN、UFW/Fail2ban 都支持。

### cgroup 是什么

**cgroup（control group）** 是 Linux 内核的资源配额机制：把一组进程放进同一个组，然后限制、统计、隔离它们能用的资源。

| 控制器 | 管什么 | Android 上的路径 |
|---|---|---|
| `cpu` | CPU 时间配额（CFS 带宽） | `/dev/cpuctl`（cgroup v1） |
| `cpuset` | 允许使用哪些 CPU 核 | `/dev/cpuset`（v1） |
| `memory` | 内存 / swap 上限 | `/sys/fs/cgroup`（v2） |
| `pids` | 最大进程/线程数 | `/sys/fs/cgroup`（v2） |
| `blkio` | 磁盘 I/O 权重 | `/dev/blkio`（v1） |

Android 自己就是 cgroup 重度用户：`top-app` / `foreground` / `background` / `system-background` 都是 cgroup，系统靠它保证前台优先、后台被压。

Droidspaces 的两个参数对应的就是：

| 参数 | 内核配置 | 实际文件 |
|---|---|---|
| `--cpus=0.25` | `CONFIG_CFS_BANDWIDTH` | `/dev/cpuctl/.../cpu.cfs_quota_us` |
| `--pids-limit=32` | `CONFIG_CGROUP_PIDS` | `/sys/fs/cgroup/.../pids.max` |

CPU 配额读法：

```
cpu.cfs_quota_us  = 25000
cpu.cfs_period_us = 100000
```

每个 100ms 周期最多用 25ms CPU，即 **0.25 个核**；容器里 `nproc` 会显示 1，压测时被内核节流。

Android 是 **v1 + v2 混合**：CPU / CPUSET / BLKIO 还在 v1，memory / pids 在 v2，所以容器限制要同时写到两套层级。

为什么要 kABI 补丁：开 `CFS_BANDWIDTH` 会往 `cfs_rq` / `task_group` 加字段，开 `CGROUP_PIDS` 会往 `cgroup_subsys_id` 插一项，都会改变 genksyms 的类型哈希，导致原厂模块 CRC 失配。补丁的做法是**功能照开，但结构体布局和枚举值保持和关闭时一致**（详见「kABI / 模块 CRC 验证」）。

刷入后验证：

- Droidspaces → **Settings → Requirements → Check**，或运行 `droidspaces check`；
- 建议先移除 `droidspaces_lkm` 模块（它是 LKM 模拟方案，与原生 namespace 支持重复）；
- 验证构建可以用 `tag_suffix`（例如 `-droidspaces-test`）发成 prerelease，不影响稳定版。

### 容器内 GPU 加速（Mesa 27 / kgsl）

Droidspaces 容器可以直通 Adreno GPU。内核侧不需要改动（`msm_kgsl` / `msm_drm` 来自官方 `vendor_dlkm`），但容器用户态需要一套 Mesa 27 + LLVM 19.1 兼容层，发行版仓库自带的 Mesa 通常无法初始化 EGL。

- 容器配置：`enable_gpu_mode=1`、`env_file=.../.env`
- 环境变量：`MESA_LOADER_DRIVER_OVERRIDE=kgsl`、`TU_DEBUG=noconform`
- 组件：`lfdevs/mesa-for-android-container` 的 Mesa 27、`/opt/mesa27-compat`（LLVM 19.1 + 旧 libxml2）、`ld.so.conf.d` 注入
- 实测（Kali / DryKali，Adreno 830）：OpenGL 4.6、GLES 3.2、Vulkan Turnip 1.4.368，EGL 走 GBM / surfaceless
- `Enforcing` 下正常，不需要把 SELinux 改成 permissive

完整部署、验证、已知提示与回滚步骤见 [`docs/droidspaces-gpu.md`](docs/droidspaces-gpu.md)。

---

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

完整的补丁原理、CRC 对比、构建开关和真机测试记录见 [`docs/nftables.md`](docs/nftables.md)。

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

详细说明见 [`docs/nomount.md`](docs/nomount.md)。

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

---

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

更细的日志判定见 [`docs/known-logs.md`](docs/known-logs.md)。

---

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

详细的补丁原理、CRC 数据和测试步骤见 [`docs/nftables.md`](docs/nftables.md)。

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

完整实现过程、使用教程和注意事项见 [`docs/nomount.md`](docs/nomount.md)。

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

> FinaSU 的 SUSFS 隐藏规则、管理器设置、NoMount 元模块处理和更多排错见 [FinaSU 使用指南](#finasu-使用指南)。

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

---

## 🧪 疑难排查记录

> FinaSU 专属问题（管理器配对、NoMount 元模块、SUSFS 隐藏规则、共享设置被外部修改、`adb shell su` 不可用等）见上文 [FinaSU 使用指南](#finasu-使用指南)。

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

真机日志里最常见的三条都不是故障，完整判定见 [`docs/known-logs.md`](docs/known-logs.md)。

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

---

## 📦 刷入指南

> [!WARNING]
> 刷入第三方内核有风险。刷前务必备份当前 `boot` 分区；确认手机已 OTA 到与 Release 对应的 nightly。

### 方式一：Kernel Flasher / ReKernelFlasher（推荐）

1. 在 [Releases](../../releases) 下载 `AK3-*.zip`。
2. 用具备 Root 权限的内核刷写工具选择该 zip，刷入后重启。

### 方式二：Recovery

1. 重启到支持的三方 Recovery。
2. 刷入 `AK3-*.zip` 并重启。

### 方式三：fastboot

```bash
adb reboot bootloader
# SukiSU 版：
fastboot flash boot boot-<日期>-sukisu-susfs.img
# FinaSU 版：
# fastboot flash boot boot-<日期>-finasu-susfs.img
fastboot reboot
```

> FinaSU 内核请按对应 Release 的 `BUILD_DATE` / 内核版本串选择，刷完安装同 Release 的 `FinaSU-manager.apk`；首次切换建议先备份当前 boot 与 SUSFS 配置。

首次刷入如果 AVB 报错，补一次：

```bash
fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img
```

### 管理器（必读）

管理器必须与内核配套，不能混用：

- **SukiSU Nova 内核**：按官方 SukiSU Nova 管理器 APK 签名校验（`0x35c / 947ae944...`）。从对应 Release 下载 `SukiSU-Nova-manager.apk` 安装，不要单独升级管理器；等下一次内核构建一起更新。
- **FinaSU 内核（`finasu-susfs` / `finasu-susfs-full`）**：按官方 FinaSU 管理器 APK 签名校验（`0x2cc / 2d89b50a...`）。从同一 Release 下载 `FinaSU-manager.apk` 安装（包名 `me.yuki.fina`，当前显示 `v2.0.6 (33434-x)`）；不要使用 SukiSU 或 KernelSU 管理器，也不要单独升级 APK。若之前装过 SukiSU 管理器，可卸载以免混淆。
- 首次刷入 FinaSU 前建议卸掉旧 `nomount` 元模块和 `susfs_manager` 模块；完整配置步骤、隐藏规则和常见问题见 [FinaSU 使用指南](#finasu-使用指南)。
- SUSFS 的 FinaSU 配置保存在 `/data/adb/ksu/finasu-susfs/`，刷入新内核后仍保留；换机/清 `/data/adb` 前可在 SUSFS 页面导出 JSON 备份。旧 SUSFS Manager 的规则不会自动迁移。

### 回滚

```bash
adb reboot bootloader
fastboot flash boot <官方同版本 boot.img>
fastboot reboot
```

---

## 🛟 基带分区备份与应急恢复

> 这是「不引入 Baseband-guard 之类写保护 LSM」的替代方案：**备份随时可做，写入永远手动确认**。

### 为什么要单独备份

`boot` 有官方镜像和本仓库 Release，随时能刷回；但下面这些分区**每台机器唯一**，写坏后没有通用镜像可救：

| 分区 | 内容 | 说明 |
|---|---|---|
| `persist` | 传感器校准、指纹、部分射频参数 | 丢失可能导致传感器/指纹异常 |
| `modem` | 基带固件 | 写坏通常表现为无信号/不开机 |
| `modemst1` / `modemst2` | 基带持久化数据 | 部分机型只有其中一个 |
| `fsg` / `fsc` | 基带文件系统参数 | 同上 |
| `bluetooth` | 蓝牙固件/地址 | 可选 |
| `devinfo` | 解锁状态等 | 可选，误写可能影响解锁/保修状态 |

不同机型分区名略有差异，以 `ls /dev/block/by-name/` 为准。

### 备份（在能正常开机的系统里做）

```bash
adb root
adb shell 'ls -l /dev/block/by-name/ | grep -E "persist|modem|fsg|fsc|bluetooth|devinfo"'
```

逐个小分区备份（`bs=1M`，toybox 的 `dd` 支持）：

```bash
for p in persist modem modemst1 modemst2 fsg fsc bluetooth devinfo; do
  adb shell "su -c 'test -e /dev/block/by-name/$p && dd if=/dev/block/by-name/$p of=/sdcard/$p.img bs=1M'"
done
adb shell 'ls -l /sdcard/*.img'
```

拉回电脑并校验：

```bash
mkdir -p ~/hummer-backup && cd ~/hummer-backup
for p in persist modem modemst1 modemst2 fsg fsc bluetooth devinfo; do
  adb pull /sdcard/$p.img . 2>/dev/null
done
sha256sum *.img > SHA256SUMS
adb shell getprop ro.build.display.id   # 记下当前 ROM 版本
```

备份目录至少存两份（本地 + 网盘/另一台机器）。`SHA256SUMS` 是用来确认恢复时文件没损坏的。

### 恢复

**情况 A：系统还能开机**

```bash
adb root
adb push persist.img /sdcard/
adb shell "su -c 'dd if=/sdcard/persist.img of=/dev/block/by-name/persist bs=1M'"
adb reboot
```

**情况 B：开不了机，但能进 fastboot**

先刷回官方 `boot`（或本仓库对应日期的 `boot.img`），确认能进系统后再恢复基带分区：

```bash
fastboot flash modem modem.img
fastboot flash persist persist.img
fastboot flash modemst1 modemst1.img    # 分区不存在会报错，跳过即可
fastboot flash modemst2 modemst2.img
fastboot flash fsg fsg.img
fastboot flash fsc fsc.img
fastboot reboot
```

有的机型普通 fastboot 不暴露 `persist` / `modemst*`，改用 fastbootd：

```bash
fastboot reboot fastboot
fastboot flash persist persist.img
```

**情况 C：fastboot 也进不去** → EDL / QFIL 线刷，需要对应机型的 firehose 包，属于最后手段。

### 注意事项

- **只恢复同一台机器、同一 ROM 时期的备份**。`persist` 里是校准数据，跨机/跨版本恢复可能让传感器、指纹更不正常。
- 备份只读，不影响系统；但不要在恢复过程中断电。
- `modemst1` / `modemst2` / `fsg` / `fsc` 不是所有机型都有，报 `No such file` 属正常。
- A/B 机型的分区名可能带 `_a` / `_b`（如 `boot_a`）；`persist` / `modem` 一般不分槽。
- 恢复前先确认 `boot` 是能开机的版本，否则修好基带也进不了系统，容易误判。
- 本文只做备份/恢复，不涉及“解锁基带”“改 IMEI”等操作。

---

## 🙏 致谢与第三方组件

本项目的构建脚本、配置、模块和文档由 Dry-Earth 编写，以 **GPL-2.0** 发布（见 [`LICENSE`](LICENSE)）。

发布的 `boot.img` / AnyKernel3 包含以下开源组件，它们仍归各自作者所有：

- LineageOS 内核（GPL-2.0）
- SukiSU Nova（GPL-3.0）
- SUSFS（GPL-2.0）
- Droidspaces 补丁（GPL-3.0）
- NTsync / cgroup limits 补丁（MIT）
- AnyKernel3（见 `LICENSES/AnyKernel3.txt`）

完整的组件清单、钉定 commit、许可证文本和对应源码获取方式见
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)。

---

## ❓ 常见问题（FAQ）

**Q：为什么定时任务没有发新 Release？**
A：两种情况：1）LineageOS 当天没出新 nightly；2）该日期 + 变体的 Release 已存在（自动跳过）。想强制重编，手动跑并勾 `force`。

**Q：只想更新 SUSFS / 管理器，不想等新 nightly？**
A：手动 Run，`build_date` 填当前日期，勾 `force=true`，会重编并覆盖同 tag 的资产。

**Q：能同时编 SUSFS 和无 SUSFS 两版吗？**
A：定时任务只编 SUSFS 版。需要无 SUSFS 版时手动跑一次，把 `enable_susfs` 关掉即可（tag 是 `-sukisu`）。

**Q：`adb root` 提示 ADB Root 被系统设置禁用？**
A：开发者选项里打开 “Rooted debugging / ADB Root”，之后 `adb root` 即可。

**Q：SUSFS 页面找不到？**
A：SukiSU 管理器看“拓展功能 / SUSFS”，可用 `ksud susfs status` 确认内核侧已启用（`true`）；FinaSU 管理器看 **设置 → 功能 → SUSFS**（主页应显示 `SUSFS v2.4.0 · Built-In`）。

**Q：FinaSU 内核该装哪个管理器？**
A：同 Release 的 `FinaSU-manager.apk`（`me.yuki.fina`，签名 `0x2cc / 2d89b50a...`）；不要用 SukiSU 管理器，也不要单独升级 APK。

**Q：之前装过 NoMount 元模块 / SUSFS Manager，刷 FinaSU 后要卸载吗？**
A：建议卸载。旧 `nomount` 元模块会让 FinaSU 把 NoMount 注入权让给它，想用 FinaSU 内置 NoMount（内核内建 `CONFIG_NOMOUNT=y` + 管理器内置后端）就卸载它并切到 Folk Mount 内置 (VFS)/NoMount；`susfs_manager` 是第三方自动配置模块残留，不用 SUSFS Manager 就卸载，规则统一在 FinaSU 的 SUSFS 页面配置。详见 [FinaSU 使用指南](#finasu-使用指南)。

**Q：FinaSU 的 SUSFS 隐藏规则怎么填？**
A：在 **设置 → 功能 → SUSFS** 里：启用隐藏 SUSFS 挂载、关闭 SUSFS 日志、启用 AVC 伪装、打开开机自动应用；路径隐藏批量添加 `/data/adb/ksu`、`/data/adb/ksud`、`/data/adb/lspd`、`/data/adb/modules` 及子目录等规则，保存 → 立即应用 → 重启。完整清单与 `cmdline/bootconfig` 伪装见 [FinaSU 使用指南 · SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则)。

**Q：刷完 WebUI 白屏？**
A：先确认刷的是带修复的版本（boot.img 里能搜到 `setprocattr EINVAL fallback`），再抓 `logcat` 看 `selinux_android_setcontext`。如果还有问题，参考上面的排查记录。

**Q：dmesg 里有 `sched_walt` WARNING，或者 load average 一直 11，要紧吗？**
A：见「疑难排查记录 → 5. 真机长期运行健康检查」。`sched_walt` 那条是高通 WALT 撞上上游调试断言，只 taint `W`；loadavg 11 是厂商 D 状态线程造成的假负载，CPU 实际接近全闲。

**Q：定时 workflow 会自己停吗？**
A：公开仓库连续 60 天无活动时 GitHub 可能暂停 schedule，手动 Run 一次即可恢复。

---

## 📝 版本历史

- **2026-12-17（FinaSU 自动全开版 / 自动跟随最新版）**：新增每天北京时间 21:00（`0 13 * * *`）的 FinaSU 全开版定时任务（`manager=fina` + `full_profile.py` 全部 `enable_*`，tag `lineage-24.0-<日期>-hummer-finasu-susfs-full`，不占 Latest）；`resolve` 改为自动解析 FinaSU 官方最新稳定 release 的 tag / commit / APK / SHA-256 digest（当前 `v2.0.6`），不再硬编码版本；新增 `scripts/finasu_capabilities.py` 自动发现并开启 `FinaSU/kernel/Kconfig` 的全部 `KSU*` 能力开关，新增 `scripts/verify_apk_signer.py` 在发布前校验下载 APK 的 v2 签名证书（`0x2cc / 2d89b50a…`）。同日 FinaSU 正式 Release `lineage-24.0-20261211-hummer-finasu-susfs` 首次发布。
- **2026-12-17（FinaSU 选项）**：新增 workflow input `manager`（`sukisu` 默认 / `fina`），支持 FinaSU `v2.0.6` 内置驱动（SUSFS Inline + 全部内置能力 + 全 SUSFS 子项 + NoMount），新增 `config/hummer_finasu.config`；`fina` 构建会校验管理器签名（`0x2cc / 2d89b50a…`）、preinit UAPI 头、`check_susfs_inline.sh` 直调点，并产出 `finasu-susfs` 变体（不占 Latest）。
- **2026-12-16（USB 串口内建 FTDI）**：`enable_usb_serial` 现在除 CH341 / CP210x / PL2303 外还内建 `CONFIG_USB_SERIAL_FTDI_SIO=y`。原因是开启开关后 `USB_SERIAL` 从官方的 `=m` 变成 `=y`，厂商 `ftdi_sio.ko` 自动加载时会先 `modprobe usbserial`，而 `usbserial` 已内建、加载报 `File exists` 而中止，FTDI 因此不可用；一并内建后不依赖 `vendor_dlkm`。关闭开关时仍保持官方 `USB_SERIAL=m` + `FTDI_SIO=m`。
- **2026-12-12（Release 正文自带 SHA-256）**：发布步骤现在会在打包完成后计算 `AK3-*.zip`、`modules-zip/*.zip`（LogBox / NTsync-perm / BBR-enable）和 `boot-*.img` 的 SHA-256，写进 Release 正文的 `### SHA-256` 小节（管理器 APK 的校验值原本就有）。刷之前不用再下载文件自己算，直接对着 Release 页面核对即可。
- **2026-12-12（eBPF 加固开关：实测无效后移除）**：曾新增 `enable_bpf_hardening`（`CONFIG_BPF_UNPRIV_DEFAULT_OFF=y`）并跑通验证构建（`tag_suffix=-bpf-test`，[run 48934526109](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/actions/runs/48934526109)，13m16s，守卫 `7146 official symbols kept, 56 new symbols added`）。刷入 `-full` 后确认它在 Android 上无效：开机的 `netbpfload`（`NetBpfLoad.cpp`，以 root 运行）会主动把 `unprivileged_bpf_disabled` 写回 0，WARNING 与 `spectre_v2: Vulnerable` 照旧——6.4 之后内核只要有人 write 就打印警告，所以那条 WARNING 与 config 默认值无关。该开关已删除（config fragment、workflow 接线、`resolve_build.py` 输出、`crc-test.yml` 矩阵项），构建恢复为完全跟随官方 config；结论与"运行时写 2"的方法保留在「非特权 eBPF 与 Spectre 警告」和 `docs/known-logs.md`。同时修正 `docs/known-logs.md` 的 taint 说明：`taint=4608` 是 `TAINT_OOT_MODULE`(4096) + `TAINT_WARN`(512)，512 正是 `pmic_arb_wait_for_done` 那条 WARN 置上的（旧文档误记为 staging driver）。
- **2026-12-05（文档：容器 GPU / 良性日志）**：新增 [`docs/droidspaces-gpu.md`](docs/droidspaces-gpu.md)，记录 Droidspaces 容器（Kali / DryKali）的 Mesa 27 + LLVM 19.1 兼容层、kgsl 环境变量、部署/验证/回滚；新增 [`docs/known-logs.md`](docs/known-logs.md)，汇总 `pmic_arb_wait_for_done`、`fsck.f2fs` linker、unprivileged eBPF 三条良性日志的判定与可选加固。
- **2026-12-03（LogBox）**：新增 `LogBox.zip` 辅助模块，提供 WebUI 和 `logctl` CLI，可查看内核/崩溃/ANR/tombstone/dropbox/KSU 日志，支持导出到 `/sdcard/Download/LogBox`，以及先备份再清理；随 Release 打包。
- **2026-12-03（全开自动枚举）**：20:00 定时全开改为 `scripts/full_profile.py` 自动读取 `build.yml` 中所有 `enable_*` 输入并置为 `true`；新增功能只要按 `enable_*` 约定接入，就会自动进入全开版，不再维护单独列表。
- **2026-12-03（NoMount）**：新增 `enable_nomount`（默认开），把 NoMount v2.3.1 `kernel/src` 内建到 `fs/nomount`，使用 `CONFIG_NOMOUNT=y`；元模块仍由用户安装。CRC 实测 **0/593**、已有符号 0 变化、新增导出符号 0。已发布 `-full-nomount-nft` 并真机验证内建生效：`/proc/modules` 无 nomount、`nm rule/uid` 正常、与 SUSFS 共存。完整实现过程、使用教程和注意事项见 [`docs/nomount.md`](docs/nomount.md)。
- **2026-12-02（nftables）**：新增 `enable_nftables` 开关（默认关）和补丁后 CRC 模式；`scripts/apply_nftables_netns_patch.py` 把 `gencursor` 挪进 `nftables_pernet`，保持 `struct net` ABI。CRC 实测 **0/593**、0 个已有符号 CRC 变化、新增 63 个符号。已发布 `-full-nft-test` 并真机验证：nft 规则 / set 可正常下发、CPU/PID cgroup 实测生效、570 个模块 0 CRC 拒绝。刻意关闭 `NFT_SYNPROXY`（`SYN_COOKIES`）和 `NF_FLOW_TABLE`（`netns_ft`）。详细记录见 [`docs/nftables.md`](docs/nftables.md)。
- **2026-12-02（真机体检 / 排错文档）**：README 新增「真机长期运行健康检查」和「DTB flags 说明」两节，记录 `sched_walt` WARN、loadavg 假负载、droidspaces AVC、`pfifo_fast` 覆盖、NTsync 标签等良性日志的判定方法与复现命令。
- **2026-12-02（模块覆盖 CI）**：`crc-test.yml` 增加 `Module coverage` 任务，自动比对设备树 439 个 `modules.load` 与设备快照 593 个；新增 `config/device-modules.txt`、`config/device-tree-modules.txt`、`scripts/check_module_coverage.py`。
- **2026-12-02（相关仓库）**：README 增加 kernel / modules / device tree 四个仓库的说明与参数核对（4K 页、Image 名、boot 布局、模块清单 439 vs 设备 593）。
- **2026-12-02（全开版定时 / 管理器更新触发）**：新增北京时间 20:00 的全开版（`-full`）定时任务；`skip` 逻辑改为比较现有 Release 里的管理器版本，SukiSU Nova 发新 release 时也会重建。
- **2026-12-02（工具链自动跟随）**：clang 版本不再硬编码，改为从官方 manifest 的 `platform/prebuilts/clang/host/linux-x86` commit + 官方 `boot.img` 内核 banner（`based on rXXXXX`）自动解析；镜像/版本变化时无需手动改 pin。
- **2026-12-02（全功能验证 / CI 稳健性）**：README 增加全功能编译路径与真机验证记录；BBR 默认队列改为 `fq`；CI clang 下载增加 `gzip -t` 校验和整体重试。
- **2026-12-02（仓库独立 / 定时调整）**：迁移到 `Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS`，历史重写为纯 Dry-Earth（无上游提交）；定时改为北京时间 18:00 默认版 / 19:00 cgroup 变体，与旧 fork 错开。
- **2026-12-01（辅助模块 / BBR）**：Release 附带 `NTsync-perm.zip`（`/dev/ntsync` relabel + `untrusted_app` sepolicy）和 `BBR-enable.zip`（运行时切 BBR + 调参）；新增 `enable_bbr_default` 构建开关。
- **2026-12-01（扩展功能）**：新增 `enable_extras`（默认开：TTL target / NTFS3）和 `enable_usb_serial`（可选：CH341 / CP210x / PL2303）；USB 版自动使用 `-usb` tag，不占 Latest。nftables 经实测会改 `struct net` 布局、431 个原厂模块 CRC 失配，**不启用**。
- **2026-12-01（双定时任务）**：定时任务改为每天两次（北京时间 12:23 默认版 / 13:23 cgroup 变体），用 `github.event.schedule` 区分；没有新 nightly 时两套都按 tag 跳过。cgroup 变体为正式 Release 但不占 Latest。
- **2026-12-01（文档）**：新增「基带分区备份与应急恢复」指南（`persist` / `modem` / `modemst*` / `fsg` 等），作为引入写保护 LSM 的替代方案；容器章节补充「cgroup 是什么」说明。
- **2026-12-01（容器支持 / kABI 验证）**：主 workflow 增加 `enable_droidspaces`（默认开启），应用 SYSVIPC kABI 补丁 + 容器配置；新增 `crc-test.yml` 做模块 CRC 对照，实测 `CFS_BANDWIDTH` / `CGROUP_PIDS` 会导致 524/593 个原厂模块 CRC 失配，保持关闭。Droidspaces 容器（Kali、NAT、IPv6、macvlan）已真机验证。
- **2026-12-01（NTsync / CVE 校验）**：新增 `enable_ntsync`（默认开），应用 `ntsync_base.patch` + `ntsync_compat_android15-6.6.patch`，`CONFIG_NTSYNC=y`；CRC 验证 0/593 失配且不改动任何已有符号。CVE-2026-43499 经确认为 6.6.144 上游已修复，改为构建期硬校验。
- **2026-12-01（cgroup 限制 kABI 复验）**：增加第 4 个 CRC 模式，验证 `Goldzxcbug/Droidspaces_Kernel_patch` 的 `cgroup_limits` 补丁。结果：加补丁后 593 个原厂模块 **0 失配**，5976 个受影响符号的 CRC 全部还原到 stock 值。真机刷入验证通过：模块全部加载、`droidspaces check` 的 CPU/PID 限制两项转绿、`--cpus=0.5` 实际触发 CFS 限流、`--pids-limit=64` 生效。默认仍不启用。
- **2026-11-29（SukiSU 迁移 / 首个正式 Release）**：主 workflow 从 FinaSU 切换到官方 SukiSU Nova；管理器固定官方 release APK；SUSFS 改为可选开关；支持 `boot_img_url`；修复 SUSFS `setprocattr` 导致 WebView/WebUI 白屏（`isolated_app` 收到 `EINVAL`）。真机验证 root / WebUI / SUSFS / 重启持久性全部通过。
- **2026-11-29**：SUSFS 更新到 `b41077f9`，修复 `sus_path` 对 isolated process 的错误逻辑。
- **2026-11-28**：workflow 改为从官方 `build-manifest.xml` 自动解析 kernel / modules / devicetrees commit，并从官方 `boot.img` 提取配置；支持每日定时构建与自动 Release。
