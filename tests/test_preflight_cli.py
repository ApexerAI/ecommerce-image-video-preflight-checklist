"""Standard unittest suite for zero-dependency preflight CLI scripts (Python 3.10+ stdlib)."""
import json
import os
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCRIPTS_DIR = os.path.join(REPO_ROOT, "scripts")
SUBPROCESS_TIMEOUT_SEC = 15


def _run_cli(script_name: str, args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, os.path.join(SCRIPTS_DIR, script_name), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=SUBPROCESS_TIMEOUT_SEC,
    )


def _png_chunk(ctype: bytes, payload: bytes) -> bytes:
    return (
        struct.pack(">I", len(payload))
        + ctype
        + payload
        + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF)
    )


def _build_valid_1x1_png(extra_before_idat: bytes = b"", srgb_chunk: bytes | None = None) -> bytes:
    ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
    idat = zlib.compress(b"\x00\xff\xff\xff")
    srgb = _png_chunk(b"sRGB", b"\x00") if srgb_chunk is None else srgb_chunk
    return (
        b"\x89PNG\r\n\x1a\n"
        + _png_chunk(b"IHDR", ihdr)
        + srgb
        + extra_before_idat
        + _png_chunk(b"IDAT", idat)
        + _png_chunk(b"IEND", b"")
    )


def _build_valid_1x1_jpeg(extra_app: bytes = b"", sos_selector: int = 1) -> bytes:
    dqt = b"\xff\xdb" + struct.pack(">HB", 67, 0) + (b"\x01" * 64)
    sof0 = b"\xff\xc0" + struct.pack(">HBHHBBBB", 11, 8, 1, 1, 1, 1, 0x11, 0)
    dht_body = (
        b"\x00\x01" + (b"\x00" * 15) + b"\x00"
        + b"\x10\x01" + (b"\x00" * 15) + b"\x00"
    )
    dht = b"\xff\xc4" + struct.pack(">H", len(dht_body) + 2) + dht_body
    sos = b"\xff\xda" + struct.pack(">HBBBBBB", 8, 1, sos_selector, 0x00, 0, 63, 0)
    return b"\xff\xd8" + extra_app + dqt + sof0 + dht + sos + b"\x3f\xff\xd9"


