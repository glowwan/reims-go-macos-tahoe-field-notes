# 可复用片段

这些文件是从本次实装和排障中整理的脱敏示例，不是 Reims-Go 或 reims-vgpu 的官方发布物。

| 文件 | 用途 |
| --- | --- |
| [`check-gpu.sh`](check-gpu.sh) | 在 macOS 客户机中只读检查 vCPU、GPU、Metal 与三个 Reims kext |
| [`opencore-bluetooth-block.xml`](opencore-bluetooth-block.xml) | 要加入 OpenCore `Kernel > Block` 数组的单个规则 |
| [`update-opencore-workflow.ps1`](update-opencore-workflow.ps1) | 提醒先备份、重建 OpenCore、重新应用手工修改的宿主工作流 |

## 注意

- `update-opencore` 不会保留旧镜像中手工加入的蓝牙规则、boot-args 或其他自定义项。
- 不要直接拿 XML 片段替换整个 `config.plist`；它只是 `Kernel > Block` 数组里的一项。
- 修改前备份整个 VM 目录。不要在正在运行的 VM 上编辑 `opencore.qcow2`。
- 不同 macOS、OpenCore 或运行时版本可能需要不同的 `MinKernel` / `MaxKernel` 和驱动构建，本仓库只记录本机实测配置。
