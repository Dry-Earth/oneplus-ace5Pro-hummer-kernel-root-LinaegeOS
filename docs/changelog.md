# 版本历史

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

- **2026-12-17（README 分类整理 / FinaSU 使用指南）**：README 拆分为分类目录入口，原有内容完整迁移到 `docs/` 各专题文档；新增 [`docs/finasu.md`](finasu.md)，补充 FinaSU 刷入与首次设置、全部内置能力、SUSFS 隐藏规则与路径清单、NoMount 注意事项和常见问题。

## 📝 版本历史

- **2026-12-17（FinaSU 自动全开版 / 自动跟随最新版）**：新增每天北京时间 21:00（`0 13 * * *`）的 FinaSU 全开版定时任务（`manager=fina` + `full_profile.py` 全部 `enable_*`，tag `lineage-24.0-<日期>-hummer-finasu-susfs-full`，不占 Latest）；`resolve` 改为自动解析 FinaSU 官方最新稳定 release 的 tag / commit / APK / SHA-256 digest（当前 `v2.0.6`），不再硬编码版本；新增 `scripts/finasu_capabilities.py` 自动发现并开启 `FinaSU/kernel/Kconfig` 的全部 `KSU*` 能力开关，新增 `scripts/verify_apk_signer.py` 在发布前校验下载 APK 的 v2 签名证书（`0x2cc / 2d89b50a…`）。同日 FinaSU 正式 Release `lineage-24.0-20261211-hummer-finasu-susfs` 首次发布。
- **2026-12-17（FinaSU 选项）**：新增 workflow input `manager`（`sukisu` 默认 / `fina`），支持 FinaSU `v2.0.6` 内置驱动（SUSFS Inline + 全部内置能力 + 全 SUSFS 子项 + NoMount），新增 `config/hummer_finasu.config`；`fina` 构建会校验管理器签名（`0x2cc / 2d89b50a…`）、preinit UAPI 头、`check_susfs_inline.sh` 直调点，并产出 `finasu-susfs` 变体（不占 Latest）。
- **2026-12-16（USB 串口内建 FTDI）**：`enable_usb_serial` 现在除 CH341 / CP210x / PL2303 外还内建 `CONFIG_USB_SERIAL_FTDI_SIO=y`。原因是开启开关后 `USB_SERIAL` 从官方的 `=m` 变成 `=y`，厂商 `ftdi_sio.ko` 自动加载时会先 `modprobe usbserial`，而 `usbserial` 已内建、加载报 `File exists` 而中止，FTDI 因此不可用；一并内建后不依赖 `vendor_dlkm`。关闭开关时仍保持官方 `USB_SERIAL=m` + `FTDI_SIO=m`。
- **2026-12-12（Release 正文自带 SHA-256）**：发布步骤现在会在打包完成后计算 `AK3-*.zip`、`modules-zip/*.zip`（LogBox / NTsync-perm / BBR-enable）和 `boot-*.img` 的 SHA-256，写进 Release 正文的 `### SHA-256` 小节（管理器 APK 的校验值原本就有）。刷之前不用再下载文件自己算，直接对着 Release 页面核对即可。
- **2026-12-12（eBPF 加固开关：实测无效后移除）**：曾新增 `enable_bpf_hardening`（`CONFIG_BPF_UNPRIV_DEFAULT_OFF=y`）并跑通验证构建（`tag_suffix=-bpf-test`，[run 48934526109](https://github.com/Dry-Earth/oneplus-ace5Pro-hummer-kernel-root-LinaegeOS/actions/runs/48934526109)，13m16s，守卫 `7146 official symbols kept, 56 new symbols added`）。刷入 `-full` 后确认它在 Android 上无效：开机的 `netbpfload`（`NetBpfLoad.cpp`，以 root 运行）会主动把 `unprivileged_bpf_disabled` 写回 0，WARNING 与 `spectre_v2: Vulnerable` 照旧——6.4 之后内核只要有人 write 就打印警告，所以那条 WARNING 与 config 默认值无关。该开关已删除（config fragment、workflow 接线、`resolve_build.py` 输出、`crc-test.yml` 矩阵项），构建恢复为完全跟随官方 config；结论与"运行时写 2"的方法保留在「非特权 eBPF 与 Spectre 警告」和 `docs/known-logs.md`。同时修正 `docs/known-logs.md` 的 taint 说明：`taint=4608` 是 `TAINT_OOT_MODULE`(4096) + `TAINT_WARN`(512)，512 正是 `pmic_arb_wait_for_done` 那条 WARN 置上的（旧文档误记为 staging driver）。
- **2026-12-05（文档：容器 GPU / 良性日志）**：新增 [`docs/droidspaces-gpu.md`](droidspaces-gpu.md)，记录 Droidspaces 容器（Kali / DryKali）的 Mesa 27 + LLVM 19.1 兼容层、kgsl 环境变量、部署/验证/回滚；新增 [`docs/known-logs.md`](known-logs.md)，汇总 `pmic_arb_wait_for_done`、`fsck.f2fs` linker、unprivileged eBPF 三条良性日志的判定与可选加固。
- **2026-12-03（LogBox）**：新增 `LogBox.zip` 辅助模块，提供 WebUI 和 `logctl` CLI，可查看内核/崩溃/ANR/tombstone/dropbox/KSU 日志，支持导出到 `/sdcard/Download/LogBox`，以及先备份再清理；随 Release 打包。
- **2026-12-03（全开自动枚举）**：20:00 定时全开改为 `scripts/full_profile.py` 自动读取 `build.yml` 中所有 `enable_*` 输入并置为 `true`；新增功能只要按 `enable_*` 约定接入，就会自动进入全开版，不再维护单独列表。
- **2026-12-03（NoMount）**：新增 `enable_nomount`（默认开），把 NoMount v2.3.1 `kernel/src` 内建到 `fs/nomount`，使用 `CONFIG_NOMOUNT=y`；元模块仍由用户安装。CRC 实测 **0/593**、已有符号 0 变化、新增导出符号 0。已发布 `-full-nomount-nft` 并真机验证内建生效：`/proc/modules` 无 nomount、`nm rule/uid` 正常、与 SUSFS 共存。完整实现过程、使用教程和注意事项见 [`docs/nomount.md`](nomount.md)。
- **2026-12-02（nftables）**：新增 `enable_nftables` 开关（默认关）和补丁后 CRC 模式；`scripts/apply_nftables_netns_patch.py` 把 `gencursor` 挪进 `nftables_pernet`，保持 `struct net` ABI。CRC 实测 **0/593**、0 个已有符号 CRC 变化、新增 63 个符号。已发布 `-full-nft-test` 并真机验证：nft 规则 / set 可正常下发、CPU/PID cgroup 实测生效、570 个模块 0 CRC 拒绝。刻意关闭 `NFT_SYNPROXY`（`SYN_COOKIES`）和 `NF_FLOW_TABLE`（`netns_ft`）。详细记录见 [`docs/nftables.md`](nftables.md)。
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
