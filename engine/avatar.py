"""Avatar chroma-keying, pixel-aligned expression variants, adaptive halo, and compositing."""

from __future__ import annotations

from collections import deque
import math
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from engine.palette import get_surface_palette, hex_to_rgb

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ASSETS_DIR = PROJECT_ROOT / "assets"

NORMAL_RAW_PATH = ASSETS_DIR / "avatar_gem_head_raw.png"
NORMAL_RGBA_PATH = ASSETS_DIR / "avatar_gem_head_rgba.png"
BLINK_RAW_PATH = ASSETS_DIR / "avatar_gem_blink_raw.png"
BLINK_RGBA_PATH = ASSETS_DIR / "avatar_gem_blink_rgba.png"
HISS_RAW_PATH = ASSETS_DIR / "avatar_gem_hiss_raw.png"
HISS_RGBA_PATH = ASSETS_DIR / "avatar_gem_hiss_rgba.png"

_AVATAR_CACHE: dict[str, Image.Image] = {}
_SPRITE_CACHE: dict[tuple[str, int, str], Image.Image] = {}


def _dilate_bool(mask: np.ndarray, size: int = 3) -> np.ndarray:
    img = Image.fromarray((mask.astype(np.uint8) * 255), mode="L")
    return np.asarray(img.filter(ImageFilter.MaxFilter(size=size))) > 127


def _exterior_flood_mask(bg_candidate: np.ndarray) -> np.ndarray:
    """Fast C-accelerated exterior flood fill seeded from all 4 borders."""
    h, w = bg_candidate.shape
    seed = np.zeros((h, w), dtype=bool)
    seed[0, :] = bg_candidate[0, :]
    seed[-1, :] = bg_candidate[-1, :]
    seed[:, 0] = bg_candidate[:, 0]
    seed[:, -1] = bg_candidate[:, -1]
    current = seed
    while True:
        grown = _dilate_bool(current, size=3) & bg_candidate
        if np.array_equal(grown, current):
            break
        current = grown
    return current


