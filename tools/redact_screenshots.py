#!/usr/bin/env python3
"""Create the single sanitized system-information screenshot used by this repo.

The raw screenshot is NOT distributed. It contains:
  * the OpenCore-generated hardware serial in three places;
  * Hardware UUID and Provisioning UDID;
  * the local account name in System Information's bottom path bar;
  * the weather widget's city.

This tool covers every sensitive value with an opaque, background-coloured
placeholder, and applies an irreversible Gaussian blur to the weather widget.
It never writes the raw input into the output directory.

Usage:
    python redact_screenshots.py --raw /private/path/raw-system-info.png --out ../assets/system-info-final.png

Requires Pillow and a TrueType font (Segoe UI on Windows, DejaVu Sans fallback).
Review the result at full resolution before publishing.
"""
from __future__ import annotations

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont


def load_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = [
        Path(r"C:\Windows\Fonts\segoeui.ttf"),
        Path("/System/Library/Fonts/Supplemental/Arial.ttf"),
        Path("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"),
    ]
    for candidate in candidates:
        if candidate.exists():
            return ImageFont.truetype(str(candidate), size=size)
    return ImageFont.load_default()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--raw", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    args = parser.parse_args()

    image = Image.open(args.raw).convert("RGB")
    if image.size != (2312, 1452):
        raise SystemExit(f"Expected the 2312x1452 source screenshot, got {image.size}")

    draw = ImageDraw.Draw(image)
    placeholder_color = (108, 108, 108)
    font15 = load_font(15)
    font13 = load_font(13)

    # 1) System Information -> Hardware Overview.
    #    Values only: serial, Hardware UUID, Provisioning UDID. Labels stay visible.
    #    The information pane background is pure white.
    draw.rectangle((686, 238, 946, 278), fill=(255, 255, 255))
    for y in (237, 250, 263):
        draw.text((690, y), "[REDACTED]", font=font15, fill=placeholder_color)

    # 2) System Settings -> About -> serial number row (light gray row background).
    draw.rounded_rectangle((1248, 727, 1366, 749), radius=4, fill=(247, 247, 247))
    draw.text((1256, 729), "[REDACTED]", font=font15, fill=placeholder_color)

    # 3) About This Mac popover -> serial number row (pale cyan popover background).
    draw.rounded_rectangle((1353, 452, 1448, 471), radius=4, fill=(235, 249, 255))
    draw.text((1358, 453), "[REDACTED]", font=font13, fill=placeholder_color)

    # 4) System Information bottom path bar -> local account name.
    #    Keep the generic monitor icon; replace the account/path text opaquely.
    draw.rectangle((571, 1306, 659, 1334), fill=(252, 252, 252))
    draw.text((575, 1308), "[REDACTED]", font=font15, fill=placeholder_color)

    # 5) Weather widget -> city and conditions. Destructive blur; the region is
    #    wholly outside the System Information window (which starts to its right).
    weather_box = (180, 30, 334, 245)
    blurred = image.crop(weather_box).filter(ImageFilter.GaussianBlur(radius=32))
    image.paste(blurred, weather_box)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    image.save(args.out, optimize=True)
    print(f"Wrote {args.out} ({image.width}x{image.height}, {args.out.stat().st_size} bytes)")
    print("Review at full resolution; verify no serial, UUID, account name, or city remains.")


if __name__ == "__main__":
    main()
