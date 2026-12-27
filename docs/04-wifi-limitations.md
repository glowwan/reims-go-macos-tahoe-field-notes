# 04 · Wi‑Fi：当前架构的能力边界

## 现象

macOS「系统设置 → Wi‑Fi」无法搜索或加入网络。客户机里运行：

```bash
networksetup -listallhardwareports
```

只看到一块以太网：

```text
Hardware Port: Ethernet
Device: en0
Ethernet Address: <redacted-guest-mac>

VLAN Configurations
===================
```

没有 `Hardware Port: Wi‑Fi`、`AirPort` 或无线接口。系统设置中即使能看到 Wi‑Fi 面板，也无法打开并扫描网络。

## 当前网络实际是什么

QEMU 命令里使用的是：

```text
-netdev user,id=net0,ipv6=off
-device virtio-net-pci,netdev=net0,id=net0,mac=<redacted>,addr=0x3
```

这是用户态 NAT 加 `virtio-net` 虚拟以太网卡。macOS 把它识别为 `Ethernet`，不是 Wi‑Fi。

这条虚拟以太网是通的：系统可以加载天气、访问网络服务。宿主使用有线还是无线，对 NAT 客户机是透明的；客户机不需要也不拥有宿主的无线网卡。

## 官方结论

维护者 yxc0915 在 2026-12-20 的 Issue 回复中给出了明确边界。

### PCIe 无线网卡直通不可行

[#311](https://github.com/Nwflower/Reims-Go/issues/311) 询问能否把宿主 Intel Wireless-AC 9560 直通给 macOS，并使用 `itlwm` / `AirportItlwm`。回复是：

- Windows WHPX 不向 QEMU 暴露 PCIe/VFIO 设备直通；
- 因此不能把宿主的 PCIe 无线网卡交给 macOS 原生驱动。

本机宿主无线网卡是 Intel Wi‑Fi 6 AX200，同样属于 PCIe 设备，不适用直通方案。

### USB Wi‑Fi 网卡不能进入原生 IO80211

[#8](https://github.com/Nwflower/Reims-Go/issues/8) 和 [#231](https://github.com/Nwflower/Reims-Go/issues/231) 的回复指出：

- macOS Tahoe 26 已移除旧式第三方 AirPort 驱动；
- 即使通过 USB 重定向把 USB Wi‑Fi 网卡交给客户机，也不会被整合进 Apple 原生 `IO80211` 无线栈；
- 因此不能得到原生 Wi‑Fi 设置、AirDrop 或 iPhone 镜像所依赖的无线环境。

### Npcap 桥接也不等于原生 Wi‑Fi

Reims-Go 支持用 Npcap 把虚拟机桥接到宿主有线或无线网卡。回复明确说明：

- 桥接可以把客户机的二层流量送到宿主 WLAN；
- macOS 里仍然是 `virtio-net` 虚拟以太网；
- 系统不会出现 Wi‑Fi 图标、无线扫描列表或原生连续互通。

### 当前跟踪位置

维护者把原生 Wi‑Fi 与蓝牙后续进展集中在：

- [#150](https://github.com/Nwflower/Reims-Go/issues/150)：Wi‑Fi 与蓝牙功能跟踪；
- [#8](https://github.com/Nwflower/Reims-Go/issues/8)：Wi‑Fi 无法使用；
- [#327](https://github.com/Nwflower/Reims-Go/issues/327)：明确把“客户机没有 Wi‑Fi/蓝牙”列为当前预期限制。

另外，PR #376 合入的是**兼容 USB 蓝牙设备的重定向**（需要较新的运行时），不是虚拟 Wi‑Fi，也不能让 iPhone 镜像在没有原生无线连续互通的情况下工作。

## 结论

**原生 Wi‑Fi 目前无法通过安装 kext、改 OpenCore 或切换桥接模式修复。**  
原因不是驱动缺失，而是虚拟机没有向 macOS 暴露可被原生无线栈接管的 AirPort 硬件，并且 Windows WHPX 的架构不允许所需直通。

## 可行的替代路径

| 目标 | 方案 | 客户机看到什么 | 备注 |
| --- | --- | --- | --- |
| 客户机上网 | 保持当前 NAT | `Ethernet`（`en0`） | 已可用；宿主用 Wi‑Fi 时流量也随宿主走 Wi‑Fi |
| 让流量明确经过宿主 WLAN | Npcap 1.83+ 桥接到宿主无线网卡 | 仍是虚拟以太网 | 需宿主先连接 Wi‑Fi 并安装 Npcap |
| 同局域网访问虚拟机 | Npcap 桥接 | 仍是虚拟以太网 | 见 Reims-Go 网络设置；无线广播环境下需留意相关桥接问题 |
| 原生 Wi‑Fi、AirDrop、iPhone 镜像 | 当前 WHPX x86 VM 不支持 | 无 AirPort | 等待上游 #150 的后续支持 |

本次只做了只读检查，没有改动宿主网络、没有安装 Npcap，也没有修改 VM 网络模式。宿主当时使用有线以太网，WLAN 未连接。

## 脱敏说明

原始 `networksetup` 输出包含客户机 MAC 地址，本仓库将其替换为 `<redacted-guest-mac>`，没有发布原始截图或完整地址。
