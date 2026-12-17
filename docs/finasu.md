# FinaSU 使用指南（`manager=fina`）

> 本文档对应本仓库的 FinaSU built-in 内核（当前上游 `v2.0.6`），包含自动构建机制、刷入与首次设置、全部内置能力、SUSFS 隐藏规则、NoMount 注意事项和常见问题。返回总目录：[README](../README.md)

## 目录

- [自动构建与自动更新](#自动构建与自动更新)
- [刷入与首次设置](#刷入与首次设置)
- [全部内置能力](#全部内置能力)
- [SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则)
- [NoMount 与旧元模块](#nomount-与旧元模块)
- [模块与日志清理建议](#模块与日志清理建议)
- [常见问题](#常见问题)
- [已验证记录（2026-12-17 真机）](#已验证记录2026-12-17-真机)

---

## 自动构建与自动更新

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

### 更新时机

- 每天 21:00 的 FinaSU 全开版任务会检查 LineageOS 最新 nightly 和 FinaSU 最新正式 release；**LineageOS 出新 nightly 或 FinaSU 发新 release** 都会触发构建并更新同名 Release。
- FinaSU 只跟最新**正式 release**，不跟 main 分支未发版的 commit，也不跟 prerelease / draft。
- FinaSU 新 release 若新增 `KSU*` 能力开关，会在构建时自动开启；若上游移除 SUSFS Inline 直调点、更换管理器签名证书或引入不兼容的接入契约，构建会 fail-safe 失败，不会发出坏包。
- SUSFS 补丁仍固定为 v2.4.0（`b41077f9…`），不会自动跟随 FinaSU 文档里的 SUSFS pin；若未来 FinaSU 需要更新版 SUSFS，构建检查会失败，需要人工更新 `susfs_commit` 后验证。

### FinaSU 变体与命名

| 版本 | tag | Latest | 说明 |
|---|---|---|---|
| FinaSU 默认版（手动 `manager=fina`） | `lineage-24.0-<日期>-hummer-finasu-susfs` | ❌ | 最新 FinaSU built-in（SUSFS Inline）+ 全部内置能力 + NoMount；不占 Latest |
| FinaSU 全开版（定时 21:00） | `lineage-24.0-<日期>-hummer-finasu-susfs-full` | ❌ | 在默认 FinaSU 基础上自动启用 workflow 所有 `enable_*`（当前含 Droidspaces、cgroup 限制、NTsync、extras、USB 串口、BBR 默认、nftables）；不占 Latest |
| FinaSU 测试版 | 加 `tag_suffix=-fina-test` 等 `*-test` 后缀 | ❌ | prerelease，仅用于验证构建 |

产物：`boot-<日期>-finasu-susfs.img`、`AK3-<内核版本串>-hummer-finasu-susfs-<日期>.zip`、`FinaSU-manager.apk`（原始下载文件是官方 `<app>_v<版本>_<构建号>-release.apk`，仓库 Release 里统一命名为 `FinaSU-manager.apk`）。

> 当前全开版包含 `enable_cgroup_limits=true`（实验性的 `CFS_BANDWIDTH` / `CGROUP_PIDS` cgroup 限制）；如果只求稳定、不需要 `--cpus` / `--pids-limit`，优先用 FinaSU 默认版或手动关闭 `enable_cgroup_limits` 的构建。全开版与默认版使用同一份 FinaSU 管理器/签名校验值。

---

## 刷入与首次设置

### 刷入前确认

1. 手机当前 ROM 必须是 LineageOS 24.0，且与 Release 的 `BUILD_DATE` / 内核版本串对应（例如 `6.6.144-4k-g01ee97578159`）；先 OTA 到同一 nightly 再刷内核。
2. 备份当前 `boot` 分区（Kernel Flasher / Recovery 备份，或保留官方同版本 `boot.img` 以便回滚）。
3. 刷入方式：Kernel Flasher / ReKernelFlasher 刷 `AK3-*.zip`，或 Recovery / fastboot 刷 `boot-<日期>-finasu-susfs.img`；首次刷入如 AVB 报错，按 [刷入指南](flash-and-recovery.md) 补 `fastboot --disable-verity --disable-verification flash vbmeta vbmeta.img`。

### 管理器（必须配套）

- 从**同一个 Release** 下载并安装 `FinaSU-manager.apk`（官方包名 `me.yuki.fina`，当前 `v2.0.6` / versionCode `33434`）。
- 内核按官方 FinaSU 管理器签名证书校验（`0x2cc / 2d89b50a…`），管理器 APK 不要单独升级，也不要混用 SukiSU Nova / KernelSU 管理器；等下一次内核构建一起更新。
- 不需要安装旧 NoMount 元模块或 SUSFS Manager 模块（见下文各节）。

### 首次开机检查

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

### 功能页建议初始状态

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

### 刷入后首次准备清单

1. 安装同 Release 的 `FinaSU-manager.apk`，打开授权 root 给常用 root 应用；不需要 root 的 App 保持默认/UMOUNT。
2. 主页核对：内核版本串、`v2.0.6-<commit>@HEAD`、`SUSFS Inline Syscall Redirect`、`SUSFS v2.4.0 · Built-In`、SELinux/Seccomp 状态。
3. 设置 → 功能：按上表打开 `卸载模块总开关`、`默认卸载模块`、`隐藏挂载记录`、`AVC 日志伪装`；需要 Zygisk 模块（如 LSPosed）就开启 `FolkZygisk` 后重启；需要 Shizuku 后端再开 `Sui`。
4. 卸载旧的 `nomount` 元模块（如果装过）；如果只想用内置 Magic Mount，保持 Folk Mount = 自动即可；要用 NoMount VFS 再按 [NoMount 与旧元模块](#nomount-与旧元模块) 切换。
5. 卸载旧的 `susfs_manager` 模块（如果装过），按 [SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则) 在 FinaSU 中配置隐藏规则，开启 `开机自动应用`，保存 → 立即应用 → 重启。
6. 清理 `/sdcard/Download` 里的旧安装包/内核 zip，按需关闭 `SU 日志` 并清理 `/data/adb/ksu/log` 旧日志。
7. 用 `adb shell` 或 root 终端核对内核配置（见下文命令）。

---

## 全部内置能力

### FinaSU 官方"内置能力"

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

### 编译进内核的全部能力

- **内核特性开关（`policy/feature.c`，全部可用）**：`su_compat`、`kernel_umount`、`sulog`、`adb_root`、`selinux_hide`、`avc_spoof`、`shell_su_adb_only`、`dynamic_manager_grants`、`uts_view`、`mount_view_filter`。
- **Kbuild 无条件编入的对象**：`module_blacklist`、`netisolate`、LSM hook、setuid hook、syscall inline hook、`tp_marker`、`init_module_filter`、supercall / dispatch / perm、allowlist、app profile、feature、uid policy、boot_event、ksud_integration、btf_parser、SELinux inode/rules/sepolicy、sulog event/fd、preinit runner、APK 签名校验 / 包监听 / throne tracker / dynamic manager、SUSFS extension。
- **SUSFS 10 个子项全开**：`SUS_PATH`、`SUS_MOUNT`、`SUS_KSTAT`、`SPOOF_UNAME`、`ENABLE_LOG`、`HIDE_KSU_SUSFS_SYMBOLS`、`SPOOF_CMDLINE_OR_BOOTCONFIG`、`OPEN_REDIRECT`、`SUS_MAP`、`PRIORITY_UID_FILTER`。
- **关键 Kconfig**：`CONFIG_KSU=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y`、`CONFIG_KSU_DYNAMIC_MANAGER=y`、`CONFIG_NOMOUNT=y`；未启用 Tracepoint / `KSU_MANUAL_HOOK`。
- 未添加 `CONFIG_KSU_NOPRINTK`；`force_feature` 不通过 boot cmdline 预设，敏感特性（如 `adb_root`、`shell_su_adb_only`）保持默认关闭，由管理器里手动开关。

> 这些能力是编进内核的**能力**；实际是否生效仍取决于 FinaSU 管理器里的运行时开关、App Profile 和 SUSFS 规则。

### 各内置能力的开启方式与注意事项

- **FolkZygisk**：设置 → 功能 → FolkZygisk 打开 → 重启。主页显示 `内置 FolkZygisk · 已注入` 后，Zygisk 模块（如 LSPosed）才可用；已安装外部 Zygisk 提供者时它可能让位，按页面"运行详情"确认实际 provider。
- **Sui**：先确保 FolkZygisk 已注入，再在功能页开启 Sui → 重启；主页 Sui 显示已启用后，在 Sui 页面给目标应用授权 Shizuku API。Sui 本身不是 Zygisk 提供者。
- **Folk Mount**：设置 → 功能 → Folk Mount，可选 自动 / 内置 (Magic Mount) / 仅 Metamodule / 内置 (VFS)/NoMount / 关闭；修改只对下次启动生效，主页"模块挂载"显示本次实际 provider。日常用自动即可。
- **NoMount**：由 Folk Mount 的 VFS 模式驱动（不是单独开关），详见 [NoMount 与旧元模块](#nomount-与旧元模块)。
- **UTS View（内核信息伪装）**：设置 → 功能 → 内核信息伪装（UTS View）；可按应用或全局设置 `release` / `version` 等字段。字段必须保持自洽，错误组合可能引发兼容问题；UTS View 与 SUSFS 的"伪装 uname"不能同时占用身份伪装通道。
- **网络隔离（net-isolate）**：设置 → 功能 → 网络隔离；选择普通隔离等模式并勾选目标应用，保存后立即更新内核规则。已有连接不保证立刻断开；不要误选系统组件或自身进程。
- **SUSFS**：设置 → 功能 → SUSFS，按 [SUSFS 使用与隐藏规则](#susfs-使用与隐藏规则) 配置。

---

## SUSFS 使用与隐藏规则

### 管理方式

- 主页应显示 `SUSFS v2.4.0 · Built-In · 无需应用`。
- 打开 **设置 → 功能 → SUSFS**，确认概览：
  - `SUSFS Provider：Built-In v2.4.0 · GKI`
  - 管理方式：**FinaSU 管理**（使用独立 FinaSU 配置，保存在 `/data/adb/ksu/finasu-susfs/`，不安装 `ksu_susfs`，不修改第三方设置）
- **不要**同时安装旧 SUSFS Manager 模块（`susfs_manager`）或第三方 `ksu_susfs`；不要在未停用其他写入方时切到"外部管理"。
- FinaSU 的 SUSFS 规则和内置 **FinaSU Hide** 是两套不同东西：FinaSU Hide 负责隐藏 Bootloader/调试相关属性；`/proc/cmdline`、`/proc/bootconfig` 的伪装要靠 SUSFS 的"伪装 cmdline / bootconfig"。

### 第一步：功能页推荐开关

见[功能页建议初始状态](#功能页建议初始状态)。核心四项：`卸载模块（总开关）` 开、`默认卸载模块` 开、`隐藏挂载记录` 开、`AVC 日志伪装` 开；`FinaSU Hide` 按需；`SU 日志` 按需（想少留痕迹就关）。

### 第二步：SUSFS → 概览

- 打开 **开机自动应用**（默认关闭；安全模式会跳过所有应用操作）。
- 每次修改配置后：**保存 → 立即应用**；涉及规则移除、动态 kstat 等操作需要重启，按页面提示即可。
- 可用 **导出 JSON** 备份配置；换内核/重刷后可用 **导入 JSON** 恢复 FinaSU 配置（只替换 FinaSU 保存的配置，不会清除第三方规则）。

### 第三步：SUSFS → 基础设置

| 项目 | 建议值 | 说明 |
|---|---|---|
| 隐藏 SUSFS 挂载 | 启用 | 隐藏 SUSFS 相关挂载痕迹 |
| SUSFS 日志 | 关闭 | 关闭 SUSFS 内核日志，减少日志痕迹；排查问题时可临时开启 |
| AVC 伪装 | 启用 | 隐藏 SELinux 审计日志中的 KSU 目标上下文 |
| 伪装 uname | 不管理 / 使用真实字段 | 本内核版本串与官方格式一致，通常不需要伪装；它与 UTS View 不能同时占用身份伪装通道 |
| 伪装 cmdline / bootconfig | 可选（见下文） | 仅保存替换文本；不读取实时值，删除配置不会自动还原已生效伪装 |
| App UID 检测阻断 | 先留空 | 只有明确有 App 通过 priority/ioprio 接口探测时，再选择要保护的应用 |

### 第四步：SUSFS → 路径隐藏（隐藏规则）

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

### 第五步：其他标签页

- **文件伪装 → 隐藏内存映射**：先留空。只有检测 App 在 `/proc/pid/maps` 里确实看到某个具体文件路径时，再把那个**文件路径**加进去（不要填目录）。
- **文件伪装 → 文件元数据伪装（kstat）**：先留空；需要伪装 stat 元数据时再加，且通常需要下次正常启动生效。
- **重定向**：留空。`OPEN_REDIRECT` 会改变文件打开目标，配置错误容易影响 App，无明确需求不要加。
- **扩展**：Built-In provider 通常不提供 LKM 专属扩展，留空即可。

### 第六步：保存、应用、重启与验证

1. 点 **保存**，再点 **立即应用**；
2. 重启手机（部分操作需要重启或在下次正常启动生效）；
3. 回 **设置 → 功能 → SUSFS → 概览**，确认上次应用回执没有失败项；
4. 用目标检测 App/场景自行验证；FinaSU 提示"内核已确认"只代表内核接受了操作，不等于隐藏效果已被独立证明。

### 关于"伪装 cmdline / bootconfig"（可选进阶）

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

### 共享设置被外部修改警告

如果功能页出现 **"共享设置已被外部修改"**（例如 `AVC 日志伪装: 关闭 → 开启`），说明旧模块/旧管理器在 FinaSU 保存设置后又改了内核运行值：

1. 在 FinaSU 功能页把对应开关关闭再打开，重新保存当前想要的值；
2. 如果仍未消掉，用 root 执行 `/data/adb/ksu/bin/ksud feature set <名称> <0|1>` 重新对齐基线；
3. 刷新页面确认警告消失。

### 旧 SUSFS Manager / NoMount 残留清理

如果之前装过 `susfs_manager` 或 `nomount` 模块，卸载后建议检查并清理：

```bash
# 1. 确认模块目录已无旧模块（或只剩你正常使用的模块）
ls /data/adb/modules /data/adb/modules_update

# 2. 确认旧 SUSFS Manager 残留（FinaSU 不使用这些文件）；确认不需要后删除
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

# 3. 可顺便清理旧的轮转日志（当前启动的日志仍在使用，按需清理）
ls -l /data/adb/ksu/log
```

- FinaSU 自己使用 `/data/adb/ksu/finasu-susfs/` 保存 SUSFS 配置，不要删除它。
- `/data/adb/ksu/log` 下当前启动的 `dmesg.log`、`logcat.log`、`sulog-YYYY-MM-DD.log` 是 FinaSU 运行日志，会持续写入；不想留 root 操作记录时在功能页关闭 **SU 日志**，并用 LogBox 或手动清理日志。
- `/sdcard/Download` 里的旧安装包/内核 zip（如旧的 `hummer-sukisu-*.zip`、`SukiSU_Nova_*.apk`、`lsp.zip`、`FinaSU-manager.apk`）任何有存储权限的 App 都能看到，介意的话直接删除。

---

## NoMount 与旧元模块

- 本仓库内核内建 NoMount 内核支持（`CONFIG_NOMOUNT=y`，上游 `maxsteeel/nomount` v2.3.1 @ `dcd77d03…`）；FinaSU 管理器自带 NoMount 用户态后端（规则生成、例外 UID、热注入/撤回等），**不需要安装旧的 `nomount` 元模块**。
- FinaSU 检测到 `/data/adb/modules/nomount` 这类上游元模块（id 为 `nomount`、带 `bin/nm` 或 `lkm/nomount.ko`）时，会把注入权让给它，主页"模块挂载"显示 `Metamodule · NoMount · v2.3.1`，FinaSU 内置 NoMount 后端会 stand down（不再自己写规则）。
- 因此：
  - **想用 FinaSU 内置 NoMount（推荐）**：卸载/停用旧的 `nomount` 元模块 → 在 FinaSU **设置 → 功能 → Folk Mount** 配置好后选择内置 (VFS)/NoMount → 重启 → 主页确认"模块挂载"不再是 Metamodule，NoMount 驱动 Ready 且规则数正常。
  - **保留旧元模块**：FinaSU 也能兼容共存，但 NoMount 规则由旧元模块的 `nm` 写入，FinaSU 的 NoMount 例外 UID / 热操作不会接管。
- 从 Magic Mount 切换到 NoMount 前注意默认可见性相反：NoMount 默认**所有 App 都能看到**注入的文件，只有"例外 UID"里的 App 看到原生视图；先配置好例外 App 再切换。
- 如果卸载元模块后不切换模式，FinaSU 的自动模式会回落到内置 Magic Mount，模块照常生效，不会丢 root。
- 页面显示"NoMount 已生成 0 / 0 条规则"不一定是故障：当前若没有模块提供可注入的 `system/` 文件，或在用 Magic Mount，规则数就是 0。NoMount 的完整内核实现和通用说明见 [NoMount 内建详解](nomount.md)。

---

## 模块与日志清理建议

- 正常模块列表应只显示你需要的模块；本项目实测环境只保留 `zygisk_lsposed`、`droidspaces`。
- `susfs_manager` 不是 FinaSU 或本仓库自带的模块；它是第三方 **SuSFS Manager Auto Configuration Module**（ShirkNeko）的自动配置模块，只会在模块列表里出现，SUSFS 本体已编进内核。如果不用 SUSFS Manager 应用，建议停用/卸载该模块，SUSFS 规则统一在 FinaSU 管理。
- 检查挂载状态：主页"模块挂载"显示 `Built-in (Magic Mount)` 或你选择的 NoMount VFS；`/data/adb/metamodule` 在卸载旧元模块后应不存在。
- 每次切换内核/刷机后，FinaSU 的 SUSFS 配置保存在 `/data/adb/ksu/finasu-susfs/`，可跨刷内核保留（但换管理器/清 `/data/adb` 前先导出 JSON）。

---

## 常见问题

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

## 已验证记录（2026-12-17 真机）

构建与真机检查结果（FinaSU 全开版 `lineage-24.0-20261211-hummer-finasu-susfs-full`）：

- **构建**：`manager=fina` + 全部 `enable_*`，成功编译并发布正式 Release；内核 `6.6.144-4k-g01ee97578159`（`v2.0.6-2021267c@HEAD`）。
- **上游版本**：FinaSU `v2.0.6` @ `2021267c6a532ebe46354cfeb6211baf15919d13`；管理器 APK `FinaSU_v2.0.6_33434-release.apk`（`FinaSU-manager.apk`），v2 签名证书 `0x2cc / 2d89b50aaf1db013c2b6738f973f48b62ea21a3a8d7216bfec3521065d448458` 与内核校验值一致。
- **内核配置守卫**：官方 `boot.img` 配置逐项比对通过；FinaSU 全能力自动发现并校验通过（14 项启用 / 5 项有意关闭）；SUSFS 10 子项、`CONFIG_NOMOUNT=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y` 等全部生效。
- **FinaSU Inline 检查**：上游 `kernel/tools/check_susfs_inline.sh` 通过，所有 `ksu_handle_*` 直调点存在。
- **真机状态**：FinaSU 管理器识别为受信官方管理器（`me.yuki.fina` v2.0.6 / 33434-7）；主页显示 `SUSFS Inline Syscall Redirect`、`SUSFS v2.4.0 · Built-In`、SELinux 强制执行、Seccomp 过滤；FolkZygisk 已注入；模块挂载 `Built-in (Magic Mount)`。
- **功能配置**：`/proc/config.gz` 确认 `CONFIG_USB_SERIAL=y`、`CONFIG_USB_SERIAL_FTDI_SIO=y`、`CONFIG_USB_SERIAL_CH341=y`、`CONFIG_USB_SERIAL_CP210X=y`、`CONFIG_USB_SERIAL_PL2303=y`、`CONFIG_NOMOUNT=y`、`CONFIG_KSU_SUSFS=y`、`CONFIG_KSU_HOOK_SUSFS_INLINE=y`；`/sys/module/ftdi_sio`、`/sys/module/usbserial`、`/sys/module/nomount` 已注册。
- **SUSFS 与旧模块清理**：确认卸载 `susfs_manager` / `nomount` 后 `/data/adb/modules` 只剩正常模块、`/data/adb/modules_update` 为空；清理了旧 `susfs_config` 与旧模块日志；同步了功能页 `AVC 日志伪装` 运行值与 FinaSU 配置基线。

---

## 参考

- 上游仓库：[LyraVoid/FinaSU](https://github.com/LyraVoid/FinaSU)（当前跟踪最新正式 release，当前 `v2.0.6`）
- 上游内置能力文档：`https://github.com/LyraVoid/FinaSU/tree/main/website/docs/en/builtin`
- 本仓库工作流与更新策略：[工作流使用指南](workflow.md)
- 通用 SUSFS 命令行/验证：[SUSFS 使用指南](susfs.md)
- 刷入与回滚：[刷入指南与基带分区备份恢复](flash-and-recovery.md)
- 排查记录：[疑难排查记录](troubleshooting.md)
