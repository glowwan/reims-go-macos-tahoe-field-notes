# Reims-Go macOS Tahoe 实装排障手记

一台 Windows 笔记本上的 Reims-Go / macOS Tahoe 26.7.5 实装记录：从 U 盘安装介质、设置助理转圈，到 Reims vGPU / Metal 3 修复，再到 Wi‑Fi 能力边界的完整复盘。

> 这是一个社区经验记录，不是 Reims-Go 官方文档。所有截图、命令和配置均已脱敏；原始日志、账号、序列号、MAC 地址、密码与令牌均未发布。

## 最终状态

| 项目 | 结果 |
| --- | --- |
| macOS | Tahoe 26.7.5（25G450），简体中文、中国大陆地区、中国标准时间 |
| 虚拟机 | 2 vCPU、8192 MiB 内存、Reims vGPU、NAT 网络 |
| GPU / Metal | **正常**：Metal 3、7.8 GB VRAM、Device ID `0x5247` |
| Reims 客户机驱动 | **已加载**：`Graft`、`ReimsGraphics`、`RgfxGate` |
| 视觉特效 | 彩色壁纸、透明与模糊效果恢复 |
| 网络 | 虚拟以太网 `en0`（`virtio-net`）可上网 |
| 原生 Wi‑Fi | **不支持**：当前 WHPX x86 架构没有模拟 AirPort 硬件 |
| 安装盘 | 安装完成后已从虚拟机弹出 |

## 快速证据

修复前，macOS 只看到一个 13 MB、`No Kext Loaded` 的通用显示设备：

![修复前：13 MB VRAM、No Kext Loaded](assets/01-before-gpu-generic.png)

修复后，同一个虚拟机识别到 RTX 3070 Laptop GPU、7.8 GB VRAM 和 Metal 3：

![修复后：7.8 GB VRAM、Metal 3](assets/02-after-gpu-metal.png)

三个 Reims 客户机内核扩展全部加载：

![修复后：Reims 驱动已加载](assets/03-after-kexts-loaded.png)

桌面恢复彩色壁纸与半透明效果（终端窗口和天气组件已模糊处理）：

![修复后的 macOS 桌面](assets/04-desktop-after-fix.png)

## 测试环境

| 部件 | 配置 |
| --- | --- |
| CPU | AMD Ryzen 7 5800H，8 核 16 线程 |
| 独立显卡 | NVIDIA GeForce RTX 3070 Laptop GPU，8 GB 级显存 |
| 宿主机内存 | 16 GB |
| Windows | Windows 11，内部版本 26300 |
| Reims-Go | v0.3.1 |
| 运行时 | `c3f4008` |
| 客户机 | macOS Tahoe 26.7.5（25G450） |

> 隐私说明：上表只保留排障所需的硬件与软件型号。机器序列号、SMBIOS 身份、真实 MAC、账号名、主机名、密码和令牌均未收录。

## 四个主要问题与结论

### 1. 设置助理在「选择国家或地区」后一直转圈

