# 容器支持：Droidspaces 与 cgroup 限制

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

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

完整部署、验证、已知提示与回滚步骤见 [`docs/droidspaces-gpu.md`](droidspaces-gpu.md)。
