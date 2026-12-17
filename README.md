# Hummer Kernel (GKI 6.6)

[![Build Kernel](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/actions/workflows/build.yml/badge.svg)](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/actions)
[![License: GPL-2.0](https://img.shields.io/badge/License-GPL%202.0-blue.svg)](https://opensource.org/licenses/GPL-2.0)
[![Android](https://img.shields.io/badge/Android-17-green.svg)](https://www.android.com/)

面向 OnePlus Ace 5 Pro（hummer / PKR110）的自定义内核，基于 LineageOS 24.0 官方内核树构建，Root 方案为官方 **SukiSU Nova**（默认）或 **FinaSU built-in**（`manager=fina`，每天 21:00 自动全开版），可选叠加 **SUSFS v2.4.0**。详细内容已按分类拆分到 `docs/`，点击下方目录进入对应专题文档即可。

> [!IMPORTANT]
> **本内核仅适用于 LineageOS 24.0（Android 17）。** crDroid、ColorOS 等其他系统请勿刷入——底包与 LineageOS 严格对齐。

**Releases：** [github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/releases](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/releases)

**原 README 完整单页版：** [README-legacy.md](README-legacy.md)（原版全文 + 已同步 FinaSU 使用指南/隐藏规则/设置，适合一次看全部内容）

---

## 📚 文档目录

### 🚀 新手先看

| 文档 | 内容 |
|---|---|
| [刷入指南与基带分区备份恢复](docs/flash-and-recovery.md) | Kernel Flasher / Recovery / fastboot 刷入、管理器配对、回滚、`persist` / `modem` 等基带分区备份与应急恢复 |
| [FinaSU 使用指南](docs/finasu.md) | `manager=fina` 全流程：自动构建与更新、刷入与首次设置、全部内置能力、**SUSFS 隐藏规则与推荐路径**、NoMount / 旧模块清理、常见问题 |
| [常见问题（FAQ）](docs/faq.md) | 定时任务、强制重编、SUSFS 页面、WebUI 白屏、健康检查等常见问题 |

### 🛡️ Root 与隐藏

| 文档 | 内容 |
|---|---|
| [FinaSU 使用指南](docs/finasu.md) | FinaSU built-in + SUSFS Inline：管理器配套、功能页建议开关、SUSFS 基础设置、路径隐藏规则清单、`cmdline/bootconfig` 伪装、NoMount 内置 VFS |
| [SUSFS 使用指南](docs/susfs.md) | 通用 SUSFS 开关、管理器能力、`ksud susfs` 命令行速查、验证 SUSFS 是否真的在工作、注意事项 |

### 🤖 构建与发布

| 文档 | 内容 |
|---|---|
| [项目概览：项目特性、编译规格与相关仓库](docs/overview.md) | 项目特性、编译规格、内核/modules/devicetrees 仓库说明、4K 页与 boot 布局、附加编译 flags |
| [工作流使用指南](docs/workflow.md) | 触发方式、手动输入、构建流程、产物与命名、跳过与发布逻辑、更新策略、人工钉定清单 |
| [全功能构建与真机验证](docs/verification.md) | 全开版编译内容、CRC 结果、真机验证记录、已知细节、CVE-2026-43499 修复校验 |
| [版本历史](docs/changelog.md) | 按日期记录的构建、内核、文档与发布变更 |

### 🧩 功能与模块

| 文档 | 内容 |
|---|---|
| [容器支持：Droidspaces 与 cgroup 限制](docs/containers.md) | Droidspaces SYSVIPC kABI 补丁、cgroup 说明、cgroup/CPU/PID 限制、容器内 GPU 加速入口 |
| [Droidspaces 容器内 GPU 加速（Mesa 27 / kgsl）](docs/droidspaces-gpu.md) | Kali / DryKali 容器 Mesa 27 + LLVM 19.1 兼容层、kgsl 环境变量、部署/验证/回滚 |
| [NTsync 与扩展功能（nftables / NoMount / USB 串口）](docs/extras.md) | NTsync、TTL target / NTFS3、nftables、NoMount 内建、USB 串口（FTDI / CH341 / CP210x / PL2303） |
| [nftables 详解](docs/nftables.md) | nftables 补丁原理、CRC 数据、ABI 保持说明与测试方法 |
| [NoMount 内建详解](docs/nomount.md) | NoMount 内核内建实现、CRC 验证、元模块使用与注意事项 |
| [辅助模块与运行日志说明](docs/modules.md) | `NTsync-perm.zip`、`BBR-enable.zip`、`LogBox.zip`、BBR 默认策略、非特权 eBPF 与 Spectre 警告 |

### 🧪 验证与排查

| 文档 | 内容 |
|---|---|
| [疑难排查记录](docs/troubleshooting.md) | 模块 WebUI 白屏修复、构建期踩坑、启动良性告警、kABI/模块 CRC 验证、真机长期运行健康检查、DTB flags |
| [良性日志判定](docs/known-logs.md) | `pmic_arb_wait_for_done`、`fsck.f2fs` linker、unprivileged eBPF 等良性日志与可选加固 |

### 📝 其他

| 文档 | 内容 |
|---|---|
| [README-legacy.md](README-legacy.md) | **原 README 完整单页版**（原全文未删减，并已同步 FinaSU 使用指南、隐藏规则与设置） |
| [致谢与第三方组件](docs/credits.md) | 构建脚本/配置/文档作者、GPL 许可与第三方组件摘要 |
| [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) | 完整第三方组件清单、钉定 commit、许可证与对应源码获取方式 |

---

## 🔗 相关源码仓库

| 仓库 | 作用 | 本项目如何使用 |
|---|---|---|
| [LineageOS/android_kernel_oneplus_sm8750](https://github.com/LineageOS/android_kernel_oneplus_sm8750) | 内核源码（`lineage-24.0`，6.6.144） | **必需**：CI 从官方 manifest 解析 commit 后检出，应用补丁并编译 `Image` |
| [LineageOS/android_kernel_oneplus_sm8750-modules](https://github.com/LineageOS/android_kernel_oneplus_sm8750-modules) | 厂商外置模块源码（audio / camera / graphics / bt 等） | **不参与构建**（只出 `Image`，模块由官方 ROM 的 `vendor_dlkm` / `system_dlkm` 提供）；用于对照模块清单和 CRC |
| [OnePlusAce5Pro-development/android_device_oneplus_sm8750-common](https://github.com/OnePlusAce5Pro-development/android_device_oneplus_sm8750-common) | sm8750 通用设备树（`seventeen` 分支） | **参考**：页大小、boot 布局、官方内核配置来源、模块 load 列表 |
| [OnePlusAce5Pro-development/android_device_oneplus_hummer](https://github.com/OnePlusAce5Pro-development/android_device_oneplus_hummer) | hummer 机型设备树（`uwu-17.0` 分支） | **参考**：机型编译 flags、super 分区、props、firmware |

> 设备树仓库不参与构建；构建以官方 `build-manifest.xml` + 官方 `boot.img` 为准。仓库参数核对细节与“为什么不直接编译这些仓库”见 [项目概览文档](docs/overview.md)。

---

## 🔎 快速索引

- **我要刷 FinaSU 全开版** → [FinaSU 使用指南](docs/finasu.md) + [刷入指南](docs/flash-and-recovery.md)
- **我要配 SUSFS 隐藏规则** → [FinaSU 使用指南 · SUSFS 使用与隐藏规则](docs/finasu.md#susfs-使用与隐藏规则)
- **我要查工作流/定时任务/手动输入** → [工作流使用指南](docs/workflow.md)
- **我要看某次更新改了什么** → [版本历史](docs/changelog.md)
- **我遇到白屏/告警/CRC 问题** → [疑难排查记录](docs/troubleshooting.md) + [良性日志判定](docs/known-logs.md)

> 说明：原 README 的全部内容已无损迁移到上述专题文档；本页只作为分类目录入口，避免单页过长。
