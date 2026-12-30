import ctypes
from ctypes import wintypes
import json
from pathlib import Path
import struct
import unittest


REPO_ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = REPO_ROOT / "themes"

CANONICAL_ROLES = [
    "Arrow",
    "Help",
    "AppStarting",
    "Wait",
    "Crosshair",
    "IBeam",
    "NWPen",
    "No",
    "SizeNS",
    "SizeWE",
    "SizeNWSE",
    "SizeNESW",
    "SizeAll",
    "UpArrow",
    "Hand",
    "Pin",
    "Person",
]

EXPECTED_CUR_SIZES = [32, 48, 64, 96, 128]
EXPECTED_ANI_SIZES = [32, 48, 64, 96]
WIN32_TEST_SIZES = [32, 48, 64, 96, 128]

THEME_NAMES = (
    "Soft-Companion-Light",
    "Soft-Companion-Dark",
    "Pure-Sparkle-Light",
    "Pure-Sparkle-Dark",
)

SOFT_ANI_ROLES = set(CANONICAL_ROLES)
PURE_ANI_ROLES = set(CANONICAL_ROLES)
EXTENDED_ROLES = [
    "PanCenter", "PanUp", "PanDown", "PanLeft", "PanRight",
    "Grab", "Grabbing", "ZoomIn", "ZoomOut", "Copy", "Alias",
    "ColResize", "RowResize", "Cell", "VerticalText",
]
ALL_ROLES = CANONICAL_ROLES + EXTENDED_ROLES

_SOFT_HOTSPOTS = {
    "Arrow": (0.082, 0.070),
    "Help": (0.082, 0.070),
    "AppStarting": (0.082, 0.070),
    "Wait": (0.50, 0.50),
    "Crosshair": (0.34, 0.34),
    "IBeam": (0.34, 0.34),
    "NWPen": (0.14, 0.52),
    "No": (0.32, 0.32),
    "SizeNS": (0.34, 0.34),
    "SizeWE": (0.34, 0.34),
    "SizeNWSE": (0.34, 0.34),
    "SizeNESW": (0.34, 0.34),
    "SizeAll": (0.34, 0.34),
    "UpArrow": (0.34, 0.12),
    "Hand": (0.25, 0.10),
    "Pin": (0.25, 0.10),
    "Person": (0.25, 0.10),
    "PanCenter": (0.34, 0.34),
    "PanUp": (0.34, 0.34),
    "PanDown": (0.34, 0.34),
    "PanLeft": (0.34, 0.34),
    "PanRight": (0.34, 0.34),
    "Grab": (0.34, 0.34),
    "Grabbing": (0.34, 0.34),
    "ZoomIn": (0.30, 0.30),
    "ZoomOut": (0.30, 0.30),
    "Copy": (0.082, 0.070),
    "Alias": (0.082, 0.070),
    "ColResize": (0.34, 0.34),
    "RowResize": (0.34, 0.34),
    "Cell": (0.34, 0.34),
    "VerticalText": (0.34, 0.34),
}

_PURE_HOTSPOTS = {
    "Arrow": (0.11, 0.09),
    "Help": (0.09, 0.08),
    "AppStarting": (0.09, 0.08),
    "Wait": (0.50, 0.50),
    "Crosshair": (0.50, 0.50),
    "IBeam": (0.50, 0.50),
    "NWPen": (0.18, 0.82),
    "No": (0.50, 0.50),
    "SizeNS": (0.50, 0.50),
    "SizeWE": (0.50, 0.50),
    "SizeNWSE": (0.50, 0.50),
    "SizeNESW": (0.50, 0.50),
    "SizeAll": (0.50, 0.50),
    "UpArrow": (0.50, 0.14),
    "Hand": (0.36, 0.10),
    "Pin": (0.34, 0.11),
    "Person": (0.34, 0.11),
    "PanCenter": (0.50, 0.50),
    "PanUp": (0.50, 0.50),
    "PanDown": (0.50, 0.50),
    "PanLeft": (0.50, 0.50),
    "PanRight": (0.50, 0.50),
    "Grab": (0.50, 0.50),
    "Grabbing": (0.50, 0.50),
    "ZoomIn": (0.42, 0.42),
    "ZoomOut": (0.42, 0.42),
    "Copy": (0.10, 0.08),
    "Alias": (0.10, 0.08),
    "ColResize": (0.50, 0.50),
    "RowResize": (0.50, 0.50),
    "Cell": (0.50, 0.50),
    "VerticalText": (0.50, 0.50),
}

