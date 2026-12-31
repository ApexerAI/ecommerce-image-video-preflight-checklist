#!/usr/bin/env python3
"""Zero-dependency FFmpeg safe-zone overlay & crop-retention CLI generator for e-commerce product videos (Python 3.10+ stdlib)."""
import argparse
import json
import os
import shlex
import sys

MAX_DIMENSION = 16384

PRESETS = {
    "tiktok_shop_9x16": {
        "width": 1080,
        "height": 1920,
        "top_px": 150,
        "bottom_px": 420,
        "right_px": 140,
        "left_px": 40,
        "note": "Reference 9:16 vertical commerce overlay margins; verify against current channel UI before publishing.",
    },
    "shopee_video_9x16": {
        "width": 1080,
        "height": 1920,
        "top_px": 160,
        "bottom_px": 390,
        "right_px": 130,
        "left_px": 40,
        "note": "Reference 9:16 vertical feed overlay margins; avoid placing specs near bottom action bar.",
    },
    "reels_shorts_9x16": {
        "width": 1080,
        "height": 1920,
        "top_px": 180,
        "bottom_px": 380,
        "right_px": 135,
        "left_px": 40,
        "note": "Reference 9:16 cross-platform short video safe area margins.",
    },
    "amazon_video_16x9": {
        "width": 1920,
        "height": 1080,
        "top_px": 60,
        "bottom_px": 140,
        "right_px": 60,
        "left_px": 60,
        "note": "Reference 16:9 product detail video margins; keep lower 140px clear of scrubber controls.",
    },
}


def build_safezone_plan(
    preset_key: str,
    input_path: str,
    output_path: str,
    src_width: int = 1920,
    src_height: int = 1080,
    overwrite: bool = False,
) -> dict:
    if src_width <= 0 or src_height <= 0 or src_width > MAX_DIMENSION or src_height > MAX_DIMENSION:
        raise ValueError("src_width and src_height must be integers in [1, 16384]")
    if preset_key == "taobao_detail":
        return {
            "preset": preset_key,
            "status": "ok",
            "supported_9x16": False,
            "warning": "Static workflow reminder: verify current Seller Center detail-page video slot rules (typically 1:1, 3:4, or 16:9 rather than 9:16).",
            "shell_dialect": None,
            "ffmpeg_args": None,
            "ffmpeg_command": None,
        }
    if preset_key not in PRESETS:
        raise ValueError(f"Unknown preset: {preset_key}")
    if os.path.normpath(input_path) == os.path.normpath(output_path):
        raise ValueError("input_path and output_path must be distinct normalized paths for command generation")

    p = PRESETS[preset_key]
    tw, th = p["width"], p["height"]
    src_ar = src_width / src_height
    tgt_ar = tw / th

    if src_ar > tgt_ar:
        kept_width_ratio = tgt_ar / src_ar
        kept_height_ratio = 1.0
    else:
        kept_width_ratio = 1.0
        kept_height_ratio = src_ar / tgt_ar
    area_retention_pct = round(kept_width_ratio * kept_height_ratio * 100.0, 2)

    sx, sy = p["left_px"], p["top_px"]
    sw = tw - p["left_px"] - p["right_px"]
    sh = th - p["top_px"] - p["bottom_px"]

    vf_parts = [
        f"scale={tw}:{th}:force_original_aspect_ratio=increase",
        f"crop={tw}:{th}",
        f"drawbox=x=0:y=0:w={tw}:h={p['top_px']}:color=red@0.28:t=fill",
        f"drawbox=x=0:y={th - p['bottom_px']}:w={tw}:h={p['bottom_px']}:color=red@0.28:t=fill",
        f"drawbox=x=0:y={p['top_px']}:w={p['left_px']}:h={sh}:color=orange@0.28:t=fill",
        f"drawbox=x={tw - p['right_px']}:y={p['top_px']}:w={p['right_px']}:h={sh}:color=orange@0.28:t=fill",
        f"drawbox=x={sx}:y={sy}:w={sw}:h={sh}:color=lime@0.85:t=4",
    ]
    vf = ",".join(vf_parts)
    ffmpeg_args = [
        "ffmpeg",
        "-y" if overwrite else "-n",
        "-i",
        input_path,
        "-vf",
        vf,
        "-c:v",
        "libx264",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-c:a",
        "copy",
        output_path,
    ]
    cmd = " ".join(shlex.quote(arg) for arg in ffmpeg_args)
    return {
        "preset": preset_key,
        "status": "ok",
        "target_resolution": f"{tw}x{th}",
        "source_resolution": f"{src_width}x{src_height}",
        "center_crop_area_retention_pct": area_retention_pct,
        "safe_box_px": {"x": sx, "y": sy, "w": sw, "h": sh},
        "note": p["note"],
        "shell_dialect": "posix",
        "ffmpeg_args": ffmpeg_args,
        "ffmpeg_command": cmd,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(
        description="Generate suggested POSIX FFmpeg safe-zone overlay preview commands."
    )
    ap.add_argument(
        "--preset",
        required=True,
        choices=list(PRESETS.keys()) + ["taobao_detail"],
    )
    ap.add_argument("--input", default="input.mp4")
    ap.add_argument("--output", default="safezone_preview.mp4")
    ap.add_argument("--src-width", type=int, default=1920)
    ap.add_argument("--src-height", type=int, default=1080)
    ap.add_argument("--overwrite", action="store_true", help="Emit ffmpeg -y instead of default no-clobber -n")
    args = ap.parse_args()
    try:
        plan = build_safezone_plan(
            args.preset,
            args.input,
            args.output,
            args.src_width,
            args.src_height,
            overwrite=args.overwrite,
        )
    except ValueError as exc:
        err = {
            "preset": args.preset,
            "status": "error",
            "error_code": "INVALID_SAFEZONE_ARGUMENTS",
            "detail": str(exc)[:200],
        }
        print(json.dumps(err, ensure_ascii=True, indent=2))
        return 3

    print(json.dumps(plan, ensure_ascii=True, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
