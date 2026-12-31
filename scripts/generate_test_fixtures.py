#!/usr/bin/env python3
"""Zero-dependency generator for two synthetic 120x120 PNGs and one minimal 1x1 synthetic grayscale JPEG (Python 3.10+ stdlib)."""
import argparse
import os
import struct
import sys
import zlib


class FixtureExistsError(Exception):
    """Raised when one or more target fixture basenames already exist without --force."""


def _png_chunk(ctype: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + ctype
        + payload
        + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)
    )


def write_synthetic_png(
    path: str,
    width: int,
    height: int,
    bg_rgb: tuple[int, int, int],
    fg_rect: tuple[int, int, int, int],
    fg_rgb: tuple[int, int, int],
) -> None:
    raw = bytearray()
    x0, y0, x1, y1 = fg_rect
    for y in range(height):
        raw.append(1)
        prev = [0, 0, 0]
        for x in range(width):
            col = fg_rgb if (x0 <= x <= x1 and y0 <= y <= y1) else bg_rgb
            for c in range(3):
                raw.append((col[c] - prev[c]) & 0xFF)
            prev = list(col)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + _png_chunk(b"sRGB", b"\x00")
        + _png_chunk(b"IDAT", zlib.compress(bytes(raw)))
        + _png_chunk(b"IEND", b"")
    )
    with open(path, "wb") as f:
        f.write(data)


def write_synthetic_jpeg_fixture(path: str) -> None:
    """Write a minimal 1x1 baseline grayscale synthetic JPEG with 56-byte EXIF TIFF, XMP, and ICC hint (no photo or real GPS coordinates)."""
    tiff = (
        b"MM"
        + struct.pack(">HI", 42, 8)
        + struct.pack(">H", 2)
        + struct.pack(">HHIHH", 0x0112, 3, 1, 6, 0)
        + struct.pack(">HHII", 0x8825, 4, 1, 38)
        + struct.pack(">I", 0)
        + struct.pack(">H", 1)
        + struct.pack(">HHIBBBB", 0x0000, 1, 4, 2, 3, 0, 0)
        + struct.pack(">I", 0)
    )
    app1_exif = b"Exif\x00\x00" + tiff
    app1_xmp = (
        b"http://ns.adobe.com/xap/1.0/\x00"
        b'<x:xmpmeta xmlns:x="adobe:ns:meta/">'
        b'<rdf:RDF xmlns:rdf="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
        b'<rdf:Description xmlns:dc="http://purl.org/dc/elements/1.1/">'
        b"<dc:subject><rdf:Bag><rdf:li>contains-synthetic-performer</rdf:li></rdf:Bag></dc:subject>"
        b"</rdf:Description></rdf:RDF></x:xmpmeta>"
    )
    app2_icc = b"ICC_PROFILE\x00\x01\x01Display P3 Profile"
    dqt = b"\xff\xdb" + struct.pack(">HB", 67, 0) + (b"\x01" * 64)
    sof0 = b"\xff\xc0" + struct.pack(">HBHHBBBB", 11, 8, 1, 1, 1, 1, 0x11, 0)
    dht_body = (
        b"\x00\x01" + (b"\x00" * 15) + b"\x00"
        + b"\x10\x01" + (b"\x00" * 15) + b"\x00"
    )
    dht = b"\xff\xc4" + struct.pack(">H", len(dht_body) + 2) + dht_body
    sos = b"\xff\xda" + struct.pack(">HBBBBBB", 8, 1, 1, 0x00, 0, 63, 0)
    scan_data = b"\x3f"
    payload = (
        b"\xff\xd8"
        + b"\xff\xe1" + struct.pack(">H", len(app1_exif) + 2) + app1_exif
        + b"\xff\xe1" + struct.pack(">H", len(app1_xmp) + 2) + app1_xmp
        + b"\xff\xe2" + struct.pack(">H", len(app2_icc) + 2) + app2_icc
        + dqt
        + sof0
        + dht
        + sos
        + scan_data
        + b"\xff\xd9"
    )
    with open(path, "wb") as f:
        f.write(payload)


def generate_all(out_dir: str, force: bool = False) -> list[str]:
    os.makedirs(out_dir, exist_ok=True)
    targets = [
        os.path.join(out_dir, "pass_whitebg.png"),
        os.path.join(out_dir, "fail_offwhite_small.png"),
        os.path.join(out_dir, "warn_p3_gps_xmp.jpg"),
    ]
    if not force:
        existing = [os.path.basename(p) for p in targets if os.path.lexists(p)]
        if existing:
            raise FixtureExistsError(
                f"Refusing to overwrite existing fixtures without --force: {', '.join(existing)}"
            )
    write_synthetic_png(targets[0], 120, 120, (255, 255, 255), (9, 9, 110, 110), (35, 70, 110))
    write_synthetic_png(targets[1], 120, 120, (250, 250, 250), (35, 35, 84, 84), (35, 70, 110))
    write_synthetic_jpeg_fixture(targets[2])
    return targets


def main() -> int:
    ap = argparse.ArgumentParser(
        description="Generate two synthetic PNG fixtures and one minimal 1x1 synthetic grayscale JPEG."
    )
    ap.add_argument("--out", default="fixtures", help="Output directory")
    ap.add_argument("--force", action="store_true", help="Overwrite existing fixture files")
    args = ap.parse_args()
    try:
        paths = generate_all(args.out, force=args.force)
    except FixtureExistsError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 3
    except OSError:
        print("ERROR: Unable to create output directory or write fixture files", file=sys.stderr)
        return 3
    for path in paths:
        print(f"CREATED: {os.path.basename(path)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
