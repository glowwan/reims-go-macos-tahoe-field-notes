# 05 · 系统更新、运行时升级与备份

## 当时系统提示的是什么

最终系统是 macOS Tahoe 26.7.5（25G450）。在「系统设置 → 软件更新」中：

- 已安装：macOS Tahoe 26.7.5；
- 可更新：Safari 浏览器 27.3.1，约 260.8 MB；
- 自动更新一项显示为「安全性更新」；
- 当时没有出现更高版本的 macOS。

因此当时可点的更新只是 Safari，不是新的 macOS 内核或固件。

## 普通 macOS 更新会覆盖什么

我们的修复分布在三个不同的位置：

| 内容 | 位置 | 普通 macOS 更新的影响 |
| --- | --- | --- |
| `Graft` / `ReimsGraphics` / `RgfxGate` 注入驱动 | `opencore.qcow2` 的 `EFI/OC/Kexts` 与 `Kernel > Add` | 更新 macOS 通常不改这块独立虚拟 NVMe 盘 |
| 蓝牙排除规则、boot-args | `opencore.qcow2` 的 `EFI/OC/config.plist` | 通常不被 macOS 更新覆盖 |
| 2 vCPU、vGPU、网络、内存配置 | `vm.toml` | 不被客户机系统更新修改 |
| 账号、偏好设置、文件 | macOS 数据卷 | 正常保留 |

所以普通 macOS 更新不会像“重装系统”一样直接把整个调试成果清空。

## 但仍然有风险

### 1. 新内核可能不兼容旧客户机 kext

Reims vGPU 的客户机驱动是注入到 macOS 内核集合中的。Graft 会在运行时核对父类大小、vtable 与符号；不匹配时会拒绝绑定。结果通常是系统仍能启动，但退回通用显示，表现为：

- 壁纸变白或变灰；
- 透明、模糊失效；
- `VRAM 13 MB`、`No Kext Loaded`；
- 三个 Reims kext 未加载。

升级前最好等待对应 Reims 运行时确认支持新 macOS 构建，或者至少准备好回滚。

### 2. 重建 OpenCore 会丢掉手工修改

`reims-ctl update-opencore` 的帮助明确说：

> Whatever else was changed in the old image is not carried over.

也就是说，更新运行时后重新生成镜像会得到正确的 GPU 驱动，但不会保留：

- 手工加入的 `IOBluetoothFamily` 排除规则；
- 自定义 `boot-args`；
- 其他手工加入的 kext 或 NVRAM 设置。

更新运行时后必须重新应用这些内容，或者先恢复我们保存的修复版 OpenCore，再确认驱动版本是否匹配。

### 3. 不要把 macOS 26 升到 macOS 27

macOS 26 Tahoe 是最后一个支持 Intel Mac 的大版本，macOS 27 只支持 Apple Silicon。Reims-Go 为这台 x86 VM 生成的 OpenCore 也明确标注支持到 macOS 26。  
因此这里的“最高版本”应理解为**最新的 macOS 26.x Tahoe 维护版本**，不是 macOS 27。

### 4. 自动更新建议改为手动

如果希望完全手动控制，可在「软件更新 → 自动更新」中关闭自动安装，或改为仅通知。特别是当新版 macOS 需要新版 Reims kext 时，先升级系统可能让 GPU 暂时退回软件渲染。

## 推荐的升级前检查表

1. 关闭虚拟机内应用，正常停止 VM。
2. 备份整个虚拟机目录；至少备份：
   - `disk.qcow2`
   - `opencore.qcow2`
   - `OVMF_VARS.fd`
   - `vm.toml`
3. 单独保留最终修复版 OpenCore。本次本机备份名为 `opencore.gpu-kexts-bt-fix.qcow2`，没有上传。
4. 记录当前结果：

```bash
sw_vers
system_profiler SPDisplaysDataType
kmutil showloaded | grep -E 'ai\.aneesiqbal\.(graft|RgfxGate|ReimsGraphics)'
```

5. 更新后再次检查 VRAM 是否仍为约 7.8 GB、Metal 是否仍为 Metal 3、三个 kext 是否全部加载。
6. 若 GPU 退回 13 MB：先恢复备份；如确认运行时已支持新系统，再考虑 `update-opencore` 并重新应用蓝牙规则。

## 回滚优先级

1. **保留原磁盘 + 恢复旧 OpenCore**：最安全，系统回到更新前。
2. **保留新系统 + 更新运行时/重建 OpenCore**：可能解决新内核兼容，但必须重新加入手工修改。
3. **不要只运行 `update-opencore` 后直接启动而忘记蓝牙规则**：可能重新出现 `bluetoothd` 循环。

## 本次结论

- Safari 更新风险低，不会碰 OpenCore 或虚拟 GPU 驱动。
- 以后若出现 macOS 26.x 更新，先备份再手动升级；升级后检查 Metal 与 kext。
- 永远不要在这台 x86 `iMac20,1` 虚拟机上尝试 macOS 27。
