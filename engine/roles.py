"""17-role Windows Fluent HDPI cursor composer for Stardust-Neko-Pointers (Light & Dark, 30 & 60 FPS)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable

import numpy as np

from engine.avatar import composite_avatar
from engine.binary_io import ANI_SIZES, CUR_SIZES, encode_cur, write_ani, write_cur
from engine.geometry import (
    Canvas,
    _rotate_local,
    render_pointer,
    rgb_grad,
    rgb_grad3,
    sd_capsule,
    sd_circle,
    sd_ellipse,
    sd_ring_arc,
    sd_rounded_box,
    sd_rounded_triangle,
    smin,
    sparkle_layer,
)
from engine.motion import (
    BASE_FPS,
    SUPPORTED_FPS,
    CompanionPose,
    MotionTimeline,
    build_curious_tilt_timeline,
    build_excited_bounce_timeline,
    build_hiss_timeline,
    build_idle_blink_timeline,
    build_sparkle_hand_timeline,
    build_sparkle_idle_timeline,
    build_swirl_timeline,
    build_vortex_timeline,
)
from engine.palette import get_surface_palette

CANONICAL_ROLES: tuple[str, ...] = (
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
)

THEME_NAMES: tuple[str, ...] = (
    "Soft-Companion-Light",
    "Soft-Companion-Dark",
    "Pure-Sparkle-Light",
    "Pure-Sparkle-Dark",
)

_SOFT_ROLE_FILES: dict[str, str] = {
    "Arrow": "Motions/normal-cycle.ani",
    "Help": "Motions/role-help.ani",
    "AppStarting": "Motions/role-app-starting.ani",
    "Wait": "Motions/role-wait.ani",
    "Crosshair": "Shapes/crosshair.cur",
    "IBeam": "Shapes/ibeam.cur",
    "NWPen": "Shapes/pen.cur",
    "No": "Motions/role-unavailable.ani",
    "SizeNS": "Shapes/size-ns.cur",
    "SizeWE": "Shapes/size-we.cur",
    "SizeNWSE": "Shapes/size-nwse.cur",
    "SizeNESW": "Shapes/size-nesw.cur",
    "SizeAll": "Shapes/size-all.cur",
    "UpArrow": "Shapes/up-arrow.cur",
    "Hand": "Motions/role-link.ani",
    "Pin": "Shapes/pin.cur",
    "Person": "Shapes/person.cur",
}

_PURE_ROLE_FILES: dict[str, str] = {
    "Arrow": "Motions/normal-cycle.ani",
    "Help": "Shapes/help.cur",
    "AppStarting": "Motions/role-app-starting.ani",
    "Wait": "Motions/role-wait.ani",
    "Crosshair": "Shapes/crosshair.cur",
    "IBeam": "Shapes/ibeam.cur",
    "NWPen": "Shapes/pen.cur",
    "No": "Shapes/no.cur",
    "SizeNS": "Shapes/size-ns.cur",
    "SizeWE": "Shapes/size-we.cur",
    "SizeNWSE": "Shapes/size-nwse.cur",
    "SizeNESW": "Shapes/size-nesw.cur",
    "SizeAll": "Shapes/size-all.cur",
    "UpArrow": "Shapes/up-arrow.cur",
    "Hand": "Motions/role-link.ani",
    "Pin": "Shapes/pin.cur",
    "Person": "Shapes/person.cur",
}


ROLE_FILES: dict[str, dict[str, str]] = {
    "Soft-Companion-Light": dict(_SOFT_ROLE_FILES),
    "Soft-Companion-Dark": dict(_SOFT_ROLE_FILES),
    "Pure-Sparkle-Light": dict(_PURE_ROLE_FILES),
    "Pure-Sparkle-Dark": dict(_PURE_ROLE_FILES),
}

_SOFT_HOTSPOTS: dict[str, tuple[float, float]] = {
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
}

_PURE_HOTSPOTS: dict[str, tuple[float, float]] = {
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
}

HOTSPOTS_NORM: dict[str, dict[str, tuple[float, float]]] = {
    "Soft-Companion-Light": dict(_SOFT_HOTSPOTS),
    "Soft-Companion-Dark": dict(_SOFT_HOTSPOTS),
    "Pure-Sparkle-Light": dict(_PURE_HOTSPOTS),
    "Pure-Sparkle-Dark": dict(_PURE_HOTSPOTS),
}

ROLE_LABELS: dict[str, str] = {
    "Arrow": "Normal select",
    "Help": "Help select",
    "AppStarting": "Working in background",
    "Wait": "Busy",
    "Crosshair": "Precision select",
    "IBeam": "Text select",
    "NWPen": "Handwriting",
    "No": "Unavailable",
    "SizeNS": "Resize N-S",
    "SizeWE": "Resize E-W",
    "SizeNWSE": "Resize NW-SE",
    "SizeNESW": "Resize NE-SW",
    "SizeAll": "Move",
    "UpArrow": "Alternate select",
    "Hand": "Link select",
    "Pin": "Location select",
    "Person": "Person select",
}


def theme_parts(theme: str) -> tuple[str, str]:
    """Return (family, surface) for a canonical theme name."""
    if theme not in THEME_NAMES:
        raise ValueError(f"Unknown theme {theme!r}")
    if theme.endswith("-Light"):
        return theme[:-6], "light"
    return theme[:-5], "dark"


def role_files_for_fps(theme: str, fps: int = BASE_FPS) -> dict[str, str]:
    """Return role-to-relative-path mapping for 30 FPS or 60 FPS."""
    if fps == 30:
        return ROLE_FILES[theme]
    if fps == 60:
        return ROLE_FILES_60FPS[theme]
    raise ValueError(f"Unsupported fps={fps!r}; expected one of {SUPPORTED_FPS}")


def hotspot_for_size(norm_xy: tuple[float, float], size: int) -> tuple[int, int]:
    hx = min(size - 1, max(0, round(norm_xy[0] * (size - 1))))
    hy = min(size - 1, max(0, round(norm_xy[1] * (size - 1))))
    return hx, hy


def hotspots_for_sizes(theme: str, role: str, sizes: tuple[int, ...]) -> dict[int, tuple[int, int]]:
    norm_xy = HOTSPOTS_NORM[theme][role]
    return {sz: hotspot_for_size(norm_xy, sz) for sz in sizes}


def _ss_for_size(size: int, base_ss: int) -> int:
    return base_ss if size <= 64 else max(2, min(base_ss, 2))


def _stroke_rim_w(size: int, factor: float = 1.0) -> float:
    return max(0.58, 0.80 * (float(size) / 32.0) * factor)


def _primary_grad(canvas: Canvas, origin_x: float, origin_y: float, span: float, surface: str) -> np.ndarray:
    sp = get_surface_palette(surface)
    t = np.clip((canvas.nx - origin_x + canvas.ny - origin_y) / max(1e-4, span), 0.0, 1.0)
    return rgb_grad(sp.fill_start, sp.fill_end, t)


def _linear_grad(canvas: Canvas, origin_x: float, origin_y: float, span: float, surface: str) -> np.ndarray:
    sp = get_surface_palette(surface)
    t = np.clip((canvas.nx - origin_x + canvas.ny - origin_y) / max(1e-4, span), 0.0, 1.0)
    return rgb_grad(sp.line_fill_start, sp.line_fill_end, t)


def _gemini_grad(canvas: Canvas, cx: float, cy: float, r: float, surface: str) -> np.ndarray:
    sp = get_surface_palette(surface)
    t = np.clip(((canvas.nx - (cx - r)) * 0.60 + (canvas.ny - (cy - r)) * 0.72) / max(1e-4, 2.0 * r * 1.15), 0.0, 1.0)
    return rgb_grad3(sp.sparkle_c0, sp.sparkle_c1, sp.sparkle_c2, t)


def _gold_grad(canvas: Canvas, cx: float, cy: float, r: float, surface: str) -> np.ndarray:
    sp = get_surface_palette(surface)
    t = np.clip(((canvas.nx - (cx - r)) + (canvas.ny - (cy - r))) / max(1e-4, 2.0 * r * 1.45), 0.0, 1.0)
    return rgb_grad(sp.gold_c0, sp.gold_c1, t)


def _no_grad(canvas: Canvas, cx: float, cy: float, r: float, surface: str) -> np.ndarray:
    sp = get_surface_palette(surface)
    t = np.clip(((canvas.nx - (cx - r)) + (canvas.ny - (cy - r))) / max(1e-4, 2.8 * r), 0.0, 1.0)
    return rgb_grad(sp.no_c0, sp.no_c1, t)


def _paint_primary(
    canvas: Canvas,
    d_px: np.ndarray,
    fill: np.ndarray | str,
    surface: str,
    *,
    rim_factor: float = 1.0,
    shadow_factor: float = 1.0,
) -> None:
    """Clean 2-layer Fluent solid silhouette (fill + structural rim + soft drop shadow)."""
    sp = get_surface_palette(surface)
    canvas.paint_sdf_element(
        d_px,
        fill,
        rim_w=_stroke_rim_w(canvas.size, factor=rim_factor),
        halo_w=0.0,
        rim_color=sp.rim,
        halo_color=sp.halo,
        halo_alpha=0.0,
        shadow_alpha=sp.shadow_alpha * float(shadow_factor),
        shadow_color=sp.shadow_color,
        companion=False,
    )


def _paint_linear(
    canvas: Canvas,
    d_px: np.ndarray,
    fill: np.ndarray | str,
    surface: str,
    *,
    rim_factor: float = 0.90,
    shadow_factor: float = 0.85,
) -> None:
    """Clean 2-layer Fluent linear precision cursor (sleek dark ink core + crisp white edge)."""
    sp = get_surface_palette(surface)
    sc = float(canvas.size) / 32.0
    # At 32px, keep at least ~0.95px crisp contrasting edge so dark-mode APCA/WCAG stay sharp
    rim_w = max(0.95 if canvas.size <= 32 else 0.72, 0.84 * sc * rim_factor)
    canvas.paint_sdf_element(
        d_px,
        fill,
        rim_w=rim_w,
        halo_w=0.0,
        rim_color=sp.line_rim,
        halo_color=sp.halo,
        halo_alpha=0.0,
        shadow_alpha=sp.shadow_alpha * float(shadow_factor),
        shadow_color=sp.shadow_color,
        companion=False,
    )


# ---------------------------------------------------------------------------
# Modern Windows 11 Fluent primary glyph renderers (Light & Dark cohesive)
# ---------------------------------------------------------------------------


def _draw_help_badge(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    r_arc = 0.076 * s
    thick = 0.023 * s
    arc_cy = cy - 0.076 * s

    start_a = -math.pi * 0.95
    sweep_a = math.pi * 1.24
    end_a = start_a + sweep_a
    d_hook = sd_ring_arc(px, py, cx, arc_cy, r_arc, thick, start_angle=start_a, sweep_angle=sweep_a)
    hx = cx + r_arc * math.cos(end_a)
    hy = arc_cy + r_arc * math.sin(end_a)
    d_neck = sd_capsule(px, py, hx, hy, cx, cy + 0.022 * s, thick)
    d_stem = sd_capsule(px, py, cx, cy + 0.022 * s, cx, cy + 0.044 * s, thick)
    d_q = smin(d_hook, smin(d_neck, d_stem, 0.010 * s), 0.010 * s)

    grad = _primary_grad(canvas, cx - 0.09 * s, arc_cy - r_arc, 0.34 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_q), grad, surface, rim_factor=0.86, shadow_factor=0.90)

    d_dot = sd_circle(px, py, cx, cy + 0.145 * s, 0.027 * s)
    _paint_primary(
        canvas,
        canvas.to_px(d_dot),
        _gold_grad(canvas, cx, cy + 0.145 * s, 0.027 * s, surface),
        surface,
        rim_factor=0.82,
        shadow_factor=0.85,
    )


def _draw_crosshair(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    ring_r: float,
    tick_outer: float,
    stroke_r: float,
    dot_r: float,
    surface: str = "light",
) -> None:
    """Modern Fluent precision reticle: crisp circular ring + 4 outer ticks + center dot."""
    px, py = canvas.nx, canvas.ny
    d_ring = np.abs(sd_circle(px, py, cx, cy, ring_r)) - stroke_r
    d_left = sd_capsule(px, py, cx - tick_outer, cy, cx - ring_r, cy, stroke_r)
    d_right = sd_capsule(px, py, cx + ring_r, cy, cx + tick_outer, cy, stroke_r)
    d_top = sd_capsule(px, py, cx, cy - tick_outer, cx, cy - ring_r, stroke_r)
    d_bot = sd_capsule(px, py, cx, cy + ring_r, cx, cy + tick_outer, stroke_r)
    d_reticle = np.minimum(d_ring, np.minimum(np.minimum(d_left, d_right), np.minimum(d_top, d_bot)))

    grad = _linear_grad(canvas, cx - tick_outer, cy - tick_outer, 2.0 * tick_outer, surface)
    sh = 0.0 if canvas.size <= 32 else 0.78
    _paint_linear(canvas, canvas.to_px(d_reticle), grad, surface, rim_factor=0.84, shadow_factor=sh)

    d_dot = sd_circle(px, py, cx, cy, dot_r)
    _paint_linear(canvas, canvas.to_px(d_dot), grad, surface, rim_factor=0.68, shadow_factor=sh * 0.85)


def _draw_ibeam(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    """Sleek modern slender Fluent I-beam with graceful minimal serifs (zero bubble bloat)."""
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    half_h = 0.215 * s
    serif_w = 0.088 * s
    r_stem = 0.017 * s
    r_serif = 0.015 * s

    d_stem = sd_capsule(px, py, cx, cy - half_h + 0.008 * s, cx, cy + half_h - 0.008 * s, r_stem)
    d_top_l = sd_capsule(px, py, cx, cy - half_h + 0.010 * s, cx - serif_w, cy - half_h - 0.006 * s, r_serif)
    d_top_r = sd_capsule(px, py, cx, cy - half_h + 0.010 * s, cx + serif_w, cy - half_h - 0.006 * s, r_serif)
    d_bot_l = sd_capsule(px, py, cx, cy + half_h - 0.010 * s, cx - serif_w, cy + half_h + 0.006 * s, r_serif)
    d_bot_r = sd_capsule(px, py, cx, cy + half_h - 0.010 * s, cx + serif_w, cy + half_h + 0.006 * s, r_serif)
    d_ser = np.minimum(np.minimum(d_top_l, d_top_r), np.minimum(d_bot_l, d_bot_r))
    d_all = smin(d_stem, d_ser, 0.012 * s)

    grad = _linear_grad(canvas, cx - serif_w, cy - half_h, 2.2 * half_h, surface)
    _paint_linear(canvas, canvas.to_px(d_all), grad, surface, rim_factor=0.92, shadow_factor=0.80)


def _draw_nwpen(
    canvas: Canvas,
    nib_x: float,
    nib_y: float,
    *,
    length: float = 0.36,
    width_r: float = 0.032,
    show_sparkle: bool = False,
    surface: str = "light",
) -> None:
    """Sleek modern tilted stylus pen with crisp tapered tip and amethyst collar accent."""
    sp = get_surface_palette(surface)
    px, py = canvas.nx, canvas.ny
    inv_s2 = 1.0 / math.sqrt(2.0)
    dx = px - nib_x
    dy = py - nib_y
    ax = (dx - dy) * inv_s2
    ay = (dx + dy) * inv_s2

    nib_r = max(0.015, width_r * 0.42)
    nib_len = length * 0.22
    d_nib = sd_rounded_triangle(
        ax,
        ay,
        (nib_r * 1.05, 0.0),
        (nib_len, -width_r * 0.90),
        (nib_len, width_r * 0.90),
        nib_r,
    )
    d_body = sd_capsule(ax, ay, nib_len, 0.0, length, 0.0, width_r)
    d_pen = smin(d_nib, d_body, nib_r * 0.48)

    grad = _primary_grad(canvas, nib_x, nib_y - length * inv_s2, length * 1.2, surface)
    _paint_primary(canvas, canvas.to_px(d_pen), grad, surface, rim_factor=0.96, shadow_factor=0.95)

    # Crisp amethyst collar band near upper grip
    band_a = length * 0.64
    band_b = length * 0.74
    d_band = sd_capsule(ax, ay, band_a, 0.0, band_b, 0.0, width_r * 0.72)
    canvas.paint_mask(canvas.to_px(d_band), sp.accent_band, alpha=0.92)

    # Subtle glowing stylus tip dot
    d_nib_dot = sd_circle(ax, ay, nib_r * 1.35, 0.0, nib_r * 0.42)
    canvas.paint_mask(canvas.to_px(d_nib_dot), sp.sparkle_c0, alpha=0.95)

    if show_sparkle:
        sx = nib_x + (length + 0.05) * inv_s2 - 0.10
        sy = nib_y - (length + 0.05) * inv_s2 + 0.02
        sr = 0.062
        sparkle_layer(
            canvas,
            sx,
            sy,
            sr,
            fill_color=_gold_grad(canvas, sx, sy, sr, surface),
            rim_w=_stroke_rim_w(canvas.size, factor=0.72),
            surface=surface,
        )


def _draw_no_badge(canvas: Canvas, cx: float, cy: float, *, radius: float, thickness: float, surface: str = "light") -> None:
    """Clean modern Fluent prohibition ring + diagonal slash (zero chalky outer blob)."""
    px, py = canvas.nx, canvas.ny
    d_ring = np.abs(sd_circle(px, py, cx, cy, radius)) - thickness
    slash_off = radius * 0.68
    d_slash = sd_capsule(px, py, cx - slash_off, cy - slash_off, cx + slash_off, cy + slash_off, thickness * 0.88)
    d_no = smin(d_ring, d_slash, thickness * 0.40)
    _paint_primary(canvas, canvas.to_px(d_no), _no_grad(canvas, cx, cy, radius, surface), surface, rim_factor=0.95, shadow_factor=1.0)


def _open_chevron_arrow_sdf(
    lx: np.ndarray,
    ly: np.ndarray,
    *,
    tip_y: float,
    inner_y: float,
    wing_w: float,
    wing_h: float,
    stroke_r: float,
) -> np.ndarray:
    """Single sleek modern Windows 11 open rounded V-chevron arrow pointing toward -Y."""
    d_stem = sd_capsule(lx, ly, 0.0, -tip_y + stroke_r * 0.45, 0.0, -inner_y, stroke_r)
    d_left = sd_capsule(lx, ly, 0.0, -tip_y, -wing_w, -tip_y + wing_h, stroke_r)
    d_right = sd_capsule(lx, ly, 0.0, -tip_y, wing_w, -tip_y + wing_h, stroke_r)
    return np.minimum(d_stem, np.minimum(d_left, d_right))


def _draw_resize_arrows(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    outer_tip: float,
    inner_gap: float,
    wing_w: float,
    wing_h: float,
    stroke_r: float,
    angle: float,
    surface: str = "light",
) -> None:
    """Modern separated open-chevron double arrows (↑ ↓ / ← → / ↖ ↘ / ↗ ↙)."""
    lx, ly = _rotate_local(canvas.nx, canvas.ny, cx, cy, angle)
    d_top = _open_chevron_arrow_sdf(
        lx,
        ly,
        tip_y=outer_tip,
        inner_y=inner_gap,
        wing_w=wing_w,
        wing_h=wing_h,
        stroke_r=stroke_r,
    )
    d_bot = _open_chevron_arrow_sdf(
        lx,
        -ly,
        tip_y=outer_tip,
        inner_y=inner_gap,
        wing_w=wing_w,
        wing_h=wing_h,
        stroke_r=stroke_r,
    )
    d_both = np.minimum(d_top, d_bot)
    grad = _linear_grad(canvas, cx - outer_tip, cy - outer_tip, 2.2 * outer_tip, surface)
    _paint_linear(canvas, canvas.to_px(d_both), grad, surface, rim_factor=0.90, shadow_factor=0.85)


def _draw_size_all(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    outer_tip: float,
    inner_gap: float,
    wing_w: float,
    wing_h: float,
    stroke_r: float,
    surface: str = "light",
) -> None:
    """Modern 4-way separated open-chevron Move cursor with crystal-clear diagonal pockets."""
    px, py = canvas.nx, canvas.ny
    dx = px - cx
    dy = py - cy
    d_n = _open_chevron_arrow_sdf(dx, dy, tip_y=outer_tip, inner_y=inner_gap, wing_w=wing_w, wing_h=wing_h, stroke_r=stroke_r)
    d_s = _open_chevron_arrow_sdf(dx, -dy, tip_y=outer_tip, inner_y=inner_gap, wing_w=wing_w, wing_h=wing_h, stroke_r=stroke_r)
    d_w = _open_chevron_arrow_sdf(dy, dx, tip_y=outer_tip, inner_y=inner_gap, wing_w=wing_w, wing_h=wing_h, stroke_r=stroke_r)
    d_e = _open_chevron_arrow_sdf(dy, -dx, tip_y=outer_tip, inner_y=inner_gap, wing_w=wing_w, wing_h=wing_h, stroke_r=stroke_r)
    d_all = np.minimum(np.minimum(d_n, d_s), np.minimum(d_w, d_e))

    grad = _linear_grad(canvas, cx - outer_tip, cy - outer_tip, 2.2 * outer_tip, surface)
    sh = 0.0 if canvas.size <= 32 else 0.82
    _paint_linear(canvas, canvas.to_px(d_all), grad, surface, rim_factor=0.84, shadow_factor=sh)


def _draw_up_arrow(
    canvas: Canvas,
    tip_x: float,
    tip_y: float,
    *,
    height: float,
    wing_w: float,
    wing_h: float,
    stroke_r: float,
    surface: str = "light",
) -> None:
    """Modern slender vertical stem + crisp open V-chevron Alternate-select up arrow."""
    px, py = canvas.nx, canvas.ny
    top_y = tip_y + stroke_r
    bot_y = tip_y + height - stroke_r
    d_stem = sd_capsule(px, py, tip_x, top_y + stroke_r * 0.4, tip_x, bot_y, stroke_r)
    d_left = sd_capsule(px, py, tip_x, top_y, tip_x - wing_w, top_y + wing_h, stroke_r)
    d_right = sd_capsule(px, py, tip_x, top_y, tip_x + wing_w, top_y + wing_h, stroke_r)
    d_arr = np.minimum(d_stem, np.minimum(d_left, d_right))

    grad = _linear_grad(canvas, tip_x - wing_w, tip_y, height * 1.25, surface)
    _paint_linear(canvas, canvas.to_px(d_arr), grad, surface, rim_factor=0.92, shadow_factor=0.85)


def _draw_hand(
    canvas: Canvas,
    tip_x: float,
    tip_y: float,
    *,
    scale: float = 1.0,
    surface: str = "light",
    show_cuff: bool = True,
) -> None:
    """Sleek modern Windows 11 Fluent pointing hand silhouette (smooth organic palm, no boxy creases)."""
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    r_idx = 0.031 * s
    idx_top_y = tip_y + r_idx

    # Clean slender index finger extending down into palm
    d_idx = sd_capsule(px, py, tip_x, idx_top_y, tip_x, idx_top_y + 0.245 * s, r_idx)

    # Compact smoothly-tucked folded knuckles stepping gracefully downward
    d_mid = sd_capsule(px, py, tip_x + 0.064 * s, idx_top_y + 0.132 * s, tip_x + 0.062 * s, idx_top_y + 0.248 * s, r_idx * 0.96)
    d_rng = sd_capsule(px, py, tip_x + 0.122 * s, idx_top_y + 0.150 * s, tip_x + 0.118 * s, idx_top_y + 0.258 * s, r_idx * 0.94)
    d_pnk = sd_capsule(px, py, tip_x + 0.174 * s, idx_top_y + 0.176 * s, tip_x + 0.164 * s, idx_top_y + 0.270 * s, r_idx * 0.88)

    # Graceful angled thumb emerging naturally from palm side
    d_thumb = sd_capsule(px, py, tip_x - 0.082 * s, idx_top_y + 0.184 * s, tip_x - 0.008 * s, idx_top_y + 0.285 * s, r_idx * 0.98)

    # Smooth rounded ergonomic palm (ellipse + gentle rounded wrist heel, zero boxy rectangle corners!)
    d_palm_core = sd_ellipse(px, py, tip_x + 0.080 * s, idx_top_y + 0.282 * s, 0.118 * s, 0.104 * s)
    d_wrist = sd_rounded_box(px, py, tip_x + 0.072 * s, idx_top_y + 0.338 * s, 0.088 * s, 0.044 * s, 0.040 * s)

    d_fingers = smin(d_idx, smin(d_mid, smin(d_rng, d_pnk, 0.018 * s), 0.018 * s), 0.020 * s)
    d_palm = smin(d_palm_core, d_wrist, 0.032 * s)
    d_hand = smin(smin(d_fingers, d_thumb, 0.026 * s), d_palm, 0.030 * s)

    grad = _primary_grad(canvas, tip_x - 0.09 * s, tip_y, 0.50 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_hand), grad, surface, rim_factor=0.92, shadow_factor=1.0)

    if show_cuff:
        # Subtle delicate amethyst micro-accent near wrist base
        d_cuff = sd_capsule(px, py, tip_x + 0.025 * s, idx_top_y + 0.348 * s, tip_x + 0.118 * s, idx_top_y + 0.348 * s, 0.012 * s)
        canvas.paint_mask(canvas.to_px(d_cuff), sp.accent_band, alpha=0.82)


def _draw_pin_badge(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    """Crisp modern Fluent location-pin badge perched beside pointing Hand."""
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    head_r = 0.078 * s
    head_cy = cy - 0.032 * s
    tip_r = 0.016 * s

    d_head = sd_circle(px, py, cx, head_cy, head_r)
    d_tail = sd_rounded_triangle(
        px,
        py,
        (cx, cy + 0.098 * s),
        (cx - head_r * 0.72, head_cy + head_r * 0.25),
        (cx + head_r * 0.72, head_cy + head_r * 0.25),
        tip_r,
    )
    d_pin = smin(d_head, d_tail, 0.012 * s)
    grad = _primary_grad(canvas, cx - head_r, head_cy - head_r, 0.26 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_pin), grad, surface, rim_factor=0.80, shadow_factor=0.85)

    # Crisp amethyst inner ring dot
    d_dot = sd_circle(px, py, cx, head_cy, head_r * 0.42)
    canvas.paint_mask(canvas.to_px(d_dot), sp.pin_core_bg, alpha=0.96)


def _draw_person_badge(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    """Crisp modern Fluent person badge perched beside pointing Hand."""
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny

    head_cy = cy - 0.045 * s
    head_r = 0.048 * s
    body_cy = cy + 0.056 * s
    d_body = sd_rounded_box(px, py, cx, body_cy, 0.088 * s, 0.042 * s, 0.038 * s)
    grad_b = _primary_grad(canvas, cx - 0.09 * s, body_cy - 0.04 * s, 0.20 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_body), grad_b, surface, rim_factor=0.78, shadow_factor=0.82)

    d_collar = sd_ellipse(px, py, cx, body_cy + 0.008 * s, 0.046 * s, 0.016 * s)
    canvas.paint_mask(canvas.to_px(d_collar), sp.accent_band, alpha=0.88)

    d_head = sd_circle(px, py, cx, head_cy, head_r)
    grad_h = _primary_grad(canvas, cx - head_r, head_cy - head_r, 0.14 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_head), grad_h, surface, rim_factor=0.78, shadow_factor=0.82)


# ---------------------------------------------------------------------------
# Curved Gemini sparkle swirl & vortex animations (crisp 2-layer + soft shadow)
# ---------------------------------------------------------------------------


def _draw_sparkle_swirl(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    orbit_r: float,
    theta: float,
    pulse: float,
    star_scale: float = 1.0,
    surface: str = "light",
    count: int = 2,
) -> None:
    sp = get_surface_palette(surface)
    rim_w = _stroke_rim_w(canvas.size, factor=0.74)

    arc_specs = (
        (theta - 1.18, 1.18, sp.sparkle_c1, 0.94),
        (theta + math.pi - 1.18, 1.18, sp.sparkle_c2, 0.94),
    )
    for start_a, sweep_a, color_hex, alpha in arc_specs:
        d_arc = sd_ring_arc(canvas.nx, canvas.ny, cx, cy, orbit_r, 0.016 * star_scale, start_a, sweep_a)
        canvas.paint_sdf_element(
            canvas.to_px(d_arc),
            color_hex,
            alpha=alpha,
            rim_w=rim_w,
            halo_w=0.0,
            rim_color=sp.rim,
            halo_color=sp.halo,
            halo_alpha=0.0,
            shadow_alpha=sp.shadow_alpha * 0.75,
            shadow_color=sp.shadow_color,
        )

    if count == 2:
        orb_specs = ((0.0, 0.088, "gemini"), (math.pi, 0.068, "gold"))
    else:
        orb_specs = ((0.0, 0.082, "gemini"), (2.0 * math.pi / 3.0, 0.064, "gold"), (4.0 * math.pi / 3.0, 0.070, "rose"))

    for phase, r_out, mode in orb_specs:
        ang = theta + phase
        sx = cx + orbit_r * math.cos(ang)
        sy = cy + orbit_r * math.sin(ang)
        r_dyn = r_out * star_scale * (0.93 + 0.12 * pulse)
        fill = (
            _gemini_grad(canvas, sx, sy, r_dyn, surface)
            if mode == "gemini"
            else (_gold_grad(canvas, sx, sy, r_dyn, surface) if mode == "gold" else sp.sparkle_c2)
        )
        sparkle_layer(
            canvas,
            sx,
            sy,
            r_dyn,
            fill_color=fill,
            angle=ang * 0.5,
            halo=True,
            rim_w=rim_w,
            halo_w=0.0,
            concavity=0.020,
            surface=surface,
        )


def _draw_sparkle_vortex(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    theta: float,
    pulse: float,
    with_companion_core: bool,
    surface: str = "light",
) -> None:
    sp = get_surface_palette(surface)
    rim_fac = 0.62 if (surface == "light" and canvas.size <= 32) else 0.78
    rim_w = _stroke_rim_w(canvas.size, factor=rim_fac)
    ring_r = 0.345 if with_companion_core else 0.315

    arm_colors = (sp.sparkle_c0, sp.sparkle_c1, sp.sparkle_c2) if surface == "dark" else (sp.sparkle_c0, sp.gold_c1, sp.sparkle_c2)
    for idx, col in enumerate(arm_colors):
        base_ang = theta + idx * (2.0 * math.pi / 3.0)
        d_arc = sd_ring_arc(canvas.nx, canvas.ny, cx, cy, ring_r, 0.025, base_ang - 0.74, 1.00)
        canvas.paint_sdf_element(
            canvas.to_px(d_arc),
            col,
            alpha=0.98,
            rim_w=rim_w,
            halo_w=0.0,
            rim_color=sp.rim,
            halo_color=sp.halo,
            halo_alpha=0.0,
            shadow_alpha=sp.shadow_alpha * 0.85,
            shadow_color=sp.shadow_color,
        )

        sx = cx + ring_r * math.cos(base_ang + 0.30)
        sy = cy + ring_r * math.sin(base_ang + 0.30)
        r_out = 0.094 * (0.93 + 0.12 * pulse)
        fill = (
            _gemini_grad(canvas, sx, sy, r_out, surface)
            if idx == 0
            else (_gold_grad(canvas, sx, sy, r_out, surface) if idx == 1 else col)
        )
        sparkle_layer(
            canvas,
            sx,
            sy,
            r_out,
            fill_color=fill,
            angle=base_ang,
            halo=True,
            rim_w=rim_w,
            halo_w=0.0,
            concavity=0.020,
            surface=surface,
        )

    if not with_companion_core:
        core_r = 0.215 * (0.94 + 0.08 * pulse)
        core_rim_fac = 0.68 if (surface == "light" and canvas.size <= 32) else 0.88
        sparkle_layer(
            canvas,
            cx,
            cy,
            core_r,
            fill_color=_gemini_grad(canvas, cx, cy, core_r, surface),
            angle=theta * 0.5,
            halo=True,
            rim_w=_stroke_rim_w(canvas.size, factor=core_rim_fac),
            halo_w=0.0,
            concavity=0.020,
            surface=surface,
        )


# ---------------------------------------------------------------------------
# Curated motion timelines (30 FPS & 60 FPS dual-rate support)
# ---------------------------------------------------------------------------


def build_role_timeline(theme: str, role: str, *, fps: int = BASE_FPS) -> MotionTimeline | None:
    family, _ = theme_parts(theme)

    if family == "Pure-Sparkle":
        if role == "Arrow":
            return build_sparkle_idle_timeline(rest_jiffies=96, fps=fps)
        if role == "AppStarting":
            return build_swirl_timeline(n_frames=30, companion_sway=False, fps=fps)
        if role == "Wait":
            return build_vortex_timeline(n_frames=32, vortex_morph=1.0, fps=fps)
        if role == "Hand":
            return build_sparkle_hand_timeline(rest_jiffies=58, fps=fps)
        return None

    # Soft-Companion: 6 curated animated roles, 11 crisp steady roles
    if role == "Arrow":
        return build_idle_blink_timeline(rest_jiffies=84, breathe_amp=0.024, fps=fps)
    if role == "Help":
        return build_curious_tilt_timeline(rest_jiffies=58, hold_jiffies=22, tilt_rad=0.12, fps=fps)
    if role == "AppStarting":
        return build_swirl_timeline(n_frames=30, companion_sway=True, fps=fps)
    if role == "Wait":
        return build_vortex_timeline(n_frames=32, vortex_morph=1.0, fps=fps)
    if role == "No":
        return build_hiss_timeline(rest_jiffies=44, peak_jiffies=16, fps=fps)
    if role == "Hand":
        return build_excited_bounce_timeline(rest_jiffies=48, bounce_dy=-0.022, fps=fps)
    return None


def _draw_static_primary(canvas: Canvas, theme: str, role: str) -> None:
    family, surface = theme_parts(theme)

    if family == "Soft-Companion":
        if role == "Arrow":
            render_pointer(canvas, tip=(0.082, 0.070), scale=0.86, surface=surface)
            return
        if role == "Help":
            render_pointer(canvas, tip=(0.082, 0.070), scale=0.80, surface=surface)
            _draw_help_badge(canvas, 0.565, 0.225, scale=0.86, surface=surface)
            return
        if role == "AppStarting":
            render_pointer(canvas, tip=(0.082, 0.070), scale=0.82, surface=surface)
            return
        if role == "Wait":
            return
        if role == "Crosshair":
            _draw_crosshair(canvas, 0.34, 0.34, ring_r=0.192, tick_outer=0.268, stroke_r=0.015, dot_r=0.016, surface=surface)
            return
        if role == "IBeam":
            _draw_ibeam(canvas, 0.34, 0.34, scale=0.88, surface=surface)
            return
        if role == "NWPen":
            _draw_nwpen(canvas, 0.14, 0.52, length=0.35, width_r=0.032, show_sparkle=False, surface=surface)
            return
        if role == "No":
            _draw_no_badge(canvas, 0.32, 0.32, radius=0.195, thickness=0.026, surface=surface)
            return
        if role == "SizeNS":
            _draw_resize_arrows(canvas, 0.34, 0.34, outer_tip=0.244, inner_gap=0.056, wing_w=0.074, wing_h=0.068, stroke_r=0.018, angle=0.0, surface=surface)
            return
        if role == "SizeWE":
            _draw_resize_arrows(canvas, 0.34, 0.34, outer_tip=0.244, inner_gap=0.056, wing_w=0.074, wing_h=0.068, stroke_r=0.018, angle=math.pi * 0.5, surface=surface)
            return
        if role == "SizeNWSE":
            _draw_resize_arrows(canvas, 0.34, 0.34, outer_tip=0.248, inner_gap=0.058, wing_w=0.074, wing_h=0.068, stroke_r=0.018, angle=-math.pi * 0.25, surface=surface)
            return
        if role == "SizeNESW":
            _draw_resize_arrows(canvas, 0.34, 0.34, outer_tip=0.248, inner_gap=0.058, wing_w=0.074, wing_h=0.068, stroke_r=0.018, angle=math.pi * 0.25, surface=surface)
            return
        if role == "SizeAll":
            _draw_size_all(canvas, 0.34, 0.34, outer_tip=0.275, inner_gap=0.056, wing_w=0.066, wing_h=0.062, stroke_r=0.016, surface=surface)
            return
        if role == "UpArrow":
            _draw_up_arrow(canvas, 0.34, 0.12, height=0.42, wing_w=0.095, wing_h=0.090, stroke_r=0.019, surface=surface)
            return
        if role == "Hand":
            _draw_hand(canvas, 0.25, 0.10, scale=0.84, surface=surface)
            return
        if role == "Pin":
            _draw_hand(canvas, 0.25, 0.10, scale=0.80, surface=surface, show_cuff=False)
            _draw_pin_badge(canvas, 0.585, 0.215, scale=0.92, surface=surface)
            return
        if role == "Person":
            _draw_hand(canvas, 0.25, 0.10, scale=0.80, surface=surface, show_cuff=False)
            _draw_person_badge(canvas, 0.585, 0.220, scale=0.92, surface=surface)
            return

    # Pure-Sparkle family
    if role == "Arrow":
        render_pointer(canvas, tip=(0.11, 0.09), scale=1.18, surface=surface)
        return
    if role == "Help":
        render_pointer(canvas, tip=(0.09, 0.08), scale=1.08, surface=surface)
        _draw_help_badge(canvas, 0.69, 0.55, scale=1.24, surface=surface)
        return
    if role == "AppStarting":
        render_pointer(canvas, tip=(0.09, 0.08), scale=1.08, surface=surface)
        return
    if role == "Wait":
        return
    if role == "Crosshair":
        _draw_crosshair(canvas, 0.50, 0.50, ring_r=0.220, tick_outer=0.350, stroke_r=0.020, dot_r=0.026, surface=surface)
        return
    if role == "IBeam":
        _draw_ibeam(canvas, 0.50, 0.50, scale=1.42, surface=surface)
        return
    if role == "NWPen":
        _draw_nwpen(canvas, 0.18, 0.82, length=0.68, width_r=0.044, show_sparkle=True, surface=surface)
        return
    if role == "No":
        _draw_no_badge(canvas, 0.50, 0.50, radius=0.30, thickness=0.044, surface=surface)
        return
    if role == "SizeNS":
        _draw_resize_arrows(canvas, 0.50, 0.50, outer_tip=0.350, inner_gap=0.072, wing_w=0.104, wing_h=0.096, stroke_r=0.023, angle=0.0, surface=surface)
        return
    if role == "SizeWE":
        _draw_resize_arrows(canvas, 0.50, 0.50, outer_tip=0.350, inner_gap=0.072, wing_w=0.104, wing_h=0.096, stroke_r=0.023, angle=math.pi * 0.5, surface=surface)
        return
    if role == "SizeNWSE":
        _draw_resize_arrows(canvas, 0.50, 0.50, outer_tip=0.355, inner_gap=0.074, wing_w=0.104, wing_h=0.096, stroke_r=0.023, angle=-math.pi * 0.25, surface=surface)
        return
    if role == "SizeNESW":
        _draw_resize_arrows(canvas, 0.50, 0.50, outer_tip=0.355, inner_gap=0.074, wing_w=0.104, wing_h=0.096, stroke_r=0.023, angle=math.pi * 0.25, surface=surface)
        return
    if role == "SizeAll":
        _draw_size_all(canvas, 0.50, 0.50, outer_tip=0.368, inner_gap=0.070, wing_w=0.092, wing_h=0.086, stroke_r=0.021, surface=surface)
        return
    if role == "UpArrow":
        _draw_up_arrow(canvas, 0.50, 0.14, height=0.70, wing_w=0.145, wing_h=0.135, stroke_r=0.025, surface=surface)
        return
    if role == "Hand":
        _draw_hand(canvas, 0.36, 0.10, scale=1.35, surface=surface)
        return
    if role == "Pin":
        _draw_hand(canvas, 0.34, 0.11, scale=1.24, surface=surface, show_cuff=False)
        _draw_pin_badge(canvas, 0.745, 0.300, scale=1.36, surface=surface)
        return
    if role == "Person":
        _draw_hand(canvas, 0.34, 0.11, scale=1.24, surface=surface, show_cuff=False)
        _draw_person_badge(canvas, 0.745, 0.305, scale=1.36, surface=surface)
        return

    raise ValueError(f"Unsupported theme/role pair: {(theme, role)!r}")


def _draw_dynamic_sdf_overlay(canvas: Canvas, theme: str, role: str, pose: CompanionPose) -> None:
    """Draw dynamic SDF elements (curved Gemini sparkles, swirls, vortex arms) on `canvas`."""
    family, surface = theme_parts(theme)

    if family == "Pure-Sparkle":
        if role == "Arrow":
            hc_x, hc_y = 0.675, 0.635
            hc_r = 0.212 * (0.985 + 0.065 * pose.sparkle_pulse)
            sparkle_layer(
                canvas,
                hc_x,
                hc_y,
                hc_r,
                fill_color=_gemini_grad(canvas, hc_x, hc_y, hc_r, surface),
                angle=pose.sparkle_angle * 0.25,
                rim_w=_stroke_rim_w(canvas.size, factor=0.80),
                halo_w=0.0,
                concavity=0.020,
                surface=surface,
            )
            mc_x, mc_y = 0.815, 0.365
            mc_r = 0.092 * (0.96 + 0.14 * pose.sparkle_pulse)
            sparkle_layer(
                canvas,
                mc_x,
                mc_y,
                mc_r,
                fill_color=_gold_grad(canvas, mc_x, mc_y, mc_r, surface),
                angle=pose.sparkle_angle,
                rim_w=_stroke_rim_w(canvas.size, factor=0.68),
                halo_w=0.0,
                concavity=0.020,
                surface=surface,
            )
        elif role == "AppStarting":
            _draw_sparkle_swirl(
                canvas,
                0.67,
                0.67,
                orbit_r=0.175,
                theta=pose.sparkle_angle,
                pulse=pose.sparkle_pulse,
                star_scale=1.06,
                surface=surface,
                count=2,
            )
        elif role == "Wait":
            _draw_sparkle_vortex(
                canvas,
                0.50,
                0.50,
                theta=pose.sparkle_angle,
                pulse=pose.sparkle_pulse,
                with_companion_core=False,
                surface=surface,
            )
        elif role == "Hand":
            sr = 0.082 * (0.92 + 0.22 * pose.sparkle_pulse)
            sx, sy = 0.725, 0.195
            sparkle_layer(
                canvas,
                sx,
                sy,
                sr,
                fill_color=_gemini_grad(canvas, sx, sy, sr, surface),
                angle=pose.sparkle_angle,
                rim_w=_stroke_rim_w(canvas.size, factor=0.72),
                halo_w=0.0,
                concavity=0.020,
                surface=surface,
            )
        return

    # Soft-Companion SDF overlays (drawn behind/around avatar where appropriate)
    if role == "AppStarting":
        _draw_sparkle_swirl(
            canvas,
            0.66,
            0.66,
            orbit_r=0.255,
            theta=pose.sparkle_angle,
            pulse=pose.sparkle_pulse,
            star_scale=0.76,
            surface=surface,
            count=2,
        )
    elif role == "Wait":
        _draw_sparkle_vortex(
            canvas,
            0.50,
            0.50,
            theta=pose.sparkle_angle,
            pulse=pose.sparkle_pulse,
            with_companion_core=True,
            surface=surface,
        )
    elif role == "Help" and pose.sparkle_pulse > 0.15:
        sr = 0.056 * (0.65 + 0.35 * pose.sparkle_pulse)
        sx, sy = 0.78, 0.24
        sparkle_layer(
            canvas,
            sx,
            sy,
            sr,
            fill_color=_gold_grad(canvas, sx, sy, sr, surface),
            angle=pose.sparkle_angle,
            alpha=min(1.0, pose.sparkle_pulse),
            rim_w=_stroke_rim_w(canvas.size, factor=0.68),
            halo_w=0.0,
            surface=surface,
        )
    elif role == "Hand" and pose.sparkle_pulse > 0.15:
        sr = 0.056 * (0.65 + 0.35 * pose.sparkle_pulse)
        sx, sy = 0.76, 0.32
        sparkle_layer(
            canvas,
            sx,
            sy,
            sr,
            fill_color=_gemini_grad(canvas, sx, sy, sr, surface),
            angle=pose.sparkle_angle,
            alpha=min(1.0, pose.sparkle_pulse),
            rim_w=_stroke_rim_w(canvas.size, factor=0.68),
            halo_w=0.0,
            surface=surface,
        )


def _apply_avatar_companion(rgba: np.ndarray, theme: str, role: str, pose: CompanionPose) -> np.ndarray:
    family, surface = theme_parts(theme)
    if family != "Soft-Companion":
        return rgba

    expression = "normal"
    if role == "No":
        expression = "hiss"
    elif pose.blink >= 0.45:
        expression = "blink"

    cx, cy, ratio = (0.675, 0.675, 0.54)
    if role == "Arrow":
        cx, cy, ratio = (0.655, 0.655, 0.58)
    elif role == "AppStarting":
        cx, cy, ratio = (0.66, 0.66, 0.48)
    elif role == "Wait":
        cx, cy, ratio = (0.50, 0.50, 0.46)
    elif role == "No":
        cx, cy, ratio = (0.66, 0.66, 0.56)
    elif role in ("Crosshair", "SizeAll"):
        cx, cy, ratio = (0.695, 0.695, 0.52)

    return composite_avatar(
        rgba,
        expression=expression,
        cx=cx + pose.head_dx,
        cy=cy + pose.head_dy,
        target_ratio=ratio,
        tilt_rad=pose.tilt,
        scale_mul=pose.scale_breathe,
        surface=surface,
        hiss_pulse=pose.hiss_pulse,
    )


def render_role_frame(
    theme: str,
    role: str,
    size: int,
    pose: CompanionPose = CompanionPose(),
    *,
    supersample: int = 4,
    base_canvas: Canvas | None = None,
) -> np.ndarray:
    """Render a single (size x size) straight uint8 RGBA frame for `(theme, role, pose)`."""
    if theme not in THEME_NAMES:
        raise ValueError(f"Unknown theme {theme!r}")
    if role not in CANONICAL_ROLES:
        raise ValueError(f"Unknown role {role!r}")

    ss = _ss_for_size(size, supersample)
    canvas = Canvas(size, supersample=ss)
    if base_canvas is not None:
        canvas.buf = base_canvas.buf.copy()
    else:
        _draw_static_primary(canvas, theme, role)

    _draw_dynamic_sdf_overlay(canvas, theme, role, pose)
    rgba = canvas.to_straight_rgba()
    return _apply_avatar_companion(rgba, theme, role, pose)


def _make_static_base_cache(theme: str, role: str, sizes: tuple[int, ...], supersample: int) -> dict[int, Canvas]:
    cache: dict[int, Canvas] = {}
    for sz in sizes:
        c = Canvas(sz, supersample=_ss_for_size(sz, supersample))
        _draw_static_primary(c, theme, role)
        cache[sz] = c
    return cache


def _render_timeline_to_ani(
    theme: str,
    role: str,
    timeline: MotionTimeline,
    out_path: Path,
    *,
    supersample: int,
    base_cache: dict[int, Canvas],
    hs_map: dict[int, tuple[int, int]],
) -> None:
    timeline.validate()
    frame_cur_bytes: list[bytes] = []
    for pose in timeline.frames:
        imgs = {
            sz: render_role_frame(theme, role, sz, pose, supersample=supersample, base_canvas=base_cache[sz])
            for sz in ANI_SIZES
        }
        frame_cur_bytes.append(encode_cur(imgs, hs_map))
    write_ani(out_path, frame_cur_bytes, list(timeline.seq), list(timeline.rates), default_rate=timeline.default_rate)


def _clean_theme_subdirs(theme_dir: Path) -> None:
    theme_dir.mkdir(parents=True, exist_ok=True)
    for sub in ("Motions", "Shapes"):
        p = theme_dir / sub
        if p.is_dir():
            for old_f in p.iterdir():
                if old_f.is_file():
                    old_f.unlink()


def build_theme(
    theme: str,
    output_dir: str | Path,
    *,
    fps: int = BASE_FPS,
    supersample: int = 4,
    progress_cb: Callable[[str], None] | None = None,
) -> Path:
    """Generate a single self-contained 17-role cursor theme at the requested FPS (30 or 60)."""
    if theme not in THEME_NAMES:
        raise ValueError(f"Unknown theme {theme!r}")
    if fps not in SUPPORTED_FPS:
        raise ValueError(f"Unsupported fps={fps!r}; expected one of {SUPPORTED_FPS}")

    theme_dir = Path(output_dir)
    _clean_theme_subdirs(theme_dir)
    role_map = ROLE_FILES[theme]

    if progress_cb:
        progress_cb(f"[{theme}@{fps}fps] Normal-Still.cur")
    still_imgs = {sz: render_role_frame(theme, "Arrow", sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
    write_cur(theme_dir / "Normal-Still.cur", still_imgs, hotspots_for_sizes(theme, "Arrow", CUR_SIZES))

    for role in CANONICAL_ROLES:
        rel = role_map[role]
        timeline = build_role_timeline(theme, role, fps=fps)
        if timeline is None:
            if progress_cb:
                progress_cb(f"[{theme}@{fps}fps] {role} -> {rel}")
            imgs = {sz: render_role_frame(theme, role, sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
            write_cur(theme_dir / rel, imgs, hotspots_for_sizes(theme, role, CUR_SIZES))
        else:
            if progress_cb:
                progress_cb(f"[{theme}@{fps}fps] {role} -> {rel}")
            hs_map = hotspots_for_sizes(theme, role, ANI_SIZES)
            base_cache = _make_static_base_cache(theme, role, ANI_SIZES, supersample)
            _render_timeline_to_ani(
                theme,
                role,
                timeline,
                theme_dir / rel,
                supersample=supersample,
                base_cache=base_cache,
                hs_map=hs_map,
            )

    scheme = {
        "Theme": theme,
        "Fps": int(fps),
        "Roles": {role: role_map[role] for role in CANONICAL_ROLES},
    }
    (theme_dir / "Scheme.json").write_text(json.dumps(scheme, indent=2) + "\n", encoding="utf-8")
    return theme_dir


def build_theme_editions(
    theme: str,
    themes_root: str | Path,
    *,
    fps_modes: tuple[int, ...] = SUPPORTED_FPS,
    supersample: int = 4,
    progress_cb: Callable[[str], None] | None = None,
) -> dict[int, Path]:
    """Generate separated `themes/<fps>fps/<Theme>` editions while reusing static renders in memory."""
    if theme not in THEME_NAMES:
        raise ValueError(f"Unknown theme {theme!r}")
    for fps in fps_modes:
        if fps not in SUPPORTED_FPS:
            raise ValueError(f"Unsupported fps={fps!r}; expected subset of {SUPPORTED_FPS}")

    root = Path(themes_root)
    edition_dirs: dict[int, Path] = {}
    for fps in fps_modes:
        tdir = root / f"{fps}fps" / theme
        _clean_theme_subdirs(tdir)
        edition_dirs[fps] = tdir

    role_map = ROLE_FILES[theme]

    if progress_cb:
        progress_cb(f"[{theme}] Normal-Still.cur -> {list(fps_modes)} fps")
    still_imgs = {sz: render_role_frame(theme, "Arrow", sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
    still_bytes = encode_cur(still_imgs, hotspots_for_sizes(theme, "Arrow", CUR_SIZES))
    for tdir in edition_dirs.values():
        (tdir / "Normal-Still.cur").write_bytes(still_bytes)

    for role in CANONICAL_ROLES:
        rel = role_map[role]
        probe_timeline = build_role_timeline(theme, role, fps=fps_modes[0])
        if probe_timeline is None:
            if progress_cb:
                progress_cb(f"[{theme}] {role} -> {rel} (static)")
            imgs = {sz: render_role_frame(theme, role, sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
            cur_bytes = encode_cur(imgs, hotspots_for_sizes(theme, role, CUR_SIZES))
            for tdir in edition_dirs.values():
                dst = tdir / rel
                dst.parent.mkdir(parents=True, exist_ok=True)
                dst.write_bytes(cur_bytes)
            continue

        hs_map = hotspots_for_sizes(theme, role, ANI_SIZES)
        base_cache = _make_static_base_cache(theme, role, ANI_SIZES, supersample)
        for fps in fps_modes:
            timeline = build_role_timeline(theme, role, fps=fps)
            assert timeline is not None
            if progress_cb:
                progress_cb(f"[{theme}@{fps}fps] {role} -> {rel}")
            _render_timeline_to_ani(
                theme,
                role,
                timeline,
                edition_dirs[fps] / rel,
                supersample=supersample,
                base_cache=base_cache,
                hs_map=hs_map,
            )

    for fps, tdir in edition_dirs.items():
        scheme = {
            "Theme": theme,
            "Fps": int(fps),
            "Roles": {role: role_map[role] for role in CANONICAL_ROLES},
        }
        (tdir / "Scheme.json").write_text(json.dumps(scheme, indent=2) + "\n", encoding="utf-8")

    return edition_dirs
