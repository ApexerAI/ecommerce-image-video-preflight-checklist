#!/usr/bin/env python3
"""Zero-dependency 8-bit non-interlaced PNG (color types 0, 2, 6) border whiteness and subject bounding-box checker (Python 3.10+ stdlib)."""
import argparse
import json
import math
import os
import struct
import sys
import zlib

MAX_FILE_BYTES = 30 * 1024 * 1024
MAX_DIMENSION = 16384
MAX_PIXELS = 25_000_000


def _paeth(a: int, b: int, c: int) -> int:
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    return b if pb <= pc else c


def _validate_params(
    white_threshold: int,
    fg_threshold: int,
    min_border_pure_ratio: float,
    min_fill_ratio: float,
    max_fill_ratio: float,
) -> None:
    if not (0 <= white_threshold <= 255):
        raise ValueError("white_threshold must be an integer in [0, 255]")
    if not (0 <= fg_threshold <= 255):
        raise ValueError("fg_threshold must be an integer in [0, 255]")
    for name, val in (
        ("min_border_pure_ratio", min_border_pure_ratio),
        ("min_fill_ratio", min_fill_ratio),
        ("max_fill_ratio", max_fill_ratio),
    ):
        if not math.isfinite(val) or not (0.0 <= val <= 1.0):
            raise ValueError(f"{name} must be finite and within [0.0, 1.0]")
    if min_fill_ratio > max_fill_ratio:
        raise ValueError("min_fill_ratio cannot exceed max_fill_ratio")


