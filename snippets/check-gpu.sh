#!/bin/bash
# Read-only macOS guest diagnostics for Reims vGPU / Metal.
# Usage: bash check-gpu.sh
set -u

echo "== macOS =="
sw_vers

echo
echo "== CPU count =="
sysctl -n hw.ncpu

echo
echo "== GPU / Metal =="
system_profiler SPDisplaysDataType

echo
echo "== Reims kernel extensions =="
# On recent macOS, kmutil replaces the older kextstat command.
kmutil showloaded 2>/dev/null \
  | grep -E 'ai\.aneesiqbal\.(graft|RgfxGate|ReimsGraphics)' \
  || echo "No Reims kexts found."

echo
echo "Expected healthy signs:"
echo "  - VRAM around 7.8 GB on an 8 GB laptop GPU"
echo "  - Metal Support: Metal 3"
echo "  - graft, RgfxGate and ReimsGraphics loaded"
echo "If VRAM is 13 MB and Kernel Extension Info says No Kext Loaded,"
echo "the Reims guest drivers were not injected. See docs/03-reims-vgpu-metal.md."
