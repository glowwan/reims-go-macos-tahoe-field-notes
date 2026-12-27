<#
.SYNOPSIS
  Rebuild a Reims-Go VM's OpenCore image for Reims vGPU, then remind the operator
  to re-apply manual changes that update-opencore does not preserve.

.EXAMPLE
  .\update-opencore-workflow.ps1 -ReimsCtl 'C:\path\to\reims-ctl.exe' -VmName 'macos-tahoe'

NOTES
  - The VM must be stopped.
  - Back up the whole VM directory first, especially disk.qcow2 and opencore.qcow2.
  - This script intentionally does not rewrite config.plist automatically.
    Re-apply your own Kernel > Block, boot-args and other custom edits with a
    reviewed config editor or a dedicated script, then verify the resulting image.
#>
param(
    [Parameter(Mandatory = $true)][string]$ReimsCtl,
    [Parameter(Mandatory = $true)][string]$VmName
)

$ErrorActionPreference = 'Stop'

Write-Host 'Step 1: stop the VM before touching its OpenCore image.'
& $ReimsCtl stop $VmName

Write-Host 'Step 2: back up the VM directory now (not automated by this snippet).'
Write-Host '        Keep disk.qcow2, opencore.qcow2, OVMF_VARS.fd and vm.toml.'
Read-Host 'Press Enter only after the backup is complete' | Out-Null

Write-Host 'Step 3: rebuild OpenCore with the installed runtime''s GPU drivers.'
& $ReimsCtl update-opencore $VmName

Write-Host 'Step 4: re-apply manual changes that update-opencore does not carry over:'
Write-Host '        - Kernel > Block: com.apple.iokit.IOBluetoothFamily, Strategy=Exclude'
Write-Host '        - NVRAM boot-args used by this build: keepsyms=1 tlbto_us=0 vti=9'
Write-Host '        - any other custom kexts / NVRAM / boot-args you rely on'
Read-Host 'Press Enter only after verifying the rebuilt config.plist' | Out-Null

Write-Host 'Step 5: start and verify GPU / Metal and loaded Reims kexts in macOS.'
& $ReimsCtl start $VmName