- `iMac20,1` SMBIOS 让 macOS 误以为存在 Broadcom UART 蓝牙，`bluetoothd` 因缺少 `/dev/cu.BLTH` 循环重启（[#299](https://github.com/Nwflower/Reims-Go/issues/299)）。
- 在 OpenCore 的 `Kernel > Block` 中排除 `com.apple.iokit.IOBluetoothFamily` 后，蓝牙循环消失，但点击「继续」仍会卡住。
- 进程采样发现 Setup Assistant 主线程空闲，一个协作线程停在 `dispatch_semaphore_wait`；`WindowServer` 持续占用约 62% CPU。
- 把虚拟机从 **1 vCPU 调到 2 vCPU** 后，设置助理立即越过该页并继续完成。AMD + WHPX 的多 vCPU TSC 风险见 [#301](https://github.com/Nwflower/Reims-Go/issues/301) / [#378](https://github.com/Nwflower/Reims-Go/issues/378)；本机 5800H 在 2 vCPU 下实测稳定，但不代表所有 Ryzen 机型都如此。

详见 [设置助理转圈的诊断与修复](docs/02-setup-assistant-hang.md)。

### 2. 进入桌面后没有 GPU / Metal 加速

根因不是宿主机 Vulkan，而是 **OpenCore 镜像里没有 Reims 的客户机驱动**：

- `system_profiler SPDisplaysDataType` 显示 `VRAM 13 MB`、`No Kext Loaded`；
- `Kernel > Add` 为 0 项，`EFI/OC/Kexts` 为空；
- 用 `reims-ctl update-opencore` 重新生成镜像后，`Graft.kext`、`ReimsGraphics.kext`、`RgfxGate.kext` 与三条 `Kernel > Add` 才出现；
- 新镜像不会继承手工修改，因此随后要重新加入蓝牙排除规则。

详见 [Reims vGPU / Metal 3 修复](docs/03-reims-vgpu-metal.md)。

### 3. Wi‑Fi 打不开

macOS 里只有 `Hardware Port: Ethernet` 的 `virtio-net` 虚拟网卡，没有 AirPort 硬件。维护者明确说明：

- Windows WHPX 不支持 PCIe 无线网卡直通；
- macOS Tahoe 不再使用旧式第三方 AirPort kext，USB Wi‑Fi 网卡也不会进入原生 `IO80211` 无线栈；
- Npcap 桥接可以让虚拟以太网的流量经过宿主 WLAN，但 macOS 仍把它显示为以太网。

这不是缺少某个驱动，而是当前架构的已知边界，集中跟踪于 [#150](https://github.com/Nwflower/Reims-Go/issues/150)。

详见 [Wi‑Fi 能力边界与替代方案](docs/04-wifi-limitations.md)。

### 4. 系统更新与手工修改的持久性

- 当前 macOS 26.7.5 已是更新目录里最新的 macOS；当时软件更新只提供 Safari 27.3.1。
- macOS 26 是最后一个支持 Intel Mac 的大版本，不应在这台 `iMac20,1` x86 虚拟机上升级 macOS 27。
- 普通 macOS 更新通常不会改动独立的 OpenCore 盘或 VM 配置，但新内核可能让旧版注入驱动失效。
- `update-opencore` 会保留机器身份和 GPU 驱动，却**不会保留手工加入的蓝牙规则等自定义修改**。

详见 [更新、备份与恢复注意事项](docs/05-updates-and-backups.md)。

## 文档目录

| 文档 | 内容 |
| --- | --- |
| [01 · 安装与首次启动](docs/01-installation-and-first-boot.md) | U 盘离线安装介质、虚拟机配置、首次启动现象 |
| [02 · 设置助理转圈](docs/02-setup-assistant-hang.md) | 蓝牙循环、1 vCPU 并发等待、2 vCPU 修复、采样方法 |
| [03 · Reims vGPU / Metal 3](docs/03-reims-vgpu-metal.md) | 缺驱动的证据、`update-opencore`、重新加蓝牙规则、验证输出 |
| [04 · Wi‑Fi 边界](docs/04-wifi-limitations.md) | 官方限制、NAT / Npcap 桥接、原生 Wi‑Fi 与连续互通 |
| [05 · 更新与备份](docs/05-updates-and-backups.md) | 系统更新、运行时升级、OpenCore 自定义修改保护 |
| [06 · Issues 与上游资料索引](docs/06-issues-and-references.md) | 查过的 Issue、文档与每条线索是否适用 |
| [07 · 隐私与脱敏说明](docs/07-privacy-redaction.md) | 删除了什么、截图如何裁剪、哪些内容只保留在本机 |

## 可复用片段

- [检查 GPU、Metal 与 Reims kext](snippets/check-gpu.sh)
- [OpenCore `Kernel > Block` 蓝牙排除规则](snippets/opencore-bluetooth-block.xml)
- [更新 OpenCore 后恢复手工修改的工作流](snippets/update-opencore-workflow.ps1)
- [截图脱敏脚本](tools/redact_screenshots.py)

这些片段是本次排障中整理出的示例，不是上游发布的安装程序。执行前请备份虚拟机目录并确认设备名、路径和版本。

## 致谢

感谢 [Nwflower/Reims-Go](https://github.com/Nwflower/Reims-Go) 与维护者、贡献者，尤其是 [yxc0915](https://github.com/yxc0915) 在 Issues 中对蓝牙、GPU、运行时和网络边界的耐心说明。

也感谢上游项目：

- [reims-go/reims-vgpu](https://github.com/reims-go/reims-vgpu) 与 [steelbrain/reims-vgpu](https://github.com/steelbrain/reims-vgpu)
- [reims-go/metal2vulkan](https://github.com/reims-go/metal2vulkan)
- [reims-go/qemu-reims-vgpu](https://github.com/reims-go/qemu-reims-vgpu)
- [OpenCorePkg](https://github.com/acidanthera/OpenCorePkg)
- QEMU 及所有为 macOS on Windows 铺路的开源贡献者

没有这些工作，这台机器上的 macOS 无法达到目前可用的程度。

## 许可

本仓库的原创文字与脚本采用 MIT License，见 [LICENSE](LICENSE)。第三方项目名称、商标与链接归各自所有者。
