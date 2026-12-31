#!/usr/bin/env python3
"""Zero-dependency read-only container-structure and metadata-hint inspector for JPEG and PNG (Python 3.10+ stdlib)."""
import argparse
import json
import os
import struct
import sys
import zlib

MAX_FILE_BYTES = 50 * 1024 * 1024
_JPEG_MULTI_SCAN_MARKERS = {
    0xC4, 0xDB, 0xDD, 0xDA, 0xFE,
    0xE0, 0xE1, 0xE2, 0xE3, 0xE4, 0xE5, 0xE6, 0xE7,
    0xE8, 0xE9, 0xEA, 0xEB, 0xEC, 0xED, 0xEE, 0xEF,
}
_PNG_VALID_BIT_DEPTHS = {
    0: (1, 2, 4, 8, 16),
    2: (8, 16),
    3: (1, 2, 4, 8),
    4: (8, 16),
    6: (8, 16),
}


def _detect_icc_name(blob: bytes) -> str:
    low = blob.lower()
    if b"display p3" in low:
        return "Display P3 (wide-gamut risk)"
    if b"dci-p3" in low:
        return "DCI-P3 (wide-gamut risk)"
    if b"adobe rgb" in low:
        return "Adobe RGB (wide-gamut risk)"
    if b"cmyk" in low:
        return "CMYK (web/marketplace color shift risk)"
    if b"srgb" in low:
        return "sRGB"
    return "Embedded ICC (inspect manually)"


def _parse_tiff_exif(tiff: bytes) -> tuple[int | None, bool]:
    if len(tiff) < 8:
        raise ValueError("Truncated EXIF TIFF header")
    bo = tiff[:2]
    if bo == b"II":
        endian = "<"
    elif bo == b"MM":
        endian = ">"
    else:
        raise ValueError("Invalid EXIF TIFF byte-order mark")
    magic = struct.unpack(endian + "H", tiff[2:4])[0]
    if magic != 42:
        raise ValueError("Invalid EXIF TIFF magic number")
    ifd0 = struct.unpack(endian + "I", tiff[4:8])[0]
    if ifd0 < 8 or ifd0 + 2 > len(tiff):
        raise ValueError("Invalid or truncated EXIF IFD0 offset")
    count = struct.unpack(endian + "H", tiff[ifd0 : ifd0 + 2])[0]
    end = ifd0 + 2 + count * 12
    if end + 4 > len(tiff):
        raise ValueError("Truncated EXIF IFD0 entry table or missing next-IFD pointer")

    orientation = None
    orientation_seen = False
    has_gps = False
    gps_seen = False
    for i in range(count):
        ep = ifd0 + 2 + i * 12
        tag, ftype, cnt = struct.unpack(endian + "HHI", tiff[ep : ep + 8])
        if tag == 0x0112:
            if orientation_seen:
                raise ValueError("Duplicate EXIF Orientation tag in IFD0")
            if ftype != 3 or cnt != 1:
                raise ValueError("Malformed EXIF Orientation tag type or count")
            val = struct.unpack(endian + "H", tiff[ep + 8 : ep + 10])[0]
            if not (1 <= val <= 8):
                raise ValueError("Invalid EXIF Orientation value (expected 1..8)")
            orientation = val
            orientation_seen = True
        elif tag == 0x8825:
            if gps_seen:
                raise ValueError("Duplicate EXIF GPS pointer tag in IFD0")
            if ftype != 4 or cnt != 1:
                raise ValueError("Malformed EXIF GPS pointer tag type or count")
            gps_off = struct.unpack(endian + "I", tiff[ep + 8 : ep + 12])[0]
            if gps_off < 8 or gps_off + 2 > len(tiff):
                raise ValueError("Invalid or out-of-bounds EXIF GPS sub-IFD offset")
            gps_count = struct.unpack(endian + "H", tiff[gps_off : gps_off + 2])[0]
            gps_end = gps_off + 2 + gps_count * 12
            if gps_end + 4 > len(tiff):
                raise ValueError("Truncated EXIF GPS sub-IFD directory or missing next-IFD pointer")
            if gps_off < end + 4 and ifd0 < gps_end + 4:
                raise ValueError("EXIF GPS sub-IFD overlaps IFD0 directory")
            has_gps = True
            gps_seen = True
    return orientation, has_gps