class PreflightCliTestSuite(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        td = tempfile.TemporaryDirectory()
        cls.addClassCleanup(td.cleanup)
        cls.fixture_dir = td.name
        r = _run_cli("generate_test_fixtures.py", ["--out", cls.fixture_dir])
        if r.returncode != 0:
            raise RuntimeError(f"Fixture generation failed (rc={r.returncode})")
        for fname in ("pass_whitebg.png", "fail_offwhite_small.png", "warn_p3_gps_xmp.jpg"):
            fpath = os.path.join(cls.fixture_dir, fname)
            if not (os.path.isfile(fpath) and os.path.getsize(fpath) > 0):
                raise RuntimeError(f"Expected non-empty fixture missing: {fname}")

    def _parse_json(self, r: subprocess.CompletedProcess) -> dict:
        try:
            return json.loads(r.stdout)
        except json.JSONDecodeError as exc:
            self.fail(f"Invalid JSON stdout (rc={r.returncode}): {exc}")

    def test_whitebg_pass_fixture(self) -> None:
        p = os.path.join(self.fixture_dir, "pass_whitebg.png")
        r = _run_cli("check_main_image_whitebg.py", [p, "--json"])
        self.assertEqual(r.returncode, 0)
        data = self._parse_json(r)
        self.assertTrue(data["passed"])
        self.assertEqual(data["border_pure_white_ratio"], 1.0)
        self.assertAlmostEqual(data["longest_side_fill_ratio"], 0.85, places=2)

    def test_whitebg_fail_fixture(self) -> None:
        p = os.path.join(self.fixture_dir, "fail_offwhite_small.png")
        r = _run_cli("check_main_image_whitebg.py", [p, "--json"])
        self.assertEqual(r.returncode, 1)
        data = self._parse_json(r)
        self.assertFalse(data["passed"])
        self.assertIn("BORDER_NOT_PURE_WHITE_RGB255", data["issues"])
        self.assertIn("SUBJECT_FILL_BELOW_TARGET", data["issues"])

    def test_metadata_warns_p3_gps_orientation_and_detects_xmp(self) -> None:
        p = os.path.join(self.fixture_dir, "warn_p3_gps_xmp.jpg")
        expected_warnings = {
            "EXIF_GPS_PII_DETECTED",
            "NON_STANDARD_EXIF_ORIENTATION_6",
            "NON_SRGB_COLOR_PROFILE_RISK",
        }
        for extra, expected_rc in (([], 0), (["--fail-on-warnings"], 2)):
            r = _run_cli("inspect_media_metadata.py", [p, *extra])
            self.assertEqual(r.returncode, expected_rc)
            data = self._parse_json(r)
            self.assertEqual(data["format"], "JPEG")
            self.assertTrue(data["jpeg_has_image_frame"])
            self.assertEqual(data["exif_orientation"], 6)
            self.assertTrue(data["has_gps_pii_tag"])
            self.assertTrue(data["xmp_synthetic_performer_tag"])
            self.assertEqual(set(data["warnings"]), expected_warnings)

    def test_metadata_clean_png_passes(self) -> None:
        p = os.path.join(self.fixture_dir, "pass_whitebg.png")
        r = _run_cli("inspect_media_metadata.py", [p, "--fail-on-warnings"])
        self.assertEqual(r.returncode, 0)
        data = self._parse_json(r)
        self.assertEqual(data["format"], "PNG")
        self.assertEqual(data["icc_profile"], "sRGB (PNG sRGB chunk)")
        self.assertEqual(data["warnings"], [])

    def test_safezone_tiktok_16x9_to_9x16_retention(self) -> None:
        r = _run_cli("generate_video_safezone_ffmpeg.py", ["--preset", "tiktok_shop_9x16"])
        self.assertEqual(r.returncode, 0)
        data = self._parse_json(r)
        self.assertEqual(data["center_crop_area_retention_pct"], 31.64)
        self.assertEqual(data["safe_box_px"], {"x": 40, "y": 150, "w": 900, "h": 1350})
        self.assertEqual(data["shell_dialect"], "posix")
        self.assertIn("-n", data["ffmpeg_args"])
        self.assertEqual(data["ffmpeg_command"].count("drawbox="), 5)

    def test_safezone_taobao_detail_blocks_9x16(self) -> None:
        r = _run_cli("generate_video_safezone_ffmpeg.py", ["--preset", "taobao_detail"])
        self.assertEqual(r.returncode, 0)
        data = self._parse_json(r)
        self.assertFalse(data["supported_9x16"])
        self.assertIsNone(data["ffmpeg_command"])
        self.assertIsNone(data["ffmpeg_args"])


class PreflightBoundaryRegressionSuite(unittest.TestCase):
    def test_metadata_rejects_empty_and_unknown_files(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            ihdr = struct.pack(">IIBBBBB", 1, 1, 8, 2, 0, 0, 0)
            valid_idat = zlib.compress(b"\x00\xff\xff\xff")
            tiff_no_tail = (
                b"MM" + struct.pack(">HI", 42, 8) + struct.pack(">H", 1)
                + struct.pack(">HHIHH", 0x0112, 3, 1, 1, 0)
            )
            tiff_bad_ori = tiff_no_tail + struct.pack(">I", 0)
            tiff_bad_ori = tiff_bad_ori[:18] + struct.pack(">H", 9) + tiff_bad_ori[20:]
            tiff_bad_ori_type = (
                b"MM" + struct.pack(">HI", 42, 8) + struct.pack(">H", 1)
                + struct.pack(">HHII", 0x0112, 4, 1, 1)
                + struct.pack(">I", 0)
            )
            tiff_ifd_in_hdr = b"MM" + struct.pack(">HI", 42, 4) + (b"\x00" * 20)
            tiff_dup_ori = (
                b"MM" + struct.pack(">HI", 42, 8) + struct.pack(">H", 2)
                + struct.pack(">HHIHH", 0x0112, 3, 1, 1, 0)
                + struct.pack(">HHIHH", 0x0112, 3, 1, 1, 0)
                + struct.pack(">I", 0)
            )
            tiff_trunc_gps = (
                b"MM" + struct.pack(">HI", 42, 8) + struct.pack(">H", 2)
                + struct.pack(">HHIHH", 0x0112, 3, 1, 6, 0)
                + struct.pack(">HHII", 0x8825, 4, 1, 38)
                + struct.pack(">I", 0)
                + struct.pack(">H", 0)
            )
            tiff_gps_overlap = (
                b"MM" + struct.pack(">HI", 42, 8) + struct.pack(">H", 1)
                + struct.pack(">HHII", 0x8825, 4, 1, 8)
                + struct.pack(">I", 0)
            )
            bad_ihdr_combo = struct.pack(">IIBBBBB", 1, 1, 4, 2, 0, 0, 0)

            error_cases = {
                "empty.bin": b"",
                "note.txt": b"plain text not jpeg or png",
                "no_idat.png": b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IEND", b""),
                "zero_idat.png": b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", b"") + _png_chunk(b"IEND", b""),
                "bad_ihdr.png": b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", b"\x00" * 5) + _png_chunk(b"IDAT", valid_idat) + _png_chunk(b"IEND", b""),
                "bad_ihdr_combo.png": b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", bad_ihdr_combo) + _png_chunk(b"IDAT", valid_idat) + _png_chunk(b"IEND", b""),
                "nonempty_iend.png": b"\x89PNG\r\n\x1a\n" + _png_chunk(b"IHDR", ihdr) + _png_chunk(b"IDAT", valid_idat) + _png_chunk(b"IEND", b"x"),
                "bad_srgb_empty.png": _build_valid_1x1_png(srgb_chunk=_png_chunk(b"sRGB", b"")),
                "bad_srgb_val4.png": _build_valid_1x1_png(srgb_chunk=_png_chunk(b"sRGB", b"\x04")),
                "exif_no_tail.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_no_tail)),
                "exif_ori9.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_bad_ori)),
                "exif_bad_ori_type.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_bad_ori_type)),
                "exif_ifd_hdr.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_ifd_in_hdr)),
                "exif_dup_ori.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_dup_ori)),
                "exif_trunc_gps.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_trunc_gps)),
                "exif_gps_overlap.png": _build_valid_1x1_png(_png_chunk(b"eXIf", tiff_gps_overlap)),
                "itxt_flag_only.png": _build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x01")),
                "itxt_no_nuls.png": _build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x01\x00")),
                "itxt_bad_method.png": _build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x01\x01\x00\x00" + zlib.compress(b"<x/>"))),
                "itxt_empty_comp.png": _build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x01\x00\x00\x00")),
                "itxt_short_zlib.png": _build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x01\x00\x00\x00\x78\x9c")),
            }
            for fname, blob in error_cases.items():
                fpath = os.path.join(td, fname)
                with open(fpath, "wb") as f:
                    f.write(blob)
                for extra in ([], ["--fail-on-warnings"]):
                    r = _run_cli("inspect_media_metadata.py", [fpath, *extra])
                    self.assertEqual(r.returncode, 3, msg=f"{fname} {extra}")
                    data = json.loads(r.stdout)
                    self.assertEqual(data["status"], "error")
                    self.assertEqual(data["error_code"], "INVALID_OR_UNSUPPORTED_MEDIA")

            comp_xmp_png = os.path.join(td, "valid_comp_xmp.png")
            with open(comp_xmp_png, "wb") as f:
                f.write(_build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x01\x00\x00\x00" + zlib.compress(b"<x:xmpmeta/>"))))
            for extra, expected_rc in (([], 0), (["--fail-on-warnings"], 2)):
                r = _run_cli("inspect_media_metadata.py", [comp_xmp_png, *extra])
                self.assertEqual(r.returncode, expected_rc)
                data = json.loads(r.stdout)
                self.assertTrue(data["xmp_compressed_unparsed"])
                self.assertIn("XMP_COMPRESSED_UNPARSED", data["warnings"])

            trans_kw_png = os.path.join(td, "trans_kw_only.png")
            with open(trans_kw_png, "wb") as f:
                f.write(_build_valid_1x1_png(_png_chunk(b"iTXt", b"XML:com.adobe.xmp\x00\x00\x00\x00contains-synthetic-performer\x00<x:xmpmeta>clean</x:xmpmeta>")))
            for extra in ([], ["--fail-on-warnings"]):
                r = _run_cli("inspect_media_metadata.py", [trans_kw_png, *extra])
                self.assertEqual(r.returncode, 0)
                data = json.loads(r.stdout)
                self.assertTrue(data["has_xmp_segment"])
                self.assertFalse(data["xmp_synthetic_performer_tag"])
                self.assertEqual(data["warnings"], [])

    def test_metadata_rejects_truncated_jpeg_header(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sof0 = b"\xff\xc0" + struct.pack(">HBHHBBBB", 11, 8, 1, 1, 1, 1, 0x11, 0)
            sos_valid = b"\xff\xda" + struct.pack(">HBBBBBB", 8, 1, 1, 0x00, 0, 63, 0)
            tiff_no_tail = (
                b"MM" + struct.pack(">HI", 42, 8) + struct.pack(">H", 1)
                + struct.pack(">HHIHH", 0x0112, 3, 1, 1, 0)
            )
            bad_app1 = b"\xff\xe1" + struct.pack(">H", len(b"Exif\x00\x00" + tiff_no_tail) + 2) + b"Exif\x00\x00" + tiff_no_tail
            cases = {
                "soi_only.jpg": b"\xff\xd8",
                "soi_sos_4bytes.jpg": b"\xff\xd8\xff\xda",
                "sos_before_sof.jpg": b"\xff\xd8" + sos_valid + b"\x3f\xff\xd9",
                "trunc_sos_hdr.jpg": b"\xff\xd8" + sof0 + b"\xff\xda\x00\x08\x01",
                "sos_then_eoi.jpg": b"\xff\xd8" + sof0 + sos_valid + b"\xff\xd9",
                "missing_eoi.jpg": b"\xff\xd8" + sof0 + sos_valid + b"\x3f",
                "wrong_sos_selector.jpg": _build_valid_1x1_jpeg(sos_selector=2),
                "marker_only_no_frame.jpg": b"\xff\xd8\xff\xe0\x00\x04hi\xff\xd9",
                "broken_app1_exif.jpg": _build_valid_1x1_jpeg(extra_app=bad_app1),
            }
            for fname, blob in cases.items():
                fpath = os.path.join(td, fname)
                with open(fpath, "wb") as f:
                    f.write(blob)
                for extra in ([], ["--fail-on-warnings"]):
                    r = _run_cli("inspect_media_metadata.py", [fpath, *extra])
                    self.assertEqual(r.returncode, 3, msg=f"{fname} {extra}")
                    data = json.loads(r.stdout)
                    self.assertEqual(data["status"], "error")
                    self.assertEqual(data["error_code"], "INVALID_OR_UNSUPPORTED_MEDIA")

    def test_whitebg_rejects_non_png_and_bad_thresholds(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            bad_png = os.path.join(td, "fake.png")
            with open(bad_png, "wb") as f:
                f.write(b"NOT_A_PNG")
            r1 = _run_cli("check_main_image_whitebg.py", [bad_png, "--json"])
            self.assertEqual(r1.returncode, 3)

            r_out_file = _run_cli("generate_test_fixtures.py", ["--out", bad_png])
            self.assertEqual(r_out_file.returncode, 3)
            self.assertNotIn(td, r_out_file.stdout)
            self.assertNotIn(td, r_out_file.stderr)

            r_gen = _run_cli("generate_test_fixtures.py", ["--out", td])
            self.assertEqual(r_gen.returncode, 0)
            r_rerun = _run_cli("generate_test_fixtures.py", ["--out", td])
            self.assertEqual(r_rerun.returncode, 3)
            self.assertNotIn(td, r_rerun.stderr)
            self.assertIn("pass_whitebg.png", r_rerun.stderr)
            valid_png = os.path.join(td, "pass_whitebg.png")
            r2 = _run_cli(
                "check_main_image_whitebg.py",
                [valid_png, "--min-fill", "0.95", "--max-fill", "0.50", "--json"],
            )
            self.assertEqual(r2.returncode, 3)
            data2 = json.loads(r2.stdout)
            self.assertEqual(data2["status"], "error")

    def test_safezone_rejects_invalid_dimensions_and_same_paths(self) -> None:
        invalid_calls = [
            ["--preset", "tiktok_shop_9x16", "--src-width", "0"],
            ["--preset", "tiktok_shop_9x16", "--src-height", "0"],
            ["--preset", "tiktok_shop_9x16", "--src-width", "16385"],
            ["--preset", "taobao_detail", "--src-width", "0"],
            ["--preset", "taobao_detail", "--src-height", "0"],
            ["--preset", "tiktok_shop_9x16", "--input", "same.mp4", "--output", "same.mp4"],
            ["--preset", "tiktok_shop_9x16", "--input", "same.mp4", "--output", "./same.mp4"],
        ]
        for args in invalid_calls:
            r = _run_cli("generate_video_safezone_ffmpeg.py", args)
            self.assertEqual(r.returncode, 3, msg=str(args))
            data = json.loads(r.stdout)
            self.assertEqual(data["status"], "error")


if __name__ == "__main__":
    unittest.main()
