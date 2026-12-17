# 刷入指南与基带分区备份恢复

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

## 📦 刷入指南

> [!WARNING]
> 刷入第三方内核有风险。刷前务必备份当前 `boot` 分区；确认手机已 OTA 到与 Release 对应的 nightly。

### 方式一：Kernel Flasher / ReKernelFlasher（推荐）

1. 在 [Releases](../../../releases) 下载 `AK3-*.zip`。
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
- 首次刷入 FinaSU 前建议卸掉旧 `nomount` 元模块和 `susfs_manager` 模块；完整配置步骤、隐藏规则和常见问题见 [FinaSU 使用指南](finasu.md)。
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

> FinaSU 内核请使用对应 Release 的 `FinaSU-manager.apk`（包名 `me.yuki.fina`），不要混用 SukiSU 管理器；完整流程见 [FinaSU 使用指南](finasu.md#刷入与首次设置)。
