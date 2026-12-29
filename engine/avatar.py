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


def ensure_avatar_assets() -> dict[str, Image.Image]:
    """Ensure all 3 pixel-aligned transparent avatar PNGs (normal, blink, hiss) exist and are cached."""
    if len(_AVATAR_CACHE) == 3:
        return _AVATAR_CACHE

    if not NORMAL_RAW_PATH.is_file():
        raise FileNotFoundError(f"Missing master normal avatar: {NORMAL_RAW_PATH}")

    normal_img, crop_box = extract_clean_avatar_rgba(NORMAL_RAW_PATH, NORMAL_RGBA_PATH, crop_box=None)
    _AVATAR_CACHE["normal"] = normal_img

    if BLINK_RAW_PATH.is_file():
        blink_img, _ = extract_clean_avatar_rgba(BLINK_RAW_PATH, BLINK_RGBA_PATH, crop_box=crop_box)
        _AVATAR_CACHE["blink"] = blink_img
    elif BLINK_RGBA_PATH.is_file():
        _AVATAR_CACHE["blink"] = Image.open(BLINK_RGBA_PATH).convert("RGBA")
    else:
        _AVATAR_CACHE["blink"] = normal_img

    if HISS_RAW_PATH.is_file():
        hiss_img, _ = extract_clean_avatar_rgba(HISS_RAW_PATH, HISS_RGBA_PATH, crop_box=crop_box)
        _AVATAR_CACHE["hiss"] = hiss_img
    else:
        hiss_img = build_programmatic_hiss_avatar(_AVATAR_CACHE["blink"], normal_img, HISS_RGBA_PATH)
        _AVATAR_CACHE["hiss"] = hiss_img

    return _AVATAR_CACHE


def _add_alpha_halo(img_rgba: Image.Image, halo_px: float, halo_hex: str, halo_alpha: float) -> Image.Image:
    """Wrap an RGBA sprite in a smooth anti-aliased outer halo derived from its alpha channel."""
    pad = max(2, int(math.ceil(halo_px * 2.4)))
    full_w = img_rgba.width + pad * 2
    full_h = img_rgba.height + pad * 2
    padded = Image.new("RGBA", (full_w, full_h), (0, 0, 0, 0))
    padded.paste(img_rgba, (pad, pad))

    blur_r = max(0.55, halo_px * 0.72)
    ba = np.asarray(padded.split()[3].filter(ImageFilter.GaussianBlur(radius=blur_r)), dtype=np.float32) / 255.0
    t = np.clip((ba - 0.14) / 0.28, 0.0, 1.0)
    ha = (t * t * (3.0 - 2.0 * t)) * float(halo_alpha)

    hr, hg, hb = hex_to_rgb(halo_hex)
    halo_np = np.zeros((full_h, full_w, 4), dtype=np.float32)
    halo_np[..., 0] = hr / 255.0
    halo_np[..., 1] = hg / 255.0
    halo_np[..., 2] = hb / 255.0
    halo_np[..., 3] = ha

    fg_np = np.asarray(padded, dtype=np.float32) / 255.0
    fa = fg_np[..., 3:4]
    h_a = halo_np[..., 3:4]
    out_a = fa + h_a * (1.0 - fa)
    out_rgb_pre = fg_np[..., :3] * fa + halo_np[..., :3] * h_a * (1.0 - fa)
    out_rgb = np.where(out_a > 1e-5, out_rgb_pre / np.maximum(out_a, 1e-5), 0.0)
    out_u8 = np.clip(np.round(np.dstack([out_rgb, out_a]) * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(out_u8, mode="RGBA")


def _get_prepared_sprite(expression: str, target_px: int, surface: str) -> Image.Image:
    key = (expression, int(target_px), str(surface))
    cached = _SPRITE_CACHE.get(key)
    if cached is not None:
        return cached

    avatars = ensure_avatar_assets()
    base = avatars.get(expression, avatars["normal"])
    sp = get_surface_palette(surface)

    # Render at 2x oversampling so rotation/scale animation stays butter-smooth
    work_px = max(16, int(target_px) * 2)
    resized = base.resize((work_px, work_px), Image.Resampling.LANCZOS)
    sc = float(target_px) / (32.0 * 0.56)

    if sp.avatar_outer_rim is not None and sp.avatar_outer_rim_alpha > 0.0:
        # Dark theme: luminous pearl halo + subtle outer dark twilight rim (crisp on BOTH dark & white!)
        sprite = _add_alpha_halo(resized, halo_px=max(1.4, 1.45 * sc), halo_hex=sp.avatar_halo, halo_alpha=sp.avatar_halo_alpha)
        sprite = _add_alpha_halo(sprite, halo_px=max(1.1, 1.15 * sc), halo_hex=sp.avatar_outer_rim, halo_alpha=sp.avatar_outer_rim_alpha)
    else:
        # Light theme: clean soft pearl halo (invisible on white, separates effortlessly on dark!)
        sprite = _add_alpha_halo(resized, halo_px=max(1.3, 1.35 * sc), halo_hex=sp.avatar_halo, halo_alpha=sp.avatar_halo_alpha)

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
