# 02 · 设置助理转圈：蓝牙循环与 1 vCPU 并发等待

## 症状

macOS 安装完成后的首次启动中，Setup Assistant 可以显示国家/地区列表，但选择地区并点击「继续」后，底部一直转圈，等待数分钟没有进入下一步。在线、离线均可复现；1 vCPU 下也可复现。

宿主机 `qemu.log` 中没有 `DeviceLost`、`READ_INVALID` 或 panic，QEMU 仍在运行。这与 AMD Radeon 核显在设置助理阶段发生的 VA-API/DeviceLost（[#149](https://github.com/Nwflower/Reims-Go/issues/149)）不同：本机使用的是 NVIDIA RTX 3070 Laptop GPU，没有对应设备丢失日志。

## 线索一：#299 的虚拟蓝牙崩溃循环

### Issue 结论

[Nwflower/Reims-Go#299](https://github.com/Nwflower/Reims-Go/issues/299) 报告：`iMac20,1` SMBIOS 会让 macOS 26 以为机器有 Broadcom UART 蓝牙，`bluetoothd` 因缺少 `/dev/cu.BLTH` 每约 31 秒重启。上游曾有 [PR #300](https://github.com/Nwflower/Reims-Go/pull/300) 实现排除规则，但未合并进默认 OpenCore 镜像。

### 修复规则

在 OpenCore `config.plist` 的 `Kernel > Block` 数组加入：

```xml
<dict>
    <key>Arch</key>
    <string>Any</string>
    <key>Comment</key>
    <string>Block Bluetooth: none in VM</string>
    <key>Enabled</key>
    <true/>
    <key>Identifier</key>
    <string>com.apple.iokit.IOBluetoothFamily</string>
    <key>MaxKernel</key>
    <string></string>
    <key>MinKernel</key>
    <string></string>
    <key>Strategy</key>
    <string>Exclude</string>
</dict>
```

完整片段见 [`snippets/opencore-bluetooth-block.xml`](../snippets/opencore-bluetooth-block.xml)。

### 观察结果

加规则前，详细启动日志里反复出现 `bluetoothd` 与 `AppleKeyStore: unexpected session uid: -1`；加规则后，`bluetoothd` 只启动一次，循环停止，设置助理也能稳定显示国家/地区页面。

但点击「继续」后仍然转圈。因此蓝牙循环是一个真实问题，**但不是转圈的唯一原因**。

## 线索二：#301 / #378 的 AMD Ryzen + WHPX 多 vCPU 问题

[#301](https://github.com/Nwflower/Reims-Go/issues/301) 报告 Ryzen 7 4800H + WHPX 多 vCPU 会出现 TSC `Non-monotonic time` panic，1 vCPU 可以进入 Recovery 并完成安装。[#378](https://github.com/Nwflower/Reims-Go/issues/378) 的评论也有 Ryzen 7 5700X 用 1 vCPU 完成安装的反馈。

据此把虚拟机降到 1 vCPU。系统可以启动到设置助理，但转圈问题仍在。也就是说，**1 vCPU 是当时绕过启动 panic 的办法，却不是设置助理的最终解**。

## 真正卡在哪里：进程采样

### 临时日志与采样

为了看到 Setup Assistant 的等待点，调试期间在单用户模式挂载数据卷，并临时安装了一个本地 LaunchDaemon：

- 正常启动后延迟一段时间，把相关进程的统一日志写到数据卷；
- 再用 `/usr/bin/sample` 对 Setup Assistant 做 3 秒进程采样；
- 诊断完成后删除 LaunchDaemon、脚本、日志与采样文件。

这些原始日志和采样没有发布；本仓库只保留结论和脱敏后的截图。

### 采样结果

Setup Assistant 主线程在 AppKit 事件循环中等待 `mach_msg`，没有忙等。另一个 `com.apple.root.user-initiated-qos.cooperative` 工作线程停在：

```text
dispatch_semaphore_wait_slow
  <- Setup Assistant 内部调用帧
  <- libdispatch cooperative worker
```

同时，转圈期间 `WindowServer` 约占 62% CPU，而 Setup Assistant 本身只有约 0.3%。界面动画在跑，但设置助理的业务线程一直等不到信号。

### 判断

这个等待发生在 1 vCPU 环境。把 VM 改成 **2 vCPU** 后，Setup Assistant 立即推进到「向此 Mac 传输数据」，之后语言、输入法、辅助功能、数据与隐私、账号创建、条款等页面都能继续。

因此本次案例的有效修复是：保留蓝牙排除规则，并把 vCPU 从 1 调到 2。

> 注意：这是针对本机 Ryzen 7 5800H + WHPX + runtime `c3f4008` 的实测结果。不同 Ryzen 型号、固件或运行时可能仍触发 #301 的 TSC 问题；2 vCPU 不是对所有 AMD 机器的普遍保证。

## 本次最终采用的 OpenCore 启动参数

调试时曾用 `-v debug=0x100 serial=3 -s` 等参数抓日志；最终正常启动使用干净参数：

```text
keepsyms=1 tlbto_us=0 vti=9
```

最终 OpenCore 镜像同时包含：

- `Kernel > Block`：排除 `com.apple.iokit.IOBluetoothFamily`；
- `Kernel > Add`：三个 Reims vGPU 客户机驱动；
- 上面的干净 `boot-args`。

## 可复用的诊断命令

在已经能进入桌面的系统里，可用以下命令确认当前 vCPU、驱动和 GPU：

```bash
sysctl -n hw.ncpu
system_profiler SPDisplaysDataType
kmutil showloaded | grep -E 'ai\.aneesiqbal\.(graft|RgfxGate|ReimsGraphics)'
```

宿主机侧不要只看 UI 是否转圈；同时检查 `qemu.log` 是否出现 `DeviceLost`、panic 或 GPU fault。没有这些错误时，更可能是客户机内部的等待，而不是宿主机 GPU 丢失。
