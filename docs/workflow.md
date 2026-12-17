# 工作流使用指南（构建、发布与更新策略）

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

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

> FinaSU 的详细使用方法（全部内置能力、SUSFS 隐藏规则、NoMount 等）见 [FinaSU 使用指南](finasu.md)。
