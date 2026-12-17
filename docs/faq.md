# 常见问题（FAQ）

> 本文档由原 README 拆分整理，内容保持完整。 返回总目录：[README](../README.md)

> FinaSU 相关问题（管理器配对、NoMount 元模块、SUSFS 隐藏规则等）见 [FinaSU 使用指南](finasu.md#常见问题)。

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
A：先在管理器里找“拓展功能 / SUSFS”，或用 `ksud susfs status` 确认内核侧已启用（`true`）。

**Q：刷完 WebUI 白屏？**
A：先确认刷的是带修复的版本（boot.img 里能搜到 `setprocattr EINVAL fallback`），再抓 `logcat` 看 `selinux_android_setcontext`。如果还有问题，参考上面的排查记录。

**Q：dmesg 里有 `sched_walt` WARNING，或者 load average 一直 11，要紧吗？**
A：见「疑难排查记录 → 5. 真机长期运行健康检查」。`sched_walt` 那条是高通 WALT 撞上上游调试断言，只 taint `W`；loadavg 11 是厂商 D 状态线程造成的假负载，CPU 实际接近全闲。

**Q：定时 workflow 会自己停吗？**
A：公开仓库连续 60 天无活动时 GitHub 可能暂停 schedule，手动 Run 一次即可恢复。