def _keep_large_components(alpha: np.ndarray, min_area_ratio: float = 0.002) -> np.ndarray:
    h, w = alpha.shape
    fg = alpha > 12
    min_area = max(16, int(h * w * min_area_ratio))
    sw, sh = max(1, w // 4), max(1, h // 4)
    small = (
        np.asarray(
            Image.fromarray((fg.astype(np.uint8) * 255), mode="L").resize((sw, sh), Image.Resampling.NEAREST)
        )
        > 127
    )
    visited = np.zeros_like(small, dtype=bool)
    keep_small = np.zeros_like(small, dtype=bool)
    min_small = max(4, min_area // 16)

    for y0 in range(sh):
        for x0 in range(sw):
            if small[y0, x0] and not visited[y0, x0]:
                q = deque([(y0, x0)])
                visited[y0, x0] = True
                comp = [(y0, x0)]
                while q:
                    cy, cx = q.popleft()
                    for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                        if 0 <= ny < sh and 0 <= nx < sw and small[ny, nx] and not visited[ny, nx]:
                            visited[ny, nx] = True
                            q.append((ny, nx))
                            comp.append((ny, nx))
                if len(comp) >= min_small:
                    for cy, cx in comp:
                        keep_small[cy, cx] = True

    keep_full = (
        np.asarray(
            Image.fromarray((keep_small.astype(np.uint8) * 255), mode="L").resize((w, h), Image.Resampling.NEAREST)
        )
        > 127
    )
    keep_full = _dilate_bool(keep_full, size=9)
    return np.where(keep_full, alpha, 0).astype(np.uint8)


def extract_clean_avatar_rgba(
    raw_path: Path,
    out_path: Path,
    *,
    crop_box: tuple[int, int, int, int] | None = None,
) -> tuple[Image.Image, tuple[int, int, int, int]]:
    """Exterior-only chroma-key removal + boundary despill + centered square crop.

    Pass `crop_box` from the normal avatar so blink/hiss frames stay pixel-aligned (0px shift).
    """
    rgb_img = Image.open(raw_path).convert("RGB")
    rgb = np.asarray(rgb_img, dtype=np.float32)

    patch = 8
    corners = np.concatenate(
        [
            rgb[:patch, :patch].reshape(-1, 3),
            rgb[:patch, -patch:].reshape(-1, 3),
            rgb[-patch:, :patch].reshape(-1, 3),
            rgb[-patch:, -patch:].reshape(-1, 3),
        ],
        axis=0,
    )
    bg_rgb = np.median(corners, axis=0)

    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    max_rb = np.maximum(r, b)
    g_excess = g - max_rb

    bg_cand = (g_excess > 30.0) & (g > 105.0)
    exterior_bg = _exterior_flood_mask(bg_cand)

    dist_bg = np.linalg.norm(rgb - bg_rgb[None, None, :], axis=2)
    pure_green_holes = (dist_bg < 95.0) & (g_excess > 45.0) & (g > 115.0)
    exterior_bg = exterior_bg | pure_green_holes

    band_outer = _dilate_bool(exterior_bg, size=7) & (~exterior_bg)
    alpha = np.where(exterior_bg, 0.0, 255.0).astype(np.float32)
    band_alpha = np.clip(1.0 - (g_excess - 12.0) / 185.0, 0.0, 1.0) * 255.0
    alpha = np.where(band_outer, np.minimum(alpha, band_alpha), alpha)

    out_rgb = rgb.copy()
    spill_mask = band_outer | (alpha < 255.0)
    out_rgb[..., 1] = np.where(spill_mask, np.minimum(g, max_rb), g)
    edge_semi = band_outer & (alpha > 15.0) & (alpha < 235.0) & (g_excess > 20.0)
    a_norm = np.clip(alpha / 255.0, 0.08, 1.0)
    for ch in (0, 2):
        unmixed = np.clip(out_rgb[..., ch] / np.maximum(a_norm, 0.45), 0.0, 255.0)
        out_rgb[..., ch] = np.where(edge_semi, np.minimum(out_rgb[..., ch] * 1.05, unmixed), out_rgb[..., ch])

    alpha_u8 = _keep_large_components(np.clip(np.round(alpha), 0, 255).astype(np.uint8))
    out_rgb[alpha_u8 == 0] = 0.0
    rgba = np.dstack([np.clip(np.round(out_rgb), 0, 255).astype(np.uint8), alpha_u8])

    if crop_box is None:
        ys, xs = np.where(alpha_u8 > 12)
        if len(xs) == 0 or len(ys) == 0:
            raise RuntimeError(f"Chroma key removed entire image: {raw_path}")
        y0, y1 = int(ys.min()), int(ys.max()) + 1
        x0, x1 = int(xs.min()), int(xs.max()) + 1
        crop_box = (x0, y0, x1, y1)
    else:
        x0, y0, x1, y1 = crop_box

    crop = rgba[y0:y1, x0:x1]
    ch, cw, _ = crop.shape
    side = int(math.ceil(max(cw, ch) * 1.08))
    sq = np.zeros((side, side, 4), dtype=np.uint8)
    ox = (side - cw) // 2
    oy = (side - ch) // 2
    sq[oy : oy + ch, ox : ox + cw] = crop

    img_out = Image.fromarray(sq, mode="RGBA")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    img_out.save(out_path, format="PNG")
    return img_out, crop_box


def build_programmatic_hiss_avatar(
    blink_rgba: Image.Image,
    normal_rgba: Image.Image,
    out_path: Path,
) -> Image.Image:
    """Create a cute, clean grumpy/hissing 小Gem expression preserving ALL illustrated hair & bangs.

    Erases only the dark smiling eyelashes in `blink_rgba` (strictly inside the face skin zone,
    never touching purple hair/bangs), paints crisp dark-plum `> <` squinted eyes with subtle
    left-pink / right-gold heterochromatic glow, and places a crisp white-outlined crimson `#FF5C7A`
    anger/hiss mark (`💢`) cleanly beside her right ear/hair.
    """
    b_arr = np.asarray(blink_rgba, dtype=np.uint8).copy()
    h, w, _ = b_arr.shape

    r_ch = b_arr[..., 0].astype(np.int16)
    g_ch = b_arr[..., 1].astype(np.int16)
    b_ch = b_arr[..., 2].astype(np.int16)
    a_ch = b_arr[..., 3]
    lum = (r_ch + g_ch + b_ch) / 3.0

    # Sample clean warm skin tone from mid-cheek below eyes
    skin_strip = b_arr[int(h * 0.635) : int(h * 0.680), int(w * 0.44) : int(w * 0.56), :3]
    skin_rgb = tuple(int(v) for v in np.median(skin_strip.reshape(-1, 3), axis=0))

    # Strict face-skin detection: warm peach/cream where R >= G >= B-12 and bright
    is_skin = (a_ch > 200) & (r_ch > 228) & (g_ch > 205) & (b_ch > 188) & ((r_ch - b_ch) > 10)
    # Tight horizontal eye bands strictly on cheeks below the bangs
    eye_specs = (
        ("left", 255, 410, 560, 635),
        ("right", 495, 650, 560, 635),
    )

    canvas = blink_rgba.copy()
    draw = ImageDraw.Draw(canvas, "RGBA")

    # Erase ONLY the dark eyelash pixels (plus a tiny 4px AA ring) inside each eye band,
    # keeping ALL neighboring purple hair strands 100% untouched!
    erase_mask = np.zeros((h, w), dtype=bool)
    centers: list[tuple[float, float]] = []
    for side, x0, x1, y0, y1 in eye_specs:
        sub_lum = lum[y0:y1, x0:x1]
        sub_a = a_ch[y0:y1, x0:x1]
        # Lashes are very dark warm-brown/plum strictly inside the face box
        dark = (sub_a > 200) & (sub_lum < 145)
        # Keep only pixels whose surrounding region has skin (never touch outer cheek hair!)
        ys, xs = np.where(dark)
        if len(xs) >= 40:
            # Focus on inner eyelash core (skip extreme edge hair)
            cx_med = x0 + float(np.median(xs))
            cy_med = y0 + float(np.median(ys))
            # Filter to pixels near the horizontal lash row
            keep = (np.abs((x0 + xs) - cx_med) < 76) & (np.abs((y0 + ys) - cy_med) < 36)
            if keep.any():
                erase_mask[y0 + ys[keep], x0 + xs[keep]] = True
                cx_med = x0 + float(xs[keep].mean())
                cy_med = y0 + float(ys[keep].mean())
            centers.append((cx_med, cy_med))
        else:
            cx_def = 336.0 if side == "left" else 566.0
            centers.append((cx_def, 598.0))

    # Dilate erase mask slightly and protect bright purple hair (NOT dark plum eyelashes!)
    erase_mask = _dilate_bool(erase_mask, size=13)
    is_purple_hair = ((b_ch - g_ch) > 14) & (lum > 110)
    erase_mask = erase_mask & (~is_purple_hair) & (a_ch > 200)

    # Smooth feathered skin patch ONLY over erased lash pixels
    mask_img = Image.fromarray((erase_mask.astype(np.uint8) * 255), mode="L").filter(ImageFilter.GaussianBlur(radius=2.5))
    skin_layer = Image.new("RGBA", (w, h), (*skin_rgb, 255))
    canvas.paste(skin_layer, (0, 0), mask_img)

    # Re-composite crisp illustrated bangs over the top margin so zero smear touches hair!
    hair_keep = Image.fromarray((is_purple_hair.astype(np.uint8) * 255), mode="L")
    canvas.paste(blink_rgba, (0, 0), hair_keep)

    # Draw adorable clean > < squinted eyes in the illustration's exact dark-plum ink
    plum = (52, 26, 70, 255)
    lw = max(12, int(round(w * 0.0155)))
    ew = w * 0.056
    eh = w * 0.036

    def _round_poly(pts: list[tuple[float, float]], col: tuple[int, int, int, int], width: int) -> None:
        for i in range(len(pts) - 1):
            draw.line([pts[i], pts[i + 1]], fill=col, width=width)
        rr = width / 2.0
        for px, py in pts:
            draw.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col)

    for idx, (cx, cy) in enumerate(centers):
        if idx == 0:
            # Left eye: '>'
            _round_poly([(cx - ew * 0.65, cy - eh * 0.72), (cx + ew * 0.60, cy), (cx - ew * 0.65, cy + eh * 0.68)], plum, lw)
            # Subtle furrowed brow
            _round_poly([(cx - ew * 0.60, cy - eh * 1.42), (cx + ew * 0.55, cy - eh * 1.08)], (74, 42, 108, 220), max(6, lw // 2))
        else:
            # Right eye: '<'
            _round_poly([(cx + ew * 0.65, cy - eh * 0.72), (cx - ew * 0.60, cy), (cx + ew * 0.65, cy + eh * 0.68)], plum, lw)
            # Subtle furrowed brow
            _round_poly([(cx + ew * 0.60, cy - eh * 1.42), (cx - ew * 0.55, cy - eh * 1.08)], (74, 42, 108, 220), max(6, lw // 2))

    # Crisp small white-outlined crimson `#FF5C7A` anime anger/hiss mark (`💢`) near top-left temple
    # (clear of the right-side Gemini star hairpin!)
    orig_alpha = Image.fromarray(b_arr[..., 3], mode="L")
    canvas.putalpha(orig_alpha)

    sx, sy = w * 0.255, h * 0.305
    sr = w * 0.068
    mark_w = max(8, int(round(w * 0.016)))
    white_w = mark_w + max(8, int(round(w * 0.012)))
    for col, wd in (((255, 255, 255, 255), white_w), ((255, 76, 112, 255), mark_w)):
        for dx_s, dy_s in ((-1, -1), (1, -1), (-1, 1), (1, 1)):
            p0 = (sx + dx_s * sr * 0.18, sy + dy_s * sr * 0.72)
            pm = (sx + dx_s * sr * 0.22, sy + dy_s * sr * 0.22)
            p1 = (sx + dx_s * sr * 0.72, sy + dy_s * sr * 0.18)
            _round_poly([p0, pm, p1], col, wd)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    canvas.save(out_path, format="PNG")
    return canvas


def _round_poly_draw(
    draw: ImageDraw.ImageDraw,
    pts: list[tuple[float, float]],
    col: tuple[int, int, int, int],
    width: int,
) -> None:
    for i in range(len(pts) - 1):
        draw.line([pts[i], pts[i + 1]], fill=col, width=width)
    rr = width / 2.0
    for px, py in pts:
        draw.ellipse([px - rr, py - rr, px + rr, py + rr], fill=col)


def _sample_skin_rgb(arr: np.ndarray) -> tuple[int, int, int]:
    h = arr.shape[0]
    w = arr.shape[1]
    strip = arr[int(h * 0.635) : int(h * 0.680), int(w * 0.44) : int(w * 0.56), :3]
    return tuple(int(v) for v in np.median(strip.reshape(-1, 3), axis=0))


def _erase_blink_lashes_only(
    blink_rgba: Image.Image,
    *,
    sides: tuple[str, ...] = ("left", "right"),
) -> tuple[Image.Image, tuple[int, int, int], dict[str, tuple[float, float]]]:
    """Tight lash-only erase on `blink_rgba` (exact seamless hiss technique: preserves bangs, brows, shadow & blush!)."""
    b_arr = np.asarray(blink_rgba, dtype=np.uint8).copy()
    h, w, _ = b_arr.shape
    r_ch = b_arr[..., 0].astype(np.int16)
    g_ch = b_arr[..., 1].astype(np.int16)
    b_ch = b_arr[..., 2].astype(np.int16)
    a_ch = b_arr[..., 3]
    lum = (r_ch + g_ch + b_ch) / 3.0
    skin_rgb = _sample_skin_rgb(b_arr)

    eye_specs = {
        "left": (255, 410, 560, 635, 336.0),
        "right": (495, 650, 560, 635, 566.0),
    }
    erase_mask = np.zeros((h, w), dtype=bool)
    centers: dict[str, tuple[float, float]] = {}

    for side in sides:
        x0, x1, y0, y1, def_cx = eye_specs[side]
        sub_lum = lum[y0:y1, x0:x1]
        sub_a = a_ch[y0:y1, x0:x1]
        dark = (sub_a > 200) & (sub_lum < 145)
        ys, xs = np.where(dark)
        if len(xs) >= 40:
            cx_med = x0 + float(np.median(xs))
            cy_med = y0 + float(np.median(ys))
            keep = (np.abs((x0 + xs) - cx_med) < 76) & (np.abs((y0 + ys) - cy_med) < 36)
            if keep.any():
                erase_mask[y0 + ys[keep], x0 + xs[keep]] = True
                cx_med = x0 + float(xs[keep].mean())
                cy_med = y0 + float(ys[keep].mean())
            centers[side] = (cx_med, cy_med)
        else:
            centers[side] = (def_cx, 598.0)

    erase_mask = _dilate_bool(erase_mask, size=13)
    is_purple_hair = ((b_ch - g_ch) > 14) & (lum > 110)
    erase_mask = erase_mask & (~is_purple_hair) & (a_ch > 200)

    canvas = blink_rgba.copy()
    mask_img = Image.fromarray((erase_mask.astype(np.uint8) * 255), mode="L").filter(ImageFilter.GaussianBlur(radius=2.5))
    skin_layer = Image.new("RGBA", (w, h), (*skin_rgb, 255))
    canvas.paste(skin_layer, (0, 0), mask_img)

    hair_keep = Image.fromarray((is_purple_hair.astype(np.uint8) * 255), mode="L")
    canvas.paste(blink_rgba, (0, 0), hair_keep)
    return canvas, skin_rgb, centers


def _composite_left_eye_from_blink(normal_img: Image.Image, blink_img: Image.Image) -> Image.Image:
    """Seamlessly feather-composite the hand-drawn closed left eye from `blink_img` onto `normal_img`."""
    out = normal_img.copy()
    w, h = out.size
    mask = Image.new("L", (w, h), 0)
    # Full measured normal-vs-blink left-eye diff bbox is x=[223..425], y=[480..708]
    ImageDraw.Draw(mask).rounded_rectangle([195, 474, 442, 714], radius=36, fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=7))
    out.paste(blink_img, (0, 0), mask)
    return out


def _erase_mouth(canvas: Image.Image, skin_rgb: tuple[int, int, int]) -> Image.Image:
    out = canvas.copy()
    w, h = out.size
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).ellipse([406, 676, 494, 728], fill=255)
    mask = mask.filter(ImageFilter.GaussianBlur(radius=3.5))
    skin_layer = Image.new("RGBA", (w, h), (*skin_rgb, 255))
    out.paste(skin_layer, (0, 0), mask)
    return out


def _add_cheek_blush(canvas: Image.Image, *, alpha: int = 78) -> None:
    w, h = canvas.size
    blush = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    bd = ImageDraw.Draw(blush, "RGBA")
    bd.ellipse([242, 650, 352, 706], fill=(255, 146, 178, alpha))
    bd.ellipse([548, 650, 658, 706], fill=(255, 146, 178, alpha))
    blush = blush.filter(ImageFilter.GaussianBlur(radius=22))
    canvas.alpha_composite(blush)


def _draw_star4(draw: ImageDraw.ImageDraw, cx: float, cy: float, r_out: float, r_in: float, col: tuple[int, int, int, int]) -> None:
    pts = []
    for i in range(8):
        a = i * math.pi / 4.0 - math.pi / 2.0
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    draw.polygon(pts, fill=col)


def _draw_mini_heart(draw: ImageDraw.ImageDraw, cx: float, cy: float, r: float, col: tuple[int, int, int, int]) -> None:
    draw.ellipse([cx - r * 1.02, cy - r * 0.85, cx + r * 0.08, cy + r * 0.25], fill=col)
    draw.ellipse([cx - r * 0.08, cy - r * 0.85, cx + r * 1.02, cy + r * 0.25], fill=col)
    draw.polygon([(cx - r * 0.94, cy - r * 0.05), (cx + r * 0.94, cy - r * 0.05), (cx, cy + r * 1.05)], fill=col)


def _draw_wavy_mouth(draw: ImageDraw.ImageDraw, cx: float, cy: float, width: float, amp: float, col: tuple[int, int, int, int], lw: int) -> None:
    pts = []
    steps = 16
    for i in range(steps + 1):
        u = i / float(steps)
        x = cx - width / 2.0 + u * width
        y = cy + math.sin(u * math.pi * 3.0) * amp
        pts.append((x, y))
    _round_poly_draw(draw, pts, col, lw)


def _build_all_expressions(normal_img: Image.Image, blink_img: Image.Image, hiss_img: Image.Image) -> dict[str, Image.Image]:
    """Generate 15 seamless, adorable high-res expressions preserving exact bangs, brows, blush & steady 901x901 silhouette."""
    w, h = normal_img.size
    orig_alpha = normal_img.split()[3]
    plum = (52, 26, 70, 255)
    lcx, lcy = 331.0, 607.0
    rcx, rcy = 569.0, 606.0
    mcx, mcy = 450.0, 702.0

    ex: dict[str, Image.Image] = {
        "normal": normal_img,
        "blink": blink_img,
        "hiss": hiss_img,
    }

    # 1. starry: bright 4-point star highlights inside both pink & gold irises + soft warm blush
    im = normal_img.copy()
    _add_cheek_blush(im, alpha=68)
    d = ImageDraw.Draw(im, "RGBA")
    _draw_star4(d, lcx, lcy - 6, 36, 12, (255, 250, 255, 245))
    _draw_star4(d, rcx, rcy - 6, 36, 12, (255, 252, 224, 245))
    _draw_star4(d, lcx + 22, lcy + 22, 14, 5, (255, 220, 240, 225))
    _draw_star4(d, rcx - 22, rcy + 22, 14, 5, (255, 232, 160, 225))
    im.putalpha(orig_alpha)
    ex["starry"] = im

    # 2. dizzy: SEAMLESS tight blink lash erase + cute heterochromia spiral @_@ eyes + wavy mouth (Wait)
    im, skin, ctrs = _erase_blink_lashes_only(blink_img)
    im = _erase_mouth(im, skin)
    _add_cheek_blush(im, alpha=78)
    d = ImageDraw.Draw(im, "RGBA")
    for side, ring_col in (("left", (218, 66, 142, 255)), ("right", (230, 148, 32, 255))):
        cx, cy = ctrs[side]
        pts = []
        for i in range(44):
            t = i / 43.0
            ang = t * math.pi * 4.4
            rr = 7.0 + t * 44.0
            pts.append((cx + math.cos(ang) * rr, cy + math.sin(ang) * rr))
        _round_poly_draw(d, pts, ring_col, 10)
        _round_poly_draw(d, pts[:26], plum, 5)
    _draw_wavy_mouth(d, mcx, mcy, 72, 9, plum, 8)
    im.putalpha(orig_alpha)
    ex["dizzy"] = im

    # 3. glasses: sleek warm-gold round reading glasses (IBeam, VerticalText)
    im = normal_img.copy()
    glass = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glass, "RGBA")
    rad = 90
    for cx, cy in ((lcx, lcy - 2), (rcx, rcy - 2)):
        gd.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(224, 240, 255, 52), outline=(235, 194, 96, 255), width=11)
        gd.ellipse([cx - rad + 5, cy - rad + 5, cx + rad - 5, cy + rad - 5], outline=(110, 72, 28, 115), width=3)
    gd.arc([416, 586, 484, 636], start=195, end=345, fill=(235, 194, 96, 255), width=10)
    gd.line([(lcx - rad, lcy - 4), (218, lcy - 12)], fill=(235, 194, 96, 215), width=8)
    gd.line([(rcx + rad, rcy - 4), (682, rcy - 12)], fill=(235, 194, 96, 215), width=8)
    im.alpha_composite(glass)
    im.putalpha(orig_alpha)
    ex["glasses"] = im

    # 4. aim: SEAMLESS left blink composite + lash-only erase -> crisp '>' targeting squint (Crosshair, Cell)
    aim_base = _composite_left_eye_from_blink(normal_img, blink_img)
    im, _, ctrs = _erase_blink_lashes_only(aim_base, sides=("left",))
    lx_c, ly_c = ctrs["left"]
    d = ImageDraw.Draw(im, "RGBA")
    _round_poly_draw(d, [(lx_c - 44, ly_c - 26), (lx_c + 34, ly_c), (lx_c - 44, ly_c + 26)], plum, 15)
    _draw_star4(d, rcx, rcy - 12, 26, 8, (255, 255, 240, 245))
    im.putalpha(orig_alpha)
    ex["aim"] = im

    # 5. blep: playful coral-pink tongue peeking under cat mouth (NWPen)
    im = normal_img.copy()
    _add_cheek_blush(im, alpha=68)
    d = ImageDraw.Draw(im, "RGBA")
    d.pieslice([mcx - 24, mcy - 10, mcx + 24, mcy + 42], start=0, end=180, fill=(255, 122, 158, 255), outline=plum, width=8)
    d.line([(mcx, mcy + 14), (mcx, mcy + 34)], fill=(224, 80, 118, 210), width=5)
    im.putalpha(orig_alpha)
    ex["blep"] = im

    # 6. effort: SEAMLESS tight blink lash erase + > < determined squint + soft rosy cheeks + tight ω (Size*, ColResize, RowResize)
    im, skin, ctrs = _erase_blink_lashes_only(blink_img)
    im = _erase_mouth(im, skin)
    _add_cheek_blush(im, alpha=88)
    lx_c, ly_c = ctrs["left"]
    rx_c, ry_c = ctrs["right"]
    d = ImageDraw.Draw(im, "RGBA")
    _round_poly_draw(d, [(lx_c - 44, ly_c - 26), (lx_c + 34, ly_c), (lx_c - 44, ly_c + 26)], plum, 15)
    _round_poly_draw(d, [(rx_c + 44, ry_c - 26), (rx_c - 34, ry_c), (rx_c + 44, ry_c + 26)], plum, 15)
    _round_poly_draw(d, [(lx_c - 34, ly_c - 44), (lx_c + 28, ly_c - 32)], (82, 46, 116, 210), 7)
    _round_poly_draw(d, [(rx_c + 34, ry_c - 44), (rx_c - 28, ry_c - 32)], (82, 46, 116, 210), 7)
    _round_poly_draw(d, [(mcx - 30, mcy - 2), (mcx - 15, mcy + 14), (mcx, mcy + 2), (mcx + 15, mcy + 14), (mcx + 30, mcy - 2)], plum, 8)
    im.putalpha(orig_alpha)
    ex["effort"] = im

    # 7. cling: SEAMLESS tight blink lash erase + > < + wavy ﹏ mouth + warm blush (Grabbing)
    im, skin, ctrs = _erase_blink_lashes_only(blink_img)
    im = _erase_mouth(im, skin)
    _add_cheek_blush(im, alpha=95)
    lx_c, ly_c = ctrs["left"]
    rx_c, ry_c = ctrs["right"]
    d = ImageDraw.Draw(im, "RGBA")
    _round_poly_draw(d, [(lx_c - 46, ly_c - 24), (lx_c + 36, ly_c + 2), (lx_c - 46, ly_c + 24)], plum, 15)
    _round_poly_draw(d, [(rx_c + 46, ry_c - 24), (rx_c - 36, ry_c + 2), (rx_c + 46, ry_c + 24)], plum, 15)
    _draw_wavy_mouth(d, mcx, mcy + 4, 78, 10, plum, 8)
    im.putalpha(orig_alpha)
    ex["cling"] = im

    # 8. wide_eyes: big bright twin eye sparkles + tiny surprised 'o' mouth (ZoomIn, Help, PanCenter)
    im = _erase_mouth(normal_img, _sample_skin_rgb(np.asarray(normal_img, dtype=np.uint8)))
    _add_cheek_blush(im, alpha=70)
    d = ImageDraw.Draw(im, "RGBA")
    d.ellipse([lcx - 22, lcy - 34, lcx + 12, lcy], fill=(255, 255, 255, 245))
    d.ellipse([rcx - 22, rcy - 34, rcx + 12, rcy], fill=(255, 255, 245, 245))
    d.ellipse([lcx + 12, lcy + 14, lcx + 28, lcy + 30], fill=(255, 236, 250, 230))
    d.ellipse([rcx + 12, rcy + 14, rcx + 28, rcy + 30], fill=(255, 244, 198, 230))
    d.ellipse([mcx - 16, mcy - 14, mcx + 16, mcy + 22], fill=(255, 134, 166, 255), outline=plum, width=8)
    im.putalpha(orig_alpha)
    ex["wide_eyes"] = im

    # 9. squint: SEAMLESS tight blink lash erase + cute half-lidded - _ - cat eyes with glowing iris slivers (ZoomOut)
    im, _, ctrs = _erase_blink_lashes_only(blink_img)
    lx_c, ly_c = ctrs["left"]
    rx_c, ry_c = ctrs["right"]
    d = ImageDraw.Draw(im, "RGBA")
    for (cx, cy, iris_col, hi_col) in (
        (lx_c, ly_c, (214, 58, 136, 245), (255, 178, 218, 235)),
        (rx_c, ry_c, (232, 160, 42, 245), (255, 232, 152, 235)),
    ):
        d.pieslice([cx - 34, cy - 26, cx + 34, cy + 34], start=0, end=180, fill=iris_col)
        d.ellipse([cx - 16, cy + 4, cx + 10, cy + 20], fill=hi_col)
        _round_poly_draw(d, [(cx - 48, cy - 2), (cx, cy - 6), (cx + 48, cy - 2)], plum, 14)
    im.putalpha(orig_alpha)
    ex["squint"] = im

    # 10. wink: SEAMLESS feathered hand-drawn left blink lash onto normal_img! (Copy, Alias)
    im = _composite_left_eye_from_blink(normal_img, blink_img)
    _add_cheek_blush(im, alpha=72)
    d = ImageDraw.Draw(im, "RGBA")
    _draw_star4(d, rcx, rcy - 8, 28, 9, (255, 252, 224, 245))
    im.putalpha(orig_alpha)
    ex["wink"] = im

    # 11. blush_heart: glowing pink hearts inside both irises + soft warm blush (Person)
    im = normal_img.copy()
    _add_cheek_blush(im, alpha=88)
    d = ImageDraw.Draw(im, "RGBA")
    _draw_mini_heart(d, lcx, lcy + 2, 28, (255, 98, 152, 250))
    _draw_mini_heart(d, rcx, rcy + 2, 28, (255, 118, 166, 250))
    d.ellipse([lcx - 16, lcy - 24, lcx - 2, lcy - 10], fill=(255, 255, 255, 235))
    d.ellipse([rcx - 16, rcy - 24, rcx - 2, rcy - 10], fill=(255, 255, 255, 235))
    im.putalpha(orig_alpha)
    ex["blush_heart"] = im

    # 12. dash: SEAMLESS tight blink lash erase + excited laughing > < eyes + open happy pink ▽ mouth (PanUp/Down/Left/Right)
    im, skin, ctrs = _erase_blink_lashes_only(blink_img)
    im = _erase_mouth(im, skin)
    _add_cheek_blush(im, alpha=82)
    lx_c, ly_c = ctrs["left"]
    rx_c, ry_c = ctrs["right"]
    d = ImageDraw.Draw(im, "RGBA")
    _round_poly_draw(d, [(lx_c - 44, ly_c - 24), (lx_c + 34, ly_c), (lx_c - 44, ly_c + 24)], plum, 15)
    _round_poly_draw(d, [(rx_c + 44, ry_c - 24), (rx_c - 34, ry_c), (rx_c + 44, ry_c + 24)], plum, 15)
    d.polygon([(mcx - 32, mcy - 10), (mcx + 32, mcy - 10), (mcx, mcy + 34)], fill=(255, 126, 162, 255), outline=plum, width=8)
    im.putalpha(orig_alpha)
    ex["dash"] = im

    return ex


def ensure_avatar_assets() -> dict[str, Image.Image]:
    """Ensure all 14 pixel-aligned transparent avatar expressions exist and are cached in memory."""
    if len(_AVATAR_CACHE) >= 14:
        return _AVATAR_CACHE

    if not NORMAL_RAW_PATH.is_file():
        raise FileNotFoundError(f"Missing master normal avatar: {NORMAL_RAW_PATH}")

    normal_img, crop_box = extract_clean_avatar_rgba(NORMAL_RAW_PATH, NORMAL_RGBA_PATH, crop_box=None)
    if BLINK_RAW_PATH.is_file():
        blink_img, _ = extract_clean_avatar_rgba(BLINK_RAW_PATH, BLINK_RGBA_PATH, crop_box=crop_box)
    elif BLINK_RGBA_PATH.is_file():
        blink_img = Image.open(BLINK_RGBA_PATH).convert("RGBA")
    else:
        blink_img = normal_img

    if HISS_RAW_PATH.is_file():
        hiss_img, _ = extract_clean_avatar_rgba(HISS_RAW_PATH, HISS_RGBA_PATH, crop_box=crop_box)
    else:
        hiss_img = build_programmatic_hiss_avatar(blink_img, normal_img, HISS_RGBA_PATH)

    _AVATAR_CACHE.update(_build_all_expressions(normal_img, blink_img, hiss_img))
    return _AVATAR_CACHE


def _add_soft_shadow(
    img_rgba: Image.Image,
    *,
    dx_px: float,
    dy_px: float,
    blur_px: float,
    shadow_hex: str = "#130B24",
    shadow_alpha: float = 0.22,
) -> Image.Image:
    """Add a subtle Fluent elevation drop shadow without any opaque white sticker outline."""
    if shadow_alpha <= 0.0:
        return img_rgba

    pad = max(2, int(math.ceil(blur_px * 2.6 + max(abs(dx_px), abs(dy_px)))))
    full_w = img_rgba.width + pad * 2
    full_h = img_rgba.height + pad * 2

    # Build shifted alpha mask inside symmetric padding so the sprite's visual center stays exact
    alpha_canvas = Image.new("L", (full_w, full_h), 0)
    ox = pad + int(round(dx_px))
    oy = pad + int(round(dy_px))
    alpha_canvas.paste(img_rgba.split()[3], (ox, oy))

    blurred = alpha_canvas.filter(ImageFilter.GaussianBlur(radius=max(0.5, float(blur_px))))
    sa = (np.asarray(blurred, dtype=np.float32) / 255.0) * float(shadow_alpha)

    sr, sg, sb = hex_to_rgb(shadow_hex)
    shadow_np = np.zeros((full_h, full_w, 4), dtype=np.uint8)
    shadow_np[..., 0] = sr
    shadow_np[..., 1] = sg
    shadow_np[..., 2] = sb
    shadow_np[..., 3] = np.clip(np.round(sa * 255.0), 0, 255).astype(np.uint8)

    out_img = Image.fromarray(shadow_np, mode="RGBA")
    out_img.alpha_composite(img_rgba, (pad, pad))
    return out_img


def _get_prepared_sprite(expression: str, target_px: int, surface: str) -> Image.Image:
    key = (expression, int(target_px), str(surface))
    cached = _SPRITE_CACHE.get(key)
    if cached is not None:
        return cached

    avatars = ensure_avatar_assets()
    base = avatars.get(expression, avatars["normal"])
    sp = get_surface_palette(surface)

    # Render at 2x oversampling so rotation/scale animation stays butter-smooth;
    # keep the illustration's clean original dark-plum lineart with ZERO white sticker border.
    work_px = max(16, int(target_px) * 2)
    resized = base.resize((work_px, work_px), Image.Resampling.LANCZOS)
    sc = float(target_px) / (32.0 * 0.56)

    sprite = _add_soft_shadow(
        resized,
        dx_px=max(0.7, 0.75 * sc),
        dy_px=max(1.1, 1.25 * sc),
        blur_px=max(1.2, 1.55 * sc),
        shadow_hex=sp.shadow_color,
        shadow_alpha=sp.avatar_shadow_alpha,
    )

    _SPRITE_CACHE[key] = sprite
    return sprite


def composite_avatar(
    base_rgba: np.ndarray,
    *,
    expression: str = "normal",
    cx: float = 0.655,
    cy: float = 0.655,
    target_ratio: float = 0.58,
    tilt_rad: float = 0.0,
    scale_mul: float = 1.0,
    surface: str = "light",
    hiss_pulse: float = 0.0,
) -> np.ndarray:
    """Composite 小Gem head avatar onto a straight uint8 RGBA frame with smooth tilt/breathe."""
    h, w, _ = base_rgba.shape
    size = w
    target_px = max(12, int(round(size * target_ratio)))
    sprite_2x = _get_prepared_sprite(expression, target_px, surface)

    # Apply smooth rotation + gentle breathing scale in 2x space, then LANCZOS downscale
    deg = -math.degrees(float(tilt_rad))
    work = sprite_2x
    if abs(deg) > 0.05:
        work = work.rotate(deg, resample=Image.Resampling.BICUBIC, expand=True)

    final_scale = max(0.5, float(scale_mul)) * 0.5
    out_w = max(8, int(round(work.width * final_scale)))
    out_h = max(8, int(round(work.height * final_scale)))
    final_sprite = work.resize((out_w, out_h), Image.Resampling.LANCZOS)

    out_img = Image.fromarray(base_rgba, mode="RGBA")
    px = int(round(size * cx)) - out_w // 2
    py = int(round(size * cy)) - out_h // 2
    out_img.alpha_composite(final_sprite, (px, py))

    # Optional subtle pulsing crimson hiss dot near cheek when No animation peaks
    if expression == "hiss" and hiss_pulse > 0.05 and size >= 32:
        draw = ImageDraw.Draw(out_img, "RGBA")
        r = max(1.2, size * (0.022 + 0.012 * float(hiss_pulse)))
        dx = size * (cx + target_ratio * 0.34)
        dy = size * (cy + target_ratio * 0.24)
        draw.ellipse([dx - r, dy - r, dx + r, dy + r], fill=(255, 92, 122, int(min(255, 165 + 90 * hiss_pulse))))

    return np.asarray(out_img, dtype=np.uint8)
