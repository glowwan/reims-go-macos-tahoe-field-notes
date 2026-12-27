#!/usr/bin/env python3
"""Create the sanitized screenshots published in this repository.

The raw screenshots are NOT distributed. They contain a macOS shell prompt with
the local account/hostname and a desktop weather widget with a city. This tool
keeps only terminal output crops that exclude every prompt line, and applies
an irreversible Gaussian blur to the desktop's Terminal window and weather
widget before saving the public desktop proof.

Usage:
    python redact_screenshots.py --raw-dir /path/to/private/raw --out-dir ../assets

Expected raw files (2320x1456 screenshots from the same VM session):
    gpu-spdisplays.png
    gpu-fixed-spdisplays.png
    gpu-fixed-kextstat.png
    gpu-fixed-term.png

Requires Pillow. Review every generated image before publishing.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageFilter


def save_output_crop(raw_dir: Path, out_dir: Path, source: str, box: tuple[int, int, int, int], target: str) -> None:
    """Save a terminal-output-only crop. Boxes deliberately exclude prompt lines."""
    image = Image.open(raw_dir / source).convert("RGB")
    cropped = image.crop(box)
    destination = out_dir / target
    cropped.save(destination, optimize=True)
    print(f"{target}: {cropped.width}x{cropped.height}, {destination.stat().st_size} bytes")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw-dir", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    args = parser.parse_args()
    raw = args.raw_dir.resolve()
    out = args.out_dir.resolve()
    out.mkdir(parents=True, exist_ok=True)

    # These y ranges stop after "Vendor ID: 0x1234" and start below the command
    # prompt, so the local username and hostname never enter the public image.
    save_output_crop(raw, out, "gpu-spdisplays.png", (850, 136, 1710, 405), "01-before-gpu-generic.png")
    save_output_crop(raw, out, "gpu-fixed-spdisplays.png", (850, 120, 1710, 418), "02-after-gpu-metal.png")

    # Only the kmutil output block; excludes both the command prompt above it
    # and the final shell prompt below it.
    save_output_crop(raw, out, "gpu-fixed-kextstat.png", (850, 418, 1710, 538), "03-after-kexts-loaded.png")

    # Desktop proof. Gaussian blur is destructive: the text/location cannot be
    # recovered from the published pixels. The raw file remains local only.
    desktop = Image.open(raw / "gpu-fixed-term.png").convert("RGB")
    for box, radius in [((840, 62, 1725, 565), 32), ((185, 60, 375, 235), 32)]:
        blurred = desktop.crop(box).filter(ImageFilter.GaussianBlur(radius=radius))
        desktop.paste(blurred, box)
    target = out / "04-desktop-after-fix.png"
    desktop.save(target, optimize=True)
    print(f"04-desktop-after-fix.png: {desktop.width}x{desktop.height}, {target.stat().st_size} bytes")
    print("Done. Open every generated file and check for residual private information before publishing.")


if __name__ == "__main__":
    main()
