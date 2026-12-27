# 03 · Reims vGPU / Metal 3：从通用显示设备到硬件加速

## 症状

设置助理完成后可以进入桌面，但图形状态明显不对：

- 壁纸是纯白或深灰纯色，没有彩色风景；
- 桌面组件没有半透明和模糊；
- `system_profiler SPDisplaysDataType` 只报告：

```text
Type: GPU
VRAM (Total): 13 MB
Device ID: 0x5247
Revision ID: 0x0000
Kernel Extension Info: No Kext Loaded
```

宿主机 `qemu.log` 中能看到 Reims vGPU 已在 RTX 3070 Laptop GPU 上初始化，说明 Vulkan 设备本身正常。但客户机没有加载 Reims 的 GPU 驱动。

## 根因：OpenCore 镜像里没有客户机驱动

检查虚拟机的 `opencore.qcow2` 后确认：

- `Kernel > Add` 有 **0 项**；
- `EFI/OC/Kexts` 是空目录；
- macOS 的 `kmutil showloaded` / `kextstat` 中没有任何 `ReimsGraphics`、`RgfxGate` 或 `graft`；
- 因而系统退回到通用显示路径，只有软件合成，没有 Metal 硬件加速。

这与 Issue [#296](https://github.com/Nwflower/Reims-Go/issues/296) 中描述的现象一致：没有加载三个 Reims kext 时，壁纸全白、特效失效；[#212](https://github.com/Nwflower/Reims-Go/issues/212) 也说明 ReimsGraphics / Metal bundle 丢失时会导致 Metal 失效。

## 为什么 `start` 没有自动补上

上游 [reims-vgpu README](https://github.com/reims-go/reims-vgpu/blob/master/README.md) 写明：客户机驱动由 `reims-ctl` 放进虚拟机的 OpenCore 镜像，macOS 内不需要另装驱动。

但本机运行时的 `reims-ctl update-opencore --help` 说明：

- 如果旧镜像持有的是其他版本驱动，或持有部分 Reims 驱动，`start` 会重新生成；
- 如果镜像里**一个 Reims 驱动都没有**，它会被当成用户自己的镜像，`start` 保持原样并只给警告；
- 这种镜像必须显式重新生成。

本次旧 OpenCore 正是“一个驱动都没有”的状态，所以仅重启 VM 不会修复。

## 修复步骤

### 1. 停止虚拟机并备份

```powershell
& $ReimsCtl stop $VmName
```

停止后备份整个 VM 目录，至少单独备份 `opencore.qcow2`、`vm.toml`、`OVMF_VARS.fd` 和 `disk.qcow2`。

### 2. 重新生成带 GPU 驱动的 OpenCore

```powershell
& $ReimsCtl update-opencore $VmName
```

本次命令输出（已去掉个人路径与序列号）：

```text
building the OpenCore 1.0.8 image
Wrote ...\opencore.new.qcow2
OpenCore presents the VM as an iMac20,1 ...
a new OpenCore image, presenting the same iMac20,1 ...
```

重新生成后的镜像从约 2.8 MiB 增长到约 5.9 MiB，并出现：

```text
EFI/OC/Kexts/Graft.kext/Contents/MacOS/Graft
EFI/OC/Kexts/ReimsGraphics.kext/Contents/MacOS/ReimsGraphics
EFI/OC/Kexts/RgfxGate.kext/Contents/MacOS/RgfxGate
```

`Kernel > Add` 也出现三条 `Enabled=true` 的记录：

| BundlePath | MinKernel | Arch |
| --- | --- | --- |
| `Graft.kext` | `20.0.0` | `x86_64` |
| `ReimsGraphics.kext` | `20.0.0` | `x86_64` |
| `RgfxGate.kext` | `20.0.0` | `x86_64` |

### 3. 重新应用手工修改

`update-opencore` 保留同一台 Mac 的身份和 GPU 驱动，但**不会保留旧镜像里其他手工修改**。因此必须重新加入：

- `Kernel > Block` 的 `com.apple.iokit.IOBluetoothFamily` 排除规则；
- 干净启动参数 `keepsyms=1 tlbto_us=0 vti=9`；
- 任何其他自己添加过的 kext、NVRAM 或 boot-args。

规则内容见 [`snippets/opencore-bluetooth-block.xml`](../snippets/opencore-bluetooth-block.xml)。

### 4. 启动并验证

启动后确认 OpenCore 没有被再次重写掉手工规则，然后在 macOS 里执行：

```bash
system_profiler SPDisplaysDataType
kmutil showloaded | grep -E 'ai\.aneesiqbal\.(graft|RgfxGate|ReimsGraphics)'
```

## 修复后的实测输出

### System Profiler

![修复后的 GPU 与 Metal](../assets/02-after-gpu-metal.png)

文字版：

```text
AMD - GeForce RTX 3070 Laptop GPU:

  Chipset Model: AMD - GeForce RTX 3070 Laptop GPU
  Type: GPU
  VRAM (Total): 7.8 GB
  Device ID: 0x5247
  Revision ID: 0x0000
  Metal Support: Metal 3
  Displays:
    Reims Display:
      Resolution: 2320 x 1456
      UI Looks like: 2320 x 1456 @ 165.00Hz
      Main Display: Yes
      Online: Yes
```

芯片名称前缀 `AMD -` 是虚拟驱动在客户机中的显示名称；宿主机日志确认实际使用的是 NVIDIA GeForce RTX 3070 Laptop GPU（PCI `10de:24dd`），客户机 Metal 3 正常。

### 已加载的 kext

```text
ai.aneesiqbal.graft          (0.4.0)
ai.aneesiqbal.RgfxGate       (1.0.0)
ai.aneesiqbal.ReimsGraphics  (1.0.0)
```

完整脱敏截图见 [03-after-kexts-loaded.png](../assets/03-after-kexts-loaded.png)。

### 宿主机日志里程碑

`qemu.log` 中出现：

```text
the guest binds its first doorbell page ...
the display shows IOSurface ...
```

说明客户机驱动已经接管虚拟 GPU 并向宿主提交显示表面；同时未出现 `DeviceLost`、`READ_INVALID`、`WRITE_INVALID` 或 GPU page fault。

### 桌面视觉

彩色壁纸恢复，透明、模糊、组件圆角与 Dock 半透明效果正常。见 [04-desktop-after-fix.png](../assets/04-desktop-after-fix.png)（终端与天气组件已模糊）。

## 最终 OpenCore 需要同时保留的内容

```text
Kernel > Add
  Graft.kext
  ReimsGraphics.kext
  RgfxGate.kext

Kernel > Block
  com.apple.iokit.IOBluetoothFamily   Strategy=Exclude

NVRAM boot-args
  keepsyms=1 tlbto_us=0 vti=9
```

最终修复版 `opencore.qcow2` 另存于本机 `diagnostic-backup`，没有上传到 GitHub。