def audit_white_background(
    png_path: str,
    white_threshold: int = 255,
    fg_threshold: int = 248,
    min_border_pure_ratio: float = 0.98,
    min_fill_ratio: float = 0.80,
    max_fill_ratio: float = 0.96,
) -> dict:
    _validate_params(
        white_threshold,
        fg_threshold,
        min_border_pure_ratio,
        min_fill_ratio,
        max_fill_ratio,
    )
    with open(png_path, "rb") as f:
        data = f.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"File exceeds {MAX_FILE_BYTES} byte limit")
    if len(data) < 33 or data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("Not a valid PNG file")

    pos = 8
    chunk_idx = 0
    ihdr_seen = False
    iend_seen = False
    width = height = bit_depth = color_type = interlace = 0
    idat = bytearray()

    while pos + 12 <= len(data):
        length = struct.unpack(">I", data[pos : pos + 4])[0]
        ctype = data[pos + 4 : pos + 8]
        data_end = pos + 8 + length
        if data_end + 4 > len(data):
            raise ValueError("Truncated PNG chunk")
        chunk = data[pos + 8 : data_end]
        stored_crc = struct.unpack(">I", data[data_end : data_end + 4])[0]
        if (zlib.crc32(ctype + chunk) & 0xFFFFFFFF) != stored_crc:
            raise ValueError(f"CRC mismatch in PNG chunk {ctype.decode('latin1', errors='replace')}")
        pos = data_end + 4

        if ctype == b"IHDR":
            if chunk_idx != 0 or ihdr_seen or length != 13:
                raise ValueError("Misplaced, duplicate, or malformed IHDR chunk")
            width, height, bit_depth, color_type, comp_m, filt_m, interlace = (
                struct.unpack(">IIBBBBB", chunk)
            )
            if width <= 0 or height <= 0:
                raise ValueError("PNG dimensions must be positive")
            if width > MAX_DIMENSION or height > MAX_DIMENSION or width * height > MAX_PIXELS:
                raise ValueError("PNG dimensions exceed safe inspection limit")
            if comp_m != 0 or filt_m != 0:
                raise ValueError("Unsupported PNG compression or filter method")
            ihdr_seen = True
        elif ctype == b"tRNS":
            if not ihdr_seen:
                raise ValueError("PNG tRNS chunk appeared before IHDR")
            if color_type in (0, 2):
                raise ValueError("PNG tRNS transparency key on grayscale/RGB is unsupported; convert to RGBA or flatten")
        elif ctype == b"IDAT":
            if not ihdr_seen:
                raise ValueError("PNG IDAT chunk appeared before IHDR")
            if len(idat) + length > MAX_FILE_BYTES:
                raise ValueError("Compressed IDAT exceeds safe size limit")
            idat.extend(chunk)
        elif ctype == b"IEND":
            if length != 0:
                raise ValueError("Malformed non-empty IEND chunk")
            iend_seen = True
            break
        chunk_idx += 1

    if not ihdr_seen or not iend_seen or len(idat) == 0:
        raise ValueError("Incomplete PNG missing IHDR, IDAT, or IEND")
    if bit_depth != 8 or interlace != 0 or color_type not in (0, 2, 6):
        raise ValueError(
            f"Unsupported PNG format (bit_depth={bit_depth}, color_type={color_type}, interlace={interlace})"
        )

    bpp = {0: 1, 2: 3, 6: 4}[color_type]
    stride = width * bpp
    expected_raw = height * (1 + stride)
    decomp = zlib.decompressobj()
    raw = decomp.decompress(bytes(idat), expected_raw + 1)
    if len(raw) < expected_raw:
        raw += decomp.flush(expected_raw + 1 - len(raw))
    if len(raw) != expected_raw or not decomp.eof:
        raise ValueError("Invalid, truncated, or oversized PNG IDAT stream")

    prev_row = bytearray(stride)
    curr_row = bytearray(stride)
    border_total = 0
    pure_white_border = 0
    transparent_px = 0
    min_x, min_y, max_x, max_y = width, height, -1, -1
    rpos = 0

    for y in range(height):
        ftype = raw[rpos]
        rpos += 1
        for x in range(stride):
            v = raw[rpos + x]
            a = curr_row[x - bpp] if x >= bpp else 0
            b = prev_row[x] if y > 0 else 0
            c = prev_row[x - bpp] if (x >= bpp and y > 0) else 0
            if ftype == 0:
                curr_row[x] = v
            elif ftype == 1:
                curr_row[x] = (v + a) & 0xFF
            elif ftype == 2:
                curr_row[x] = (v + b) & 0xFF
            elif ftype == 3:
                curr_row[x] = (v + ((a + b) >> 1)) & 0xFF
            elif ftype == 4:
                curr_row[x] = (v + _paeth(a, b, c)) & 0xFF
            else:
                raise ValueError(f"Unknown PNG filter {ftype}")
        rpos += stride

        is_top_or_bottom = y == 0 or y == height - 1
        for px in range(width):
            off = px * bpp
            if bpp == 1:
                r = g = b = curr_row[off]
                alpha = 255
            elif bpp == 3:
                r, g, b = curr_row[off], curr_row[off + 1], curr_row[off + 2]
                alpha = 255
            else:
                r, g, b, alpha = (
                    curr_row[off],
                    curr_row[off + 1],
                    curr_row[off + 2],
                    curr_row[off + 3],
                )

            if is_top_or_bottom or px == 0 or (width > 1 and px == width - 1):
                border_total += 1
                if (
                    alpha == 255
                    and r >= white_threshold
                    and g >= white_threshold
                    and b >= white_threshold
                ):
                    pure_white_border += 1

            if alpha < 255:
                transparent_px += 1
            if alpha > 10 and (
                r < fg_threshold or g < fg_threshold or b < fg_threshold
            ):
                if px < min_x:
                    min_x = px
                if y < min_y:
                    min_y = y
                if px > max_x:
                    max_x = px
                if y > max_y:
                    max_y = y

        prev_row, curr_row = curr_row, prev_row

    border_pure_ratio = pure_white_border / max(1, border_total)
    if max_x < min_x:
        bbox_w = bbox_h = 0
        longest_fill = 0.0
    else:
        bbox_w = max_x - min_x + 1
        bbox_h = max_y - min_y + 1
        longest_fill = max(bbox_w / width, bbox_h / height)

    issues = []
    if border_pure_ratio < min_border_pure_ratio:
        issues.append(
            "BORDER_NOT_PURE_WHITE_RGB255"
            if white_threshold == 255
            else "BORDER_BELOW_WHITE_THRESHOLD"
        )
    if transparent_px > 0:
        issues.append("HAS_TRANSPARENT_ALPHA_PIXELS")
    if longest_fill < min_fill_ratio:
        issues.append("SUBJECT_FILL_BELOW_TARGET")
    elif longest_fill > max_fill_ratio:
        issues.append("SUBJECT_TOO_CLOSE_TO_FRAME_EDGE")

    return {
        "file": os.path.basename(png_path),
        "status": "ok",
        "width": width,
        "height": height,
        "white_threshold": white_threshold,
        "border_pixels_checked": border_total,
        "border_pure_white_ratio": round(border_pure_ratio, 4),
        "subject_bbox": [min_x, min_y, bbox_w, bbox_h] if max_x >= min_x else None,
        "longest_side_fill_ratio": round(longest_fill, 4),
        "transparent_pixels": transparent_px,
        "passed": len(issues) == 0,
        "issues": issues,
    }


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(
        description="Zero-dependency 8-bit non-interlaced PNG (color types 0, 2, 6) border whiteness & subject bounding-box checker."
    )
    ap.add_argument("png_file", help="Path to 8-bit non-interlaced PNG (color type 0, 2, or 6)")
    ap.add_argument("--white-threshold", type=int, default=255)
    ap.add_argument("--min-fill", type=float, default=0.80)
    ap.add_argument("--max-fill", type=float, default=0.96)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        res = audit_white_background(
            args.png_file,
            white_threshold=args.white_threshold,
            min_fill_ratio=args.min_fill,
            max_fill_ratio=args.max_fill,
        )
    except OSError:
        err = {
            "file": os.path.basename(args.png_file),
            "status": "error",
            "error_code": "UNABLE_TO_READ_FILE",
            "detail": "Unable to read input file",
        }
        print(json.dumps(err, ensure_ascii=True, indent=2))
        return 3
    except (ValueError, struct.error, zlib.error) as exc:
        err = {
            "file": os.path.basename(args.png_file),
            "status": "error",
            "error_code": "INVALID_OR_UNSUPPORTED_PNG",
            "detail": str(exc)[:200],
        }
        print(json.dumps(err, ensure_ascii=True, indent=2))
        return 3

    print(
        json.dumps(res, ensure_ascii=True, indent=2)
        if args.json
        else f"{'PASS' if res['passed'] else 'FAIL'} | {res['width']}x{res['height']} | border={res['border_pure_white_ratio']} | fill={res['longest_side_fill_ratio']} | issues={res['issues']}"
    )
    return 0 if res["passed"] else 1


if __name__ == "__main__":
    sys.exit(main())