def _parse_png_xmp_itxt(chunk: bytes) -> tuple[bool, bool]:
    prefix = b"XML:com.adobe.xmp\x00"
    rest = chunk[len(prefix) :]
    if len(rest) < 4:
        raise ValueError("Truncated PNG iTXt XMP header")
    comp_flag = rest[0]
    comp_method = rest[1]
    if comp_flag not in (0, 1):
        raise ValueError("Invalid PNG iTXt compression flag")
    if comp_method != 0:
        raise ValueError("Invalid PNG iTXt compression method")
    nul1 = rest.find(b"\x00", 2)
    if nul1 == -1:
        raise ValueError("Malformed PNG iTXt missing language tag terminator")
    nul2 = rest.find(b"\x00", nul1 + 1)
    if nul2 == -1:
        raise ValueError("Malformed PNG iTXt missing translated keyword terminator")
    body = rest[nul2 + 1 :]
    if comp_flag == 1:
        if (
            len(body) < 8
            or (body[0] & 0x0F) != 8
            or (body[0] >> 4) > 7
            or (((body[0] << 8) | body[1]) % 31) != 0
        ):
            raise ValueError("Malformed or empty compressed PNG iTXt XMP payload")
        return True, False
    return False, (b"contains-synthetic-performer" in body.lower())