HOTSPOTS_NORM = {
    "Soft-Companion-Light": _SOFT_HOTSPOTS,
    "Soft-Companion-Dark": _SOFT_HOTSPOTS,
    "Pure-Sparkle-Light": _PURE_HOTSPOTS,
    "Pure-Sparkle-Dark": _PURE_HOTSPOTS,
}


def expected_hotspot(norm_xy: tuple[float, float], size: int) -> tuple[int, int]:
    hx = min(size - 1, max(0, round(norm_xy[0] * (size - 1))))
    hy = min(size - 1, max(0, round(norm_xy[1] * (size - 1))))
    return hx, hy


def parse_cur_bytes(data: bytes) -> list[dict]:
    if len(data) < 6:
        raise AssertionError("CUR file too short for ICONDIR")
    id_reserved, id_type, id_count = struct.unpack_from("<HHH", data, 0)
    if id_reserved != 0 or id_type != 2 or id_count == 0:
        raise AssertionError(
            f"Invalid ICONDIR header: reserved={id_reserved}, type={id_type}, count={id_count}"
        )

    entries = []
    dir_end = 6 + 16 * id_count
    if len(data) < dir_end:
        raise AssertionError("CUR file truncated inside ICONDIRENTRY table")

    for i in range(id_count):
        offset = 6 + 16 * i
        (
            b_width,
            b_height,
            b_color_count,
            b_reserved,
            hx,
            hy,
            bytes_in_res,
            image_offset,
        ) = struct.unpack_from("<BBBBHHII", data, offset)

        w = 256 if b_width == 0 else b_width
        h = 256 if b_height == 0 else b_height
        if b_color_count != 0 or b_reserved != 0:
            raise AssertionError(
                f"Unexpected bColorCount={b_color_count} / bReserved={b_reserved}"
            )
        if image_offset + bytes_in_res > len(data):
            raise AssertionError(
                f"CUR image entry {i} out of bounds: {image_offset}+{bytes_in_res} > {len(data)}"
            )
        if bytes_in_res < 40:
            raise AssertionError(f"CUR image entry {i} smaller than BITMAPINFOHEADER")

        dib = data[image_offset : image_offset + bytes_in_res]
        (
            bi_size,
            bi_width,
            bi_height,
            bi_planes,
            bi_bit_count,
            bi_compression,
            bi_size_image,
            _,
            _,
            _,
            _,
        ) = struct.unpack_from("<IiiHHIIiiII", dib, 0)

        if bi_size != 40:
            raise AssertionError(f"Expected 40-byte BITMAPINFOHEADER, got {bi_size}")
        if bi_width != w or bi_height != 2 * h:
            raise AssertionError(
                f"DIB dimensions mismatch: ({bi_width}, {bi_height}) vs ({w}, {2 * h})"
            )
        if bi_planes != 1 or bi_bit_count != 32 or bi_compression != 0:
            raise AssertionError(
                f"Expected 32-bit BI_RGB DIB, got planes={bi_planes}, bpp={bi_bit_count}, comp={bi_compression}"
            )

        xor_size = w * h * 4
        and_stride = ((w + 31) // 32) * 4
        and_size = and_stride * h
        expected_total = 40 + xor_size + and_size
        if bytes_in_res < expected_total:
            raise AssertionError(
                f"DIB payload truncated: {bytes_in_res} < {expected_total}"
            )
        if bi_size_image not in (0, xor_size + and_size):
            raise AssertionError(
                f"Unexpected biSizeImage={bi_size_image}, expected {xor_size + and_size}"
            )

        xor_data = dib[40 : 40 + xor_size]
        and_data = dib[40 + xor_size : 40 + xor_size + and_size]

        entries.append(
            {
                "width": w,
                "height": h,
                "hx": hx,
                "hy": hy,
                "xor": xor_data,
                "and": and_data,
                "and_stride": and_stride,
            }
        )
    return entries


def verify_cur_pixels_and_mask(
    entry: dict, expected_hx_hy: tuple[int, int] | None = None
) -> None:
    w = entry["width"]
    h = entry["height"]
    hx = entry["hx"]
    hy = entry["hy"]
    if not (0 <= hx < w and 0 <= hy < h):
        raise AssertionError(f"Hotspot ({hx}, {hy}) out of bounds for {w}x{h}")
    if expected_hx_hy is not None and (hx, hy) != expected_hx_hy:
        raise AssertionError(
            f"Hotspot {(hx, hy)} != expected {expected_hx_hy} for {w}x{h}"
        )

    xor_data = entry["xor"]
    and_data = entry["and"]
    and_stride = entry["and_stride"]

    visible_count = 0
    for row_bottom_up in range(h):
        xor_row_off = row_bottom_up * w * 4
        and_row_off = row_bottom_up * and_stride
        for x in range(w):
            b, g, r, a = xor_data[xor_row_off + x * 4 : xor_row_off + (x + 1) * 4]
            if a == 0:
                if (b, g, r, a) != (0, 0, 0, 0):
                    raise AssertionError(
                        f"Transparent pixel at ({x}, row={row_bottom_up}) not zeroed: {(b, g, r, a)}"
                    )
            else:
                visible_count += 1

            and_byte = and_data[and_row_off + (x // 8)]
            and_bit = (and_byte >> (7 - (x % 8))) & 1
            expected_bit = 1 if a == 0 else 0
            if and_bit != expected_bit:
                raise AssertionError(
                    f"AND mask mismatch at ({x}, bottom_row={row_bottom_up}) size {w}x{h}: "
                    f"alpha={a}, bit={and_bit}, expected={expected_bit}"
                )

    if visible_count == 0:
        raise AssertionError(f"Cursor image {w}x{h} has zero visible pixels")


def parse_ani_bytes(data: bytes) -> dict:
    if len(data) < 12 or data[0:4] != b"RIFF" or data[8:12] != b"ACON":
        raise AssertionError("Not a valid RIFF ACON file")
    riff_size = struct.unpack_from("<I", data, 4)[0]
    if riff_size + 8 != len(data):
        raise AssertionError(
            f"RIFF size mismatch: header says {riff_size + 8}, actual {len(data)}"
        )

    pos = 12
    anih = None
    rates = None
    seq = None
    frames = None

    while pos + 8 <= len(data):
        cid = data[pos : pos + 4]
        csize = struct.unpack_from("<I", data, pos + 4)[0]
        cstart = pos + 8
        cend = cstart + csize
        if cend > len(data):
            raise AssertionError(f"RIFF chunk {cid!r} exceeds file size")
        payload = data[cstart:cend]

        if cid == b"anih":
            if csize != 36:
                raise AssertionError(f"anih size must be 36, got {csize}")
            vals = struct.unpack("<9I", payload)
            anih = {
                "cbSize": vals[0],
                "nFrames": vals[1],
                "nSteps": vals[2],
                "iWidth": vals[3],
                "iHeight": vals[4],
                "iBitCount": vals[5],
                "nPlanes": vals[6],
                "iDispRate": vals[7],
                "bfAttributes": vals[8],
            }
        elif cid == b"rate":
            if csize % 4 != 0:
                raise AssertionError(f"rate chunk size {csize} not multiple of 4")
            rates = list(struct.unpack(f"<{csize // 4}I", payload))
        elif cid == b"seq ":
            if csize % 4 != 0:
                raise AssertionError(f"seq chunk size {csize} not multiple of 4")
            seq = list(struct.unpack(f"<{csize // 4}I", payload))
        elif cid == b"LIST":
            if csize < 4:
                raise AssertionError("LIST chunk too small")
            list_type = payload[0:4]
            if list_type == b"fram":
                frames = []
                lpos = 4
                while lpos + 8 <= len(payload):
                    sub_id = payload[lpos : lpos + 4]
                    sub_size = struct.unpack_from("<I", payload, lpos + 4)[0]
                    sub_start = lpos + 8
                    sub_end = sub_start + sub_size
                    if sub_end > len(payload):
                        raise AssertionError("icon subchunk exceeds LIST fram")
                    if sub_id != b"icon":
                        raise AssertionError(f"Unexpected subchunk in fram: {sub_id!r}")
                    frames.append(payload[sub_start:sub_end])
                    lpos = sub_end + (sub_size & 1)

        pos = cend + (csize & 1)

    return {"anih": anih, "rates": rates, "seq": seq, "frames": frames}


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [
        ("biSize", wintypes.DWORD),
        ("biWidth", wintypes.LONG),
        ("biHeight", wintypes.LONG),
        ("biPlanes", wintypes.WORD),
        ("biBitCount", wintypes.WORD),
        ("biCompression", wintypes.DWORD),
        ("biSizeImage", wintypes.DWORD),
        ("biXPelsPerMeter", wintypes.LONG),
        ("biYPelsPerMeter", wintypes.LONG),
        ("biClrUsed", wintypes.DWORD),
        ("biClrImportant", wintypes.DWORD),
    ]


class _BITMAPINFO(ctypes.Structure):
    _fields_ = [
        ("bmiHeader", _BITMAPINFOHEADER),
        ("bmiColors", wintypes.DWORD * 3),
    ]


def _setup_win32():
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)

    user32.LoadCursorFromFileW.argtypes = [wintypes.LPCWSTR]
    user32.LoadCursorFromFileW.restype = wintypes.HANDLE

    user32.LoadImageW.argtypes = [
        wintypes.HINSTANCE,
        wintypes.LPCWSTR,
        wintypes.UINT,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
    ]
    user32.LoadImageW.restype = wintypes.HANDLE

    user32.DestroyCursor.argtypes = [wintypes.HANDLE]
    user32.DestroyCursor.restype = wintypes.BOOL

    user32.DrawIconEx.argtypes = [
        wintypes.HDC,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.HANDLE,
        ctypes.c_int,
        ctypes.c_int,
        wintypes.UINT,
        wintypes.HBRUSH,
        wintypes.UINT,
    ]
    user32.DrawIconEx.restype = wintypes.BOOL

    gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
    gdi32.CreateCompatibleDC.restype = wintypes.HDC

    gdi32.DeleteDC.argtypes = [wintypes.HDC]
    gdi32.DeleteDC.restype = wintypes.BOOL

    gdi32.CreateDIBSection.argtypes = [
        wintypes.HDC,
        ctypes.POINTER(_BITMAPINFO),
        wintypes.UINT,
        ctypes.POINTER(ctypes.c_void_p),
        wintypes.HANDLE,
        wintypes.DWORD,
    ]
    gdi32.CreateDIBSection.restype = wintypes.HBITMAP

    gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
    gdi32.SelectObject.restype = wintypes.HGDIOBJ

    gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
    gdi32.DeleteObject.restype = wintypes.BOOL

    return user32, gdi32


class TestBinaryAndWin32(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.user32, cls.gdi32 = _setup_win32()

    def _load_scheme(self, theme_name: str, fps: int = 30) -> tuple[Path, dict]:
        theme_dir = THEMES_DIR / f"{fps}fps" / theme_name
        self.assertTrue(theme_dir.is_dir(), f"Missing theme directory: {theme_dir}")
        scheme_path = theme_dir / "Scheme.json"
        self.assertTrue(scheme_path.is_file(), f"Missing Scheme.json: {scheme_path}")
        scheme = json.loads(scheme_path.read_text(encoding="utf-8"))
        self.assertEqual(scheme.get("Theme"), theme_name)
        self.assertEqual(scheme.get("Fps"), fps)
        roles = scheme.get("Roles")
        self.assertIsInstance(roles, dict)
        self.assertEqual(set(roles.keys()), set(CANONICAL_ROLES))
        return theme_dir, scheme

    def test_all_four_themes_and_17_role_manifests_exist(self) -> None:
        for theme_name in THEME_NAMES:
            for fps in (30, 60):
                with self.subTest(theme=theme_name, fps=fps):
                    theme_dir, scheme = self._load_scheme(theme_name, fps=fps)
                    normal_still = theme_dir / "Normal-Still.cur"
                    self.assertTrue(normal_still.is_file(), f"Missing {normal_still}")
                    self.assertFalse((theme_dir / "Motions-60fps").exists(), f"Unexpected merged Motions-60fps in {theme_dir}")
                    self.assertFalse((theme_dir / "Scheme-60fps.json").exists(), f"Unexpected merged Scheme-60fps.json in {theme_dir}")
                    for role in CANONICAL_ROLES:
                        rel = scheme["Roles"][role]
                        asset = theme_dir / rel
                        self.assertTrue(asset.is_file(), f"{theme_name}@{fps}fps role {role} missing asset: {asset}")
                        self.assertTrue(
                            rel.startswith("Motions/") and rel.endswith(".ani"),
                            f"{theme_name}@{fps}fps/{role} must be full animated .ani -> {rel}",
                        )
                    ext = scheme.get("ExtendedRoles", {})
                    self.assertEqual(set(ext.keys()), set(EXTENDED_ROLES))
                    for erole in EXTENDED_ROLES:
                        erel = ext[erole]
                        easset = theme_dir / erel
                        self.assertTrue(easset.is_file(), f"{theme_name}@{fps}fps ext {erole} missing: {easset}")
                        self.assertTrue(
                            erel.startswith("Extended/") and erel.endswith(".ani"),
                            f"{theme_name}@{fps}fps/{erole} must be Extended .ani -> {erel}",
                        )

    def test_cur_headers_pixels_hotspots_and_and_masks(self) -> None:
        for fps in (30, 60):
            for theme_name in THEME_NAMES:
                theme_dir, scheme = self._load_scheme(theme_name, fps=fps)
                cur_targets: list[tuple[str, Path, tuple[float, float]]] = [
                    ("Normal-Still", theme_dir / "Normal-Still.cur", HOTSPOTS_NORM[theme_name]["Arrow"])
                ]
                for role, rel in scheme["Roles"].items():
                    if rel.lower().endswith(".cur"):
                        cur_targets.append((role, theme_dir / rel, HOTSPOTS_NORM[theme_name][role]))

                for label, cur_path, norm_xy in cur_targets:
                    with self.subTest(fps=fps, theme=theme_name, file=cur_path.name, role=label):
                        entries = parse_cur_bytes(cur_path.read_bytes())
                        sizes = [e["width"] for e in entries]
                        self.assertEqual(sizes, EXPECTED_CUR_SIZES)
                        for e in entries:
                            self.assertEqual(e["width"], e["height"])
                            exp_xy = expected_hotspot(norm_xy, e["width"])
                            verify_cur_pixels_and_mask(e, exp_xy)

    def test_ani_riff_structure_seq_rate_reuse_and_frames(self) -> None:
        for theme_name in THEME_NAMES:
            for fps, expected_rate in ((30, 2), (60, 1)):
                theme_dir, scheme = self._load_scheme(theme_name, fps=fps)
                all_items = list(scheme["Roles"].items()) + list(scheme.get("ExtendedRoles", {}).items())
                for role, rel in all_items:
                    if not rel.lower().endswith(".ani"):
                        continue
                    ani_path = theme_dir / rel
                    with self.subTest(theme=theme_name, fps=fps, role=role, file=rel):
                        parsed = parse_ani_bytes(ani_path.read_bytes())
                        anih = parsed["anih"]
                        rates = parsed["rates"]
                        seq = parsed["seq"]
                        frames = parsed["frames"]

                        self.assertIsNotNone(anih, "Missing anih chunk")
                        self.assertIsNotNone(rates, "Missing rate chunk")
                        self.assertIsNotNone(seq, "Missing seq chunk")
                        self.assertIsNotNone(frames, "Missing LIST fram chunk")

                        self.assertEqual(anih["cbSize"], 36)
                        self.assertEqual(anih["bfAttributes"], 0x03)
                        self.assertEqual(anih["iDispRate"], expected_rate)
                        self.assertEqual(anih["iBitCount"], 32)
                        self.assertEqual(anih["nPlanes"], 1)
                        self.assertEqual(anih["nFrames"], len(frames))
                        self.assertEqual(anih["nSteps"], len(seq))
                        self.assertEqual(len(rates), anih["nSteps"])
                        self.assertGreater(anih["nFrames"], 0)
                        self.assertGreater(anih["nSteps"], 0)

                        # Anti-stutter v3.0 invariant: uniform smooth per-step rate, ZERO frozen holds!
                        for r in rates:
                            self.assertEqual(r, expected_rate, f"{rel} has uneven stutter rate {r} != {expected_rate}")
                        min_steps = 24 if fps == 60 else 12
                        self.assertGreaterEqual(anih["nSteps"], min_steps, f"{rel} too few steps: {anih['nSteps']}")
                        for idx in seq:
                            self.assertGreaterEqual(idx, 0)
                            self.assertLess(idx, anih["nFrames"])

                        norm_xy = HOTSPOTS_NORM[theme_name][role]
                        for frame_bytes in frames:
                            entries = parse_cur_bytes(frame_bytes)
                            self.assertEqual([e["width"] for e in entries], EXPECTED_ANI_SIZES)
                            for e in entries:
                                self.assertEqual(e["width"], e["height"])
                                exp_xy = expected_hotspot(norm_xy, e["width"])
                                verify_cur_pixels_and_mask(e, exp_xy)

    def _assert_draw_icon_ex_non_empty(self, hcursor: int, sz: int, label: str) -> None:
        hdc = self.gdi32.CreateCompatibleDC(None)
        self.assertTrue(hdc, f"CreateCompatibleDC failed for {label}")
        old_obj = None
        hbmp = None
        try:
            bmi = _BITMAPINFO()
            bmi.bmiHeader.biSize = ctypes.sizeof(_BITMAPINFOHEADER)
            bmi.bmiHeader.biWidth = sz
            bmi.bmiHeader.biHeight = -sz  # top-down
            bmi.bmiHeader.biPlanes = 1
            bmi.bmiHeader.biBitCount = 32
            bmi.bmiHeader.biCompression = 0

            bits_ptr = ctypes.c_void_p()
            hbmp = self.gdi32.CreateDIBSection(
                hdc, ctypes.byref(bmi), 0, ctypes.byref(bits_ptr), None, 0
            )
            self.assertTrue(hbmp and bits_ptr.value, f"CreateDIBSection failed for {label}")
            old_obj = self.gdi32.SelectObject(hdc, hbmp)

            buf_len = sz * sz * 4
            ctypes.memset(bits_ptr, 0, buf_len)

            ok = self.user32.DrawIconEx(hdc, 0, 0, hcursor, sz, sz, 0, None, 3)
            self.assertTrue(ok, f"DrawIconEx failed for {label} at {sz}x{sz}")

            raw = ctypes.string_at(bits_ptr.value, buf_len)
            self.assertTrue(
                any(raw),
                f"DrawIconEx produced empty zero pixel buffer for {label} at {sz}x{sz}",
            )
        finally:
            if old_obj:
                self.gdi32.SelectObject(hdc, old_obj)
            if hbmp:
                self.gdi32.DeleteObject(hbmp)
            self.gdi32.DeleteDC(hdc)

    def test_win32_load_cursor_and_load_image_all_dpi_sizes(self) -> None:
        IMAGE_CURSOR = 2
        LR_LOADFROMFILE = 0x0010

        for fps in (30, 60):
            for theme_name in THEME_NAMES:
                theme_dir, scheme = self._load_scheme(theme_name, fps=fps)
                all_files = (
                    [theme_dir / "Normal-Still.cur"]
                    + [theme_dir / scheme["Roles"][r] for r in CANONICAL_ROLES]
                    + [theme_dir / scheme["ExtendedRoles"][r] for r in EXTENDED_ROLES]
                )
                for asset in all_files:
                    path_str = str(asset)
                    with self.subTest(fps=fps, theme=theme_name, file=str(asset.relative_to(theme_dir))):
                        hcur = self.user32.LoadCursorFromFileW(path_str)
                        self.assertTrue(
                            bool(hcur),
                            f"LoadCursorFromFileW failed for {asset} (err={ctypes.get_last_error()})",
                        )
                        self.assertTrue(self.user32.DestroyCursor(hcur))

                        for sz in WIN32_TEST_SIZES:
                            # Note per SPEC.md §1.5: LoadImageW(..., 128, 128) on 4-size .ani
                            # scales 96->128 cleanly while potentially leaving GetLastError()==6;
                            # verify handle != 0, DrawIconEx succeeds, and DestroyCursor cleans up.
                            himg = self.user32.LoadImageW(
                                None, path_str, IMAGE_CURSOR, sz, sz, LR_LOADFROMFILE
                            )
                            self.assertTrue(
                                bool(himg),
                                f"LoadImageW failed for {asset} at {sz}x{sz} (err={ctypes.get_last_error()})",
                            )
                            try:
                                self._assert_draw_icon_ex_non_empty(
                                    himg, sz, f"{theme_name}/{asset.name}"
                                )
                            finally:
                                self.assertTrue(self.user32.DestroyCursor(himg))


if __name__ == "__main__":
    unittest.main()
