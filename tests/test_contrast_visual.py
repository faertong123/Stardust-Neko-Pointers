import json
import math
from pathlib import Path
import struct
import sys
import unittest

import numpy as np


REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
THEMES_DIR = REPO_ROOT / "themes"
PREVIEWS_DIR = REPO_ROOT / "previews"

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

THEME_NAMES = (
    "Soft-Companion-Light",
    "Soft-Companion-Dark",
    "Pure-Sparkle-Light",
    "Pure-Sparkle-Dark",
)

WHITE_BG = (255, 255, 255)
DARK_BG = (17, 17, 17)


def _srgb_to_linear_wcag(c: float) -> float:
    c /= 255.0
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def wcag_luminance(rgb: tuple[float, float, float]) -> float:
    r, g, b = (_srgb_to_linear_wcag(x) for x in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def wcag_contrast(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    l1 = wcag_luminance(fg)
    l2 = wcag_luminance(bg)
    return (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)


def apca_y(rgb: tuple[float, float, float]) -> float:
    r, g, b = ((max(0.0, min(255.0, x)) / 255.0) ** 2.4 for x in rgb)
    y = 0.2126729 * r + 0.7151522 * g + 0.0721750 * b
    return y if y >= 0.022 else y + (0.022 - y) ** 1.414


def apca_lc(fg: tuple[float, float, float], bg: tuple[float, float, float]) -> float:
    """APCA W3 0.0.98G-4g signed lightness contrast Lc."""
    txt_y = apca_y(fg)
    bg_y = apca_y(bg)
    if abs(bg_y - txt_y) < 0.0005:
        return 0.0
    if bg_y > txt_y:
        sapc = (bg_y ** 0.56 - txt_y ** 0.57) * 1.14
        return 0.0 if sapc < 0.1 else (sapc - 0.027) * 100.0
    sapc = (bg_y ** 0.65 - txt_y ** 0.62) * 1.14
    return 0.0 if sapc > -0.1 else (sapc + 0.027) * 100.0


def composite_over(
    rgba: tuple[int, int, int, int], bg: tuple[int, int, int]
) -> tuple[float, float, float]:
    r, g, b, a = rgba
    alpha = a / 255.0
    inv = 1.0 - alpha
    return (
        r * alpha + bg[0] * inv,
        g * alpha + bg[1] * inv,
        b * alpha + bg[2] * inv,
    )


def _decode_cur_size(cur_bytes: bytes, target_size: int) -> tuple[list[list[tuple[int, int, int, int]]], tuple[int, int]]:
    _, id_type, id_count = struct.unpack_from("<HHH", cur_bytes, 0)
    if id_type != 2:
        raise AssertionError(f"Expected CUR type=2, got {id_type}")

    for i in range(id_count):
        off = 6 + 16 * i
        b_w, b_h, _, _, hx, hy, bytes_in_res, img_off = struct.unpack_from("<BBBBHHII", cur_bytes, off)
        w = 256 if b_w == 0 else b_w
        h = 256 if b_h == 0 else b_h
        if w == target_size and h == target_size:
            dib = cur_bytes[img_off : img_off + bytes_in_res]
            xor = dib[40 : 40 + w * h * 4]
            rows: list[list[tuple[int, int, int, int]]] = []
            for y_top in range(h):
                y_bottom = h - 1 - y_top
                row_off = y_bottom * w * 4
                row = []
                for x in range(w):
                    b, g, r, a = xor[row_off + x * 4 : row_off + (x + 1) * 4]
                    row.append((r, g, b, a))
                rows.append(row)
            return rows, (hx, hy)

    raise AssertionError(f"Size {target_size} not found in CUR")


def _extract_ani_frames(ani_bytes: bytes) -> list[bytes]:
    if ani_bytes[0:4] != b"RIFF" or ani_bytes[8:12] != b"ACON":
        raise AssertionError("Invalid ANI header")
    pos = 12
    while pos + 8 <= len(ani_bytes):
        cid = ani_bytes[pos : pos + 4]
        csize = struct.unpack_from("<I", ani_bytes, pos + 4)[0]
        cstart = pos + 8
        cend = cstart + csize
        if cid == b"LIST" and ani_bytes[cstart : cstart + 4] == b"fram":
            payload = ani_bytes[cstart:cend]
            frames = []
            lpos = 4
            while lpos + 8 <= len(payload):
                sub_id = payload[lpos : lpos + 4]
                sub_size = struct.unpack_from("<I", payload, lpos + 4)[0]
                if sub_id == b"icon":
                    frames.append(payload[lpos + 8 : lpos + 8 + sub_size])
                lpos += 8 + sub_size + (sub_size & 1)
            return frames
        pos = cend + (csize & 1)
    raise AssertionError("No LIST fram chunk in ANI")


def load_role_rgba(asset_path: Path, size: int) -> tuple[list[list[tuple[int, int, int, int]]], tuple[int, int]]:
    raw = asset_path.read_bytes()
    if asset_path.suffix.lower() == ".cur":
        return _decode_cur_size(raw, size)
    frames = _extract_ani_frames(raw)
    return _decode_cur_size(frames[0], size)


def iter_role_sampled_frames_rgba(
    asset_path: Path, size: int
) -> list[tuple[int, list[list[tuple[int, int, int, int]]], tuple[int, int]]]:
    raw = asset_path.read_bytes()
    if asset_path.suffix.lower() == ".cur":
        rows, hotspot = _decode_cur_size(raw, size)
        return [(0, rows, hotspot)]
    frames = _extract_ani_frames(raw)
    n = len(frames)
    indices = sorted({0, n // 4, n // 2, (3 * n) // 4, n - 1})
    return [(idx, *_decode_cur_size(frames[idx], size)) for idx in indices]


class TestContrastAndVisualQuality(unittest.TestCase):
    def _iter_theme_assets(self):
        for fps in (30, 60):
            for theme_name in THEME_NAMES:
                theme_dir = THEMES_DIR / f"{fps}fps" / theme_name
                scheme = json.loads((theme_dir / "Scheme.json").read_text(encoding="utf-8"))
                if fps == 30:
                    yield f"{theme_name}@{fps}fps", "Normal-Still", theme_dir / "Normal-Still.cur"
                for role in CANONICAL_ROLES:
                    rel = scheme["Roles"][role]
                    if fps == 60 and rel.endswith(".cur"):
                        continue
                    yield f"{theme_name}@{fps}fps", role, theme_dir / rel
                for erole, erel in scheme.get("ExtendedRoles", {}).items():
                    yield f"{theme_name}@{fps}fps", erole, theme_dir / erel

    def _assert_frame_contrast(
        self,
        rows: list[list[tuple[int, int, int, int]]],
        label: str,
    ) -> None:
        fg_pixels = [px for row in rows for px in row if px[3] >= 180]
        self.assertGreater(
            len(fg_pixels),
            20,
            f"{label} has too few opaque silhouette pixels",
        )

        white_wcags = []
        white_apcas = []
        dark_wcags = []
        dark_apcas = []

        for px in fg_pixels:
            comp_w = composite_over(px, WHITE_BG)
            comp_d = composite_over(px, DARK_BG)
            white_wcags.append(wcag_contrast(comp_w, WHITE_BG))
            white_apcas.append(abs(apca_lc(comp_w, WHITE_BG)))
            dark_wcags.append(wcag_contrast(comp_d, DARK_BG))
            dark_apcas.append(abs(apca_lc(comp_d, DARK_BG)))

        self.assertGreaterEqual(
            max(white_wcags),
            4.5,
            f"{label} failed WCAG >=4.5 vs #FFFFFF (max={max(white_wcags):.2f})",
        )
        self.assertGreaterEqual(
            max(white_apcas),
            60.0,
            f"{label} failed |APCA Lc| >=60 vs #FFFFFF (max={max(white_apcas):.1f})",
        )
        self.assertGreaterEqual(
            max(dark_wcags),
            4.5,
            f"{label} failed WCAG >=4.5 vs #111111 (max={max(dark_wcags):.2f})",
        )
        self.assertGreaterEqual(
            max(dark_apcas),
            60.0,
            f"{label} failed |APCA Lc| >=60 vs #111111 (max={max(dark_apcas):.1f})",
        )

        # Ensure a substantial structural region (dark rim + light halo/fill),
        # not a single stray pixel, clears the thresholds on both backgrounds.
        min_support = max(10, int(0.05 * len(fg_pixels)))
        white_pass = sum(
            1 for w, a in zip(white_wcags, white_apcas) if w >= 4.5 and a >= 60.0
        )
        dark_pass = sum(
            1 for w, a in zip(dark_wcags, dark_apcas) if w >= 4.5 and a >= 60.0
        )
        self.assertGreaterEqual(
            white_pass,
            min_support,
            f"{label} insufficient #FFFFFF contrast pixel support ({white_pass} < {min_support})",
        )
        self.assertGreaterEqual(
            dark_pass,
            min_support,
            f"{label} insufficient #111111 contrast pixel support ({dark_pass} < {min_support})",
        )

    def test_contrast_on_light_and_dark_backgrounds(self) -> None:
        for theme_name, role, asset in self._iter_theme_assets():
            for size in (32, 64):
                for frame_idx, rows, _ in iter_role_sampled_frames_rgba(asset, size):
                    with self.subTest(theme=theme_name, role=role, size=size, frame=frame_idx):
                        self._assert_frame_contrast(
                            rows, f"{theme_name}/{role}@{size}[frame={frame_idx}]"
                        )

    def test_hotspot_proximity_and_32px_clarity_antialiasing(self) -> None:
        for theme_name, role, asset in self._iter_theme_assets():
            for size in (32, 64):
                with self.subTest(theme=theme_name, role=role, size=size):
                    rows, (hx, hy) = load_role_rgba(asset, size)
                    self.assertTrue(0 <= hx < size and 0 <= hy < size)

                    radius = 2 if size == 32 else 3
                    near_visible = False
                    for dy in range(-radius, radius + 1):
                        for dx in range(-radius, radius + 1):
                            nx, ny = hx + dx, hy + dy
                            if 0 <= nx < size and 0 <= ny < size:
                                if rows[ny][nx][3] >= 128:
                                    near_visible = True
                                    break
                        if near_visible:
                            break
                    self.assertTrue(
                        near_visible,
                        f"{theme_name}/{role}@{size} hotspot {(hx, hy)} not near visible cursor pixel",
                    )

                    if size == 32:
                        total = size * size
                        transparent = sum(1 for row in rows for px in row if px[3] == 0)
                        aa_edges = sum(1 for row in rows for px in row if 0 < px[3] < 255)
                        self.assertGreaterEqual(
                            transparent / total,
                            0.15,
                            f"{theme_name}/{role}@32 appears overly blobbed/filled (transparent={transparent}/{total})",
                        )
                        self.assertGreaterEqual(
                            aa_edges,
                            10,
                            f"{theme_name}/{role}@32 lacks smooth anti-aliased edge pixels (count={aa_edges})",
                        )

    def test_32px_crosshair_and_size_all_local_clearance(self) -> None:
        for theme_name in THEME_NAMES:
            theme_dir = THEMES_DIR / "60fps" / theme_name
            scheme = json.loads((theme_dir / "Scheme.json").read_text(encoding="utf-8"))

            with self.subTest(theme=theme_name, role="Crosshair"):
                rows, (hx, hy) = load_role_rgba(theme_dir / scheme["Roles"]["Crosshair"], 32)
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    alphas = [
                        rows[hy + d * dy][hx + d * dx][3]
                        for d in range(1, 16)
                        if 0 <= hx + d * dx < 32 and 0 <= hy + d * dy < 32
                    ]
                    gap_indices = [i for i, a in enumerate(alphas) if a == 0]
                    self.assertTrue(
                        gap_indices,
                        f"{theme_name}/Crosshair@32 missing transparent gap along ray {(dx, dy)} from {(hx, hy)}",
                    )
                    first_gap = gap_indices[0]
                    arm_after_gap = [
                        i for i in range(first_gap + 1, len(alphas)) if alphas[i] >= 128
                    ]
                    self.assertTrue(
                        arm_after_gap,
                        f"{theme_name}/Crosshair@32 missing arm after transparent gap along ray {(dx, dy)}",
                    )

            with self.subTest(theme=theme_name, role="SizeAll"):
                rows, (hx, hy) = load_role_rgba(theme_dir / scheme["Roles"]["SizeAll"], 32)
                arm_extents = {}
                for dx, dy in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    max_d = 0
                    for d in range(1, 15):
                        nx, ny = hx + d * dx, hy + d * dy
                        if not (0 <= nx < 32 and 0 <= ny < 32):
                            break
                        if rows[ny][nx][3] >= 128:
                            max_d = d
                        elif max_d > 0 and rows[ny][nx][3] == 0:
                            break
                    arm_extents[(dx, dy)] = max_d

                for sx, sy in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
                    r_q = min(arm_extents[(sx, 0)], arm_extents[(0, sy)], 11)
                    self.assertGreaterEqual(
                        r_q,
                        5,
                        f"{theme_name}/SizeAll@32 arm extent too small in quadrant {(sx, sy)}: {arm_extents}",
                    )
                    pocket_clear = 0
                    for dy_abs in range(2, r_q):
                        for dx_abs in range(2, r_q):
                            if dx_abs + dy_abs > r_q:
                                continue
                            nx, ny = hx + sx * dx_abs, hy + sy * dy_abs
                            if 0 <= nx < 32 and 0 <= ny < 32 and rows[ny][nx][3] == 0:
                                pocket_clear += 1
                    self.assertGreaterEqual(
                        pocket_clear,
                        2,
                        f"{theme_name}/SizeAll@32 diamond-blobbing in quadrant {(sx, sy)} "
                        f"(transparent pocket pixels={pocket_clear}, r_q={r_q})",
                    )

    def test_soft_companion_no_rest_frame_has_crimson_hiss_accent(self) -> None:
        for fps in (30, 60):
            for theme_name in ("Soft-Companion-Light", "Soft-Companion-Dark"):
                theme_dir = THEMES_DIR / f"{fps}fps" / theme_name
                scheme = json.loads((theme_dir / "Scheme.json").read_text(encoding="utf-8"))
                no_path = theme_dir / scheme["Roles"]["No"]
                for size in (32, 64):
                    with self.subTest(fps=fps, theme=theme_name, size=size):
                        rows, _ = load_role_rgba(no_path, size)
                        hiss_pixels = [
                            px
                            for row in rows
                            for px in row
                            if px[3] >= 128 and px[0] > 200 and (px[0] - px[2]) > 60
                        ]
                        self.assertGreater(
                            len(hiss_pixels),
                            0,
                            f"{theme_name}/No@{size} frame 0 missing crimson_hiss accent pixels (R>200, R-B>60)",
                        )

    def test_animated_ani_frames_have_visible_motion(self) -> None:
        for theme_name, role, asset in self._iter_theme_assets():
            if asset.suffix.lower() != ".ani":
                continue
            with self.subTest(theme=theme_name, role=role, file=asset.name):
                frames = _extract_ani_frames(asset.read_bytes())
                self.assertGreaterEqual(len(frames), 2, f"{asset.name} needs >=2 distinct frames")
                f0, _ = _decode_cur_size(frames[0], 32)
                any_diff = False
                for frame in frames[1:]:
                    fi, _ = _decode_cur_size(frame, 32)
                    if fi != f0:
                        any_diff = True
                        break
                self.assertTrue(any_diff, f"{asset.name} frames are visually identical")

    def test_preview_artifacts_exist_and_are_valid(self) -> None:
        required_previews = {
            t: [
                "Preview.png",
                "Windows-Roles.png",
                "Animated-Roles.webp",
                "Animated-Roles.gif",
                "Loading-Roles.gif",
                "Normal-Loop.gif",
            ]
            for t in THEME_NAMES
        }
        try:
            from PIL import Image
        except ImportError:
            Image = None

        for theme_name, filenames in required_previews.items():
            preview_dir = PREVIEWS_DIR / theme_name
            for fname in filenames:
                p = preview_dir / fname
                with self.subTest(theme=theme_name, preview=fname):
                    self.assertTrue(p.is_file(), f"Missing preview artifact: {p}")
                    self.assertGreater(p.stat().st_size, 1024, f"Preview artifact too small: {p}")
                    if Image is not None:
                        with Image.open(p) as im:
                            w, h = im.size
                            self.assertGreater(w, 64)
                            self.assertGreater(h, 64)
                            if p.suffix.lower() == ".gif":
                                self.assertGreaterEqual(getattr(im, "n_frames", 1), 2)
                            elif p.suffix.lower() == ".webp":
                                self.assertGreaterEqual(getattr(im, "n_frames", 1), 120)

    def test_sd_ring_arc_draws_swept_sector_not_complement(self) -> None:
        from engine.geometry import sd_ring_arc

        # Case 1: Question-mark top arch (-0.96*pi .. +0.26*pi)
        px = np.array([0.5, 0.5 - 0.1414], dtype=np.float32)
        py = np.array([0.3, 0.5 + 0.1414], dtype=np.float32)
        d = sd_ring_arc(
            px,
            py,
            0.5,
            0.5,
            0.2,
            0.02,
            start_angle=-math.pi * 0.96,
            sweep_angle=math.pi * 1.22,
        )
        self.assertLess(float(d[0]), -0.015, f"Top arch point should be inside arc, got {float(d[0])}")
        self.assertGreater(float(d[1]), 0.05, f"Opposite lower-left gap should be outside arc, got {float(d[1])}")

        # Case 2: Short 60-degree arc (0 .. pi/3)
        px2 = np.array([0.5 + 0.2 * math.cos(math.pi / 6.0), 0.5 + 0.2 * math.cos(-5.0 * math.pi / 6.0)], dtype=np.float32)
        py2 = np.array([0.5 + 0.2 * math.sin(math.pi / 6.0), 0.5 + 0.2 * math.sin(-5.0 * math.pi / 6.0)], dtype=np.float32)
        d2 = sd_ring_arc(px2, py2, 0.5, 0.5, 0.2, 0.02, start_angle=0.0, sweep_angle=math.pi / 3.0)
        self.assertLess(float(d2[0]), -0.015, f"+30 deg midpoint should be inside arc, got {float(d2[0])}")
        self.assertGreater(float(d2[1]), 0.2, f"-150 deg opposite point should be outside arc, got {float(d2[1])}")

    def test_avatar_has_no_opaque_white_sticker_outline(self) -> None:
        from engine.avatar import _get_prepared_sprite

        for surface in ("light", "dark"):
            with self.subTest(surface=surface):
                sprite = np.asarray(_get_prepared_sprite("normal", 64, surface), dtype=np.uint8)
                # Semi-opaque perimeter pixels outside the solid lineart should be dark soft shadow,
                # NOT bright white sticker halo (luminance > 220 with high alpha).
                a = sprite[..., 3]
                border_band = (a >= 30) & (a <= 140)
                if border_band.any():
                    rgb = sprite[border_band, :3].astype(np.float32)
                    lum = 0.2126 * rgb[:, 0] + 0.7152 * rgb[:, 1] + 0.0722 * rgb[:, 2]
                    white_halo_ratio = float((lum > 225.0).mean())
                    self.assertLess(
                        white_halo_ratio,
                        0.08,
                        f"Avatar sprite ({surface}) has white sticker halo residue: ratio={white_halo_ratio:.3f}",
                    )

    def test_soft_companion_directional_props_move_forward_only(self) -> None:
        from engine.roles import build_role_timeline

        directional_roles = (
            "SizeNS",
            "SizeWE",
            "SizeNWSE",
            "SizeNESW",
            "SizeAll",
            "ColResize",
            "RowResize",
            "Grabbing",
            "Person",
            "Pin",
            "Copy",
        )
        for role in directional_roles:
            with self.subTest(role=role):
                tl = build_role_timeline("Soft-Companion-Light", role, fps=60)
                offsets = [tl.frames[idx].motion_offset for idx in tl.seq]
                self.assertGreaterEqual(len(offsets), 20)
                for val in offsets:
                    self.assertGreaterEqual(val, 0.0)
                    self.assertLess(val, 1.0)
                for a, b in zip(offsets, offsets[1:]):
                    self.assertGreater(b, a, f"{role} motion_offset did not strictly increase: {a} -> {b}")

        for theme_name in ("Soft-Companion-Light", "Soft-Companion-Dark"):
            ani_path = THEMES_DIR / "60fps" / theme_name / "Motions" / "role-size-we.ani"
            with self.subTest(theme=theme_name, file=ani_path.name):
                frames = _extract_ani_frames(ani_path.read_bytes())
                self.assertGreaterEqual(len(frames), 20)

                def _sweat_cy(frame_bytes: bytes) -> tuple[int, float | None]:
                    rows, _ = _decode_cur_size(frame_bytes, 64)
                    ys = [
                        y
                        for y, row in enumerate(rows)
                        for x, (r, g, b, a) in enumerate(row)
                        if x >= 32 and r < 110 and g > 170 and b > 200 and a >= 100
                    ]
                    if not ys:
                        return 0, None
                    return len(ys), sum(ys) / len(ys)

                count0, _ = _sweat_cy(frames[0])
                self.assertEqual(count0, 0, f"{theme_name} frame 0 should have no lingering sweat drop (found {count0} px)")

                visible_cys: list[float] = []
                for fb in frames:
                    cnt, cy = _sweat_cy(fb)
                    if cnt >= 6 and cy is not None:
                        visible_cys.append(cy)

                self.assertGreaterEqual(
                    len(visible_cys),
                    15,
                    f"{theme_name} expected >=15 frames with visible sweat drop, got {len(visible_cys)}",
                )
                for prev_y, cur_y in zip(visible_cys, visible_cys[1:]):
                    self.assertGreaterEqual(
                        cur_y,
                        prev_y - 0.6,
                        f"{theme_name} sweat drop moved backward: {prev_y:.2f} -> {cur_y:.2f}",
                    )
                travel = max(visible_cys) - min(visible_cys)
                self.assertGreaterEqual(
                    travel,
                    3.0,
                    f"{theme_name} sweat drop travel too small: {travel:.2f}px",
                )

    def test_zoom_in_out_symbols_have_clear_lens_contrast(self) -> None:
        for theme_name in THEME_NAMES:
            is_soft = theme_name.startswith("Soft-Companion")
            cx, cy = (0.30, 0.30) if is_soft else (0.42, 0.42)
            scale = 1.04 if is_soft else 1.38
            sx = int(round(cx * 64))
            sy = int(round(cy * 64))
            diag_off = int(round(0.050 * scale * 64))

            for role, fname in (("ZoomIn", "ext-zoom-in.ani"), ("ZoomOut", "ext-zoom-out.ani")):
                asset = THEMES_DIR / "60fps" / theme_name / "Extended" / fname
                rows, _ = load_role_rgba(asset, 64)
                sym_px = rows[sy][sx]
                lens_samples = [
                    rows[sy + dy][sx + dx]
                    for dx, dy in ((-diag_off, -diag_off), (diag_off, -diag_off), (-diag_off, diag_off), (diag_off, diag_off))
                ]
                for bg_name, bg in (("#FFFFFF", WHITE_BG), ("#111111", DARK_BG)):
                    sym_rgb = composite_over(sym_px, bg)
                    lens_rgbs = [composite_over(px, bg) for px in lens_samples]
                    avg_lens = tuple(sum(c[i] for c in lens_rgbs) / len(lens_rgbs) for i in range(3))
                    ratio = wcag_contrast(sym_rgb, avg_lens)
                    with self.subTest(theme=theme_name, role=role, bg=bg_name):
                        self.assertGreaterEqual(
                            ratio,
                            3.0,
                            f"{theme_name}/{role} on {bg_name}: symbol {sym_px} vs lens {lens_samples} WCAG={ratio:.2f} < 3.0",
                        )


if __name__ == "__main__":
    unittest.main()
