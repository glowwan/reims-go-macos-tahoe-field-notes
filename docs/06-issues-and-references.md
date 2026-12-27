# 06 · Issues 与上游资料索引

下面记录本次排障实际查过、以及最终结论所引用的资料。每条都注明它与本机案例的关系。

## Reims-Go Issues

| Issue / PR | 主题 | 本次是否适用 | 结论 |
| --- | --- | --- | --- |
| [#299](https://github.com/Nwflower/Reims-Go/issues/299) | iMac20,1 虚拟蓝牙导致 `bluetoothd` 循环 | 是 | `Kernel > Block` 排除 `IOBluetoothFamily` 后循环消失 |
| [#300](https://github.com/Nwflower/Reims-Go/pull/300) | 实现蓝牙排除规则的 PR | 参考 | 未合并，所以默认镜像不一定带规则 |
| [#301](https://github.com/Nwflower/Reims-Go/issues/301) | Ryzen 4800H + WHPX 多 vCPU TSC panic，1 vCPU 可安装 | 部分 | 1 vCPU 可启动，但本次转圈另有并发等待；2 vCPU 实测通过 |
| [#378](https://github.com/Nwflower/Reims-Go/issues/378) | Windows 10 / AMD 启动失败，评论区有 1 vCPU 经验 | 参考 | 支持 AMD 多 vCPU 风险不是个例 |
| [#149](https://github.com/Nwflower/Reims-Go/issues/149) | Radeon 780M 设置助理 VA-API / DeviceLost | 否 | 本机是 RTX 3070，无对应设备丢失 |
| [#431](https://github.com/Nwflower/Reims-Go/issues/431) | 离线 `startosinstall` 需要互联网，Code 207 | 否 | 本机是安装后 Setup Assistant 问题，不是安装器联网报错 |
| [#296](https://github.com/Nwflower/Reims-Go/issues/296) | 动态壁纸灰屏；无 kext 时壁纸全白 | 参考 | 与修复前无 kext、无 Metal 的现象一致 |
| [#212](https://github.com/Nwflower/Reims-Go/issues/212) | 运行时切换后 Metal 丢失、GPU bundle 被替换 | 参考 | 说明客户机 Metal 依赖 ReimsGraphics / bundle；本次根因是镜像原本无驱动 |
| [#214](https://github.com/Nwflower/Reims-Go/issues/214) | Chrome GPU 进程因沙箱无法硬件加速 | 否 | 本机是系统级没有 Metal 3，不是只有 Chrome 失效 |
| [#219](https://github.com/Nwflower/Reims-Go/issues/219) | kitty/OpenGL 应用回退软件渲染 | 否 | 本次不是单个 OpenGL 应用问题 |
| [#311](https://github.com/Nwflower/Reims-Go/issues/311) | Intel AC 9560 能否直通给 macOS | 参考 | WHPX 不支持 PCIe 直通；USB Wi‑Fi 也不进原生 IO80211 |
| [#8](https://github.com/Nwflower/Reims-Go/issues/8) | Wi‑Fi 无法使用 | 是（限制） | 维护者确认暂不支持原生 Wi‑Fi / iPhone 镜像 |
| [#150](https://github.com/Nwflower/Reims-Go/issues/150) | Wi‑Fi / 蓝牙功能跟踪 | 是（限制） | 后续无线能力集中跟踪 |
| [#231](https://github.com/Nwflower/Reims-Go/issues/231) | 请求增加蓝牙与 Wi‑Fi | 是（限制） | 维护者说明桥接只提供虚拟以太网；USB 蓝牙可透传但不是 Wi‑Fi |
| [#327](https://github.com/Nwflower/Reims-Go/issues/327) | Arc A770 安装与 Metal 成功报告 | 是（限制） | 把客户机没有 Wi‑Fi/蓝牙列为当前预期限制 |
| [#376](https://github.com/Nwflower/Reims-Go/pull/376) | USB 重定向 | 仅蓝牙方向 | 用于兼容 USB 蓝牙设备，不是 Wi‑Fi 解决方案 |

## 上游文档与源码

- [Reims-Go README（中文）](https://github.com/Nwflower/Reims-Go/blob/main/README.zh-CN.md)：项目定位、GPU 加速、NVIDIA RTX 与 macOS Tahoe 26 测试范围、FAQ。
- [reims-vgpu README](https://github.com/reims-go/reims-vgpu/blob/master/README.md)：说明客户机驱动由 `reims-ctl` 放入 VM 的 OpenCore 镜像，macOS 内不需要安装；驱动当前支持 macOS 26.4 及以后。
- [Reims vGPU 图形 kext 设计文档](https://github.com/reims-go/reims-vgpu/blob/master/docs/graphics-kext/design.md)：加载顺序、Graft 绑定、父类布局检查、失败时系统退回软件合成。
- [reims-ctl 帮助信息](https://github.com/Nwflower/Reims-Go)：本次从已安装运行时读取 `update-opencore --help`、`start --help` 与 `show`，确认“无 Reims 驱动的自有镜像不会自动补装”。
- [Reims-Go CHANGELOG](https://github.com/Nwflower/Reims-Go/blob/main/CHANGELOG.md)：Npcap 桥接、Guest Tools、USB 重定向等功能的版本说明。

## 最终归因

### Setup Assistant 转圈

两个独立问题叠加：

1. 蓝牙崩溃循环：由 OpenCore 排除规则解决；
2. 1 vCPU 下的并发等待：由 2 vCPU 解决。

### GPU 不被识别

不是宿主机 Vulkan 失败，也不是 RTX 3070 不在支持范围。根因是 OpenCore 镜像缺少 Reims 客户机驱动，使用 `update-opencore` 重建并重新应用手工规则后恢复。

### Wi‑Fi

不是可修复的配置错误，而是当前 WHPX x86 虚拟架构的限制。没有假装通过安装不明 kext 解决，也没有修改宿主无线网络。

## 引用原则

- Issue 中的结论以当时可见的维护者回复和项目文档为准。
- 其他用户的硬件结果只作为线索，不直接当作本机保证。
- 我们自己的实测结果与推测分开记录；例如“1 vCPU 协作线程等待”来自本机采样，而“所有 Ryzen 都适用 2 vCPU”不是我们的结论。
