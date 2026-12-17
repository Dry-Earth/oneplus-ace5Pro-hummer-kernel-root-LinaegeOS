# SUSFS 使用指南（通用 CLI 与 SukiSU）

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

> FinaSU（`manager=fina`）下的 SUSFS 推荐配置和隐藏规则见 [FinaSU 使用指南](finasu.md#susfs-使用与隐藏规则)。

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