def inspect_media_file(path: str) -> dict:
    with open(path, "rb") as f:
        data = f.read(MAX_FILE_BYTES + 1)
    if len(data) > MAX_FILE_BYTES:
        raise ValueError(f"File exceeds {MAX_FILE_BYTES} byte limit")
    if not data:
        raise ValueError("Empty input file")

    res = {
        "file": os.path.basename(path),
        "status": "ok",
        "format": "UNKNOWN",
        "exif_orientation": None,
        "has_gps_pii_tag": False,
        "icc_profile": "None / Unlabeled",
        "has_xmp_segment": False,
        "xmp_synthetic_performer_tag": False,
        "xmp_compressed_unparsed": False,
        "warnings": [],
    }

    if len(data) >= 4 and data[:2] == b"\xff\xd8":
        res["format"] = "JPEG"
        res["jpeg_has_image_frame"] = False
        off = 2
        icc_chunks = bytearray()
        saw_sof = False
        sof_component_ids: set[int] = set()
        saw_sos = False
        saw_eoi = False

        while off < len(data):
            if data[off] != 0xFF:
                raise ValueError("Malformed JPEG marker alignment")
            while off < len(data) and data[off] == 0xFF:
                off += 1
            if off >= len(data):
                raise ValueError("Truncated JPEG marker")
            marker = data[off]
            off += 1

            if marker == 0xD9:
                if not (saw_sof and saw_sos):
                    raise ValueError("JPEG ended without valid image frame (SOF + SOS)")
                saw_eoi = True
                break
            if marker == 0xD8:
                raise ValueError("Unexpected nested SOI marker in JPEG stream")
            if marker == 0x01 or (0xD0 <= marker <= 0xD7):
                continue

            if off + 2 > len(data):
                raise ValueError("Truncated JPEG segment length")
            seg_len = struct.unpack(">H", data[off : off + 2])[0]
            if seg_len < 2 or off + seg_len > len(data):
                raise ValueError("Invalid or truncated JPEG segment")
            payload = data[off + 2 : off + seg_len]

            if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
                if seg_len < 8:
                    raise ValueError("Malformed JPEG SOF segment")
                _, frame_h, frame_w, num_comp = struct.unpack(">BHHB", payload[:6])
                if frame_w <= 0 or frame_h <= 0 or num_comp <= 0 or seg_len != 8 + 3 * num_comp:
                    raise ValueError("Invalid JPEG SOF dimensions or component layout")
                comp_ids: set[int] = set()
                for ci in range(num_comp):
                    cid = payload[6 + ci * 3]
                    if cid in comp_ids:
                        raise ValueError("Duplicate component ID in JPEG SOF")
                    comp_ids.add(cid)
                saw_sof = True
                sof_component_ids = comp_ids
                res["jpeg_has_image_frame"] = True
                off += seg_len
                continue

            if marker == 0xDA:
                if not saw_sof:
                    raise ValueError("JPEG SOS appeared before valid SOF frame header")
                if seg_len < 6:
                    raise ValueError("Malformed JPEG SOS header")
                ns = payload[0]
                if ns <= 0 or ns > len(sof_component_ids) or seg_len != 6 + 2 * ns:
                    raise ValueError("Invalid JPEG SOS component count or length")
                sos_seen: set[int] = set()
                for si in range(ns):
                    cs = payload[1 + si * 2]
                    if cs not in sof_component_ids or cs in sos_seen:
                        raise ValueError("Invalid or duplicate component selector in JPEG SOS")
                    sos_seen.add(cs)
                off += seg_len
                scan_bytes = 0
                found_post_scan = False
                while off < len(data):
                    if data[off] != 0xFF:
                        scan_bytes += 1
                        off += 1
                        continue
                    while off < len(data) and data[off] == 0xFF:
                        off += 1
                    if off >= len(data):
                        raise ValueError("Truncated JPEG scan stream before EOI")
                    nxt = data[off]
                    off += 1
                    if nxt == 0x00:
                        scan_bytes += 1
                        continue
                    if 0xD0 <= nxt <= 0xD7:
                        continue
                    if nxt == 0xD9:
                        if scan_bytes == 0:
                            raise ValueError("Empty JPEG entropy-coded scan stream")
                        saw_sos = True
                        saw_eoi = True
                        found_post_scan = True
                        break
                    if nxt in _JPEG_MULTI_SCAN_MARKERS:
                        if scan_bytes == 0:
                            raise ValueError("Empty JPEG entropy-coded scan stream")
                        saw_sos = True
                        off -= 2
                        found_post_scan = True
                        break
                    raise ValueError(f"Unexpected marker 0xFF{nxt:02X} inside JPEG scan stream")
                if not found_post_scan:
                    raise ValueError("Truncated JPEG scan stream missing EOI")
                if saw_eoi:
                    break
                continue

            if marker == 0xE1:
                if payload.startswith(b"Exif\x00\x00"):
                    ori, gps = _parse_tiff_exif(payload[6:])
                    if ori is not None and res["exif_orientation"] in (None, 1):
                        res["exif_orientation"] = ori
                    res["has_gps_pii_tag"] = res["has_gps_pii_tag"] or gps
                elif payload.startswith(b"http://ns.adobe.com/xap/1.0/\x00"):
                    res["has_xmp_segment"] = True
                    xmp_txt = payload.decode("utf-8", errors="ignore").lower()
                    if "contains-synthetic-performer" in xmp_txt:
                        res["xmp_synthetic_performer_tag"] = True
            elif marker == 0xE2 and payload.startswith(b"ICC_PROFILE\x00"):
                icc_chunks.extend(payload[14:])
            off += seg_len

        if not (saw_sof and saw_sos and saw_eoi):
            raise ValueError("Incomplete JPEG stream missing SOF, SOS, or EOI")
        if icc_chunks:
            res["icc_profile"] = _detect_icc_name(bytes(icc_chunks))

    elif len(data) >= 33 and data[:8] == b"\x89PNG\r\n\x1a\n":
        res["format"] = "PNG"
        pos = 8
        chunk_idx = 0
        ihdr_seen = False
        idat_bytes = 0
        iend_seen = False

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
                    raise ValueError("Misplaced, duplicate, or malformed PNG IHDR chunk")
                w, h, bit_depth, color_type, comp_m, filt_m, interlace = struct.unpack(">IIBBBBB", chunk)
                if (
                    w <= 0
                    or h <= 0
                    or comp_m != 0
                    or filt_m != 0
                    or interlace not in (0, 1)
                    or color_type not in _PNG_VALID_BIT_DEPTHS
                    or bit_depth not in _PNG_VALID_BIT_DEPTHS[color_type]
                ):
                    raise ValueError("Invalid PNG IHDR dimensions or color/depth combination")
                ihdr_seen = True
            elif ctype == b"IDAT":
                if not ihdr_seen:
                    raise ValueError("PNG IDAT appeared before IHDR")
                idat_bytes += length
            elif ctype == b"eXIf":
                ori, gps = _parse_tiff_exif(chunk)
                if ori is not None and res["exif_orientation"] in (None, 1):
                    res["exif_orientation"] = ori
                res["has_gps_pii_tag"] = res["has_gps_pii_tag"] or gps
            elif ctype == b"sRGB":
                if length != 1 or chunk[0] > 3:
                    raise ValueError("Malformed PNG sRGB chunk (expected 1 byte in 0..3)")
                if "risk" not in res["icc_profile"].lower():
                    res["icc_profile"] = "sRGB (PNG sRGB chunk)"
            elif ctype == b"iCCP":
                nul = chunk.find(b"\x00")
                name = chunk[:nul].decode("latin1", errors="ignore") if nul > 0 else ""
                res["icc_profile"] = _detect_icc_name(name.encode("latin1") + chunk)
            elif ctype == b"iTXt" and chunk.startswith(b"XML:com.adobe.xmp\x00"):
                res["has_xmp_segment"] = True
                comp_unparsed, synth_hit = _parse_png_xmp_itxt(chunk)
                if comp_unparsed:
                    res["xmp_compressed_unparsed"] = True
                if synth_hit:
                    res["xmp_synthetic_performer_tag"] = True
            elif ctype == b"IEND":
                if length != 0:
                    raise ValueError("Malformed non-empty PNG IEND chunk")
                iend_seen = True
                break
            chunk_idx += 1

        if not ihdr_seen or not iend_seen or idat_bytes == 0:
            raise ValueError("Incomplete PNG missing IHDR, non-empty IDAT, or IEND")
    else:
        raise ValueError("Unsupported format; expected JPEG or PNG")

    if res["has_gps_pii_tag"]:
        res["warnings"].append("EXIF_GPS_PII_DETECTED")
    if res["exif_orientation"] not in (None, 1):
        res["warnings"].append(
            f"NON_STANDARD_EXIF_ORIENTATION_{res['exif_orientation']}"
        )
    if "risk" in res["icc_profile"].lower():
        res["warnings"].append("NON_SRGB_COLOR_PROFILE_RISK")
    if res["xmp_compressed_unparsed"]:
        res["warnings"].append("XMP_COMPRESSED_UNPARSED")
    return res


def main() -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(
        description="Zero-dependency read-only JPEG/PNG container structure and EXIF/GPS/ICC/XMP metadata hint inspector."
    )
    ap.add_argument("media_file", help="Path to JPEG or PNG file")
    ap.add_argument("--fail-on-warnings", action="store_true")
    args = ap.parse_args()
    try:
        out = inspect_media_file(args.media_file)
    except OSError:
        err = {
            "file": os.path.basename(args.media_file),
            "status": "error",
            "error_code": "UNABLE_TO_READ_FILE",
            "detail": "Unable to read input file",
        }
        print(json.dumps(err, ensure_ascii=True, indent=2))
        return 3
    except (ValueError, struct.error, zlib.error) as exc:
        err = {
            "file": os.path.basename(args.media_file),
            "status": "error",
            "error_code": "INVALID_OR_UNSUPPORTED_MEDIA",
            "detail": str(exc)[:200],
        }
        print(json.dumps(err, ensure_ascii=True, indent=2))
        return 3

    print(json.dumps(out, ensure_ascii=True, indent=2))
    return 2 if (args.fail_on_warnings and out["warnings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
