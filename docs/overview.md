# 项目概览：项目特性、编译规格与相关仓库

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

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
