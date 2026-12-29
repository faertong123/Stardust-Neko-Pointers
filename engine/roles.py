"""17-role Windows cursor composer for 4 v3 Stardust-Neko-Pointers themes (Light & Dark)."""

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
    sd_gemini_sparkle,
    sd_ring_arc,
    sd_rounded_box,
    sd_rounded_triangle,
    smin,
    sparkle_layer,
)
from engine.motion import (
    JIFFIES_PER_FRAME,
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
    "UpArrow": (0.34, 0.14),
    "Hand": (0.26, 0.10),
    "Pin": (0.34, 0.56),
    "Person": (0.34, 0.34),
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
    "UpArrow": (0.50, 0.12),
    "Hand": (0.36, 0.10),
    "Pin": (0.50, 0.84),
    "Person": (0.50, 0.36),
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
    return max(0.65, 0.88 * (float(size) / 32.0) * factor)


def _stroke_halo_w(size: int, factor: float = 1.0) -> float:
    return max(0.55, 0.74 * (float(size) / 32.0) * factor)


def _primary_grad(canvas: Canvas, origin_x: float, origin_y: float, span: float, surface: str) -> np.ndarray:
    sp = get_surface_palette(surface)
    t = np.clip((canvas.nx - origin_x + canvas.ny - origin_y) / max(1e-4, span), 0.0, 1.0)
    return rgb_grad(sp.fill_start, sp.fill_end, t)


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


def _paint_primary(canvas: Canvas, d_px: np.ndarray, fill: np.ndarray, surface: str, *, rim_factor: float = 1.0, halo_factor: float = 1.0) -> None:
    sp = get_surface_palette(surface)
    canvas.paint_sdf_element(
        d_px,
        fill,
        rim_w=_stroke_rim_w(canvas.size, factor=rim_factor),
        halo_w=_stroke_halo_w(canvas.size, factor=halo_factor),
        rim_color=sp.rim,
        halo_color=sp.halo,
        halo_alpha=sp.halo_alpha,
        companion=False,
    )


# ---------------------------------------------------------------------------
# Soft-rounded v3 primary glyph renderers (surface-aware Light & Dark)
# ---------------------------------------------------------------------------


def _draw_help_badge(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    r_arc = 0.078 * s
    thick = 0.022 * s
    arc_cy = cy - 0.076 * s

    start_a = -math.pi * 0.96
    sweep_a = math.pi * 1.22
    end_a = start_a + sweep_a
    d_hook = sd_ring_arc(px, py, cx, arc_cy, r_arc, thick, start_angle=start_a, sweep_angle=sweep_a)
    hx = cx + r_arc * math.cos(end_a)
    hy = arc_cy + r_arc * math.sin(end_a)
    d_neck = sd_capsule(px, py, hx, hy, cx, cy + 0.024 * s, thick)
    d_stem = sd_capsule(px, py, cx, cy + 0.024 * s, cx, cy + 0.044 * s, thick)
    d_q = smin(d_hook, smin(d_neck, d_stem, 0.010 * s), 0.010 * s)

    grad = _primary_grad(canvas, cx - 0.09 * s, arc_cy - r_arc, 0.34 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_q), grad, surface, rim_factor=0.82, halo_factor=0.88)

    d_dot = sd_circle(px, py, cx, cy + 0.148 * s, 0.026 * s)
    _paint_primary(
        canvas,
        canvas.to_px(d_dot),
        _gold_grad(canvas, cx, cy + 0.148 * s, 0.026 * s, surface),
        surface,
        rim_factor=0.80,
        halo_factor=0.85,
    )


def _draw_crosshair(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    arm_inner: float,
    arm_outer: float,
    arm_r: float,
    dot_r: float,
    surface: str = "light",
) -> None:
    px, py = canvas.nx, canvas.ny
    d_left = sd_capsule(px, py, cx - arm_outer, cy, cx - arm_inner, cy, arm_r)
    d_right = sd_capsule(px, py, cx + arm_inner, cy, cx + arm_outer, cy, arm_r)
    d_top = sd_capsule(px, py, cx, cy - arm_outer, cx, cy - arm_inner, arm_r)
    d_bot = sd_capsule(px, py, cx, cy + arm_inner, cx, cy + arm_outer, arm_r)
    d_arms = np.minimum(np.minimum(d_left, d_right), np.minimum(d_top, d_bot))

    grad = _primary_grad(canvas, cx - arm_outer, cy - arm_outer, 2.0 * arm_outer, surface)
    _paint_primary(canvas, canvas.to_px(d_arms), grad, surface, rim_factor=0.92, halo_factor=0.92)

    d_dot = sd_circle(px, py, cx, cy, dot_r)
    _paint_primary(canvas, canvas.to_px(d_dot), _gemini_grad(canvas, cx, cy, dot_r, surface), surface, rim_factor=0.80, halo_factor=0.82)


def _draw_ibeam(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    half_h = 0.210 * s
    serif_w = 0.096 * s
    r_stem = 0.020 * s
    r_serif = 0.018 * s

    d_stem = sd_capsule(px, py, cx, cy - half_h, cx, cy + half_h, r_stem)
    d_top_l = sd_capsule(px, py, cx, cy - half_h + 0.008 * s, cx - serif_w, cy - half_h - 0.012 * s, r_serif)
    d_top_r = sd_capsule(px, py, cx, cy - half_h + 0.008 * s, cx + serif_w, cy - half_h - 0.012 * s, r_serif)
    d_bot_l = sd_capsule(px, py, cx, cy + half_h - 0.008 * s, cx - serif_w, cy + half_h + 0.012 * s, r_serif)
    d_bot_r = sd_capsule(px, py, cx, cy + half_h - 0.008 * s, cx + serif_w, cy + half_h + 0.012 * s, r_serif)
    d_ser = np.minimum(np.minimum(d_top_l, d_top_r), np.minimum(d_bot_l, d_bot_r))
    d_all = smin(d_stem, d_ser, 0.018 * s)

    grad = _primary_grad(canvas, cx - serif_w, cy - half_h, 2.2 * half_h, surface)
    _paint_primary(canvas, canvas.to_px(d_all), grad, surface, rim_factor=0.95, halo_factor=0.95)

    d_tick = sd_capsule(px, py, cx - 0.036 * s, cy, cx + 0.036 * s, cy, 0.011 * s)
    canvas.paint_mask(canvas.to_px(d_tick), sp.accent_band, alpha=0.82)


def _draw_nwpen(
    canvas: Canvas,
    nib_x: float,
    nib_y: float,
    *,
    length: float = 0.36,
    width_r: float = 0.044,
    show_sparkle: bool = False,
    surface: str = "light",
) -> None:
    sp = get_surface_palette(surface)
    px, py = canvas.nx, canvas.ny
    inv_s2 = 1.0 / math.sqrt(2.0)
    dx = px - nib_x
    dy = py - nib_y
    ax = (dx - dy) * inv_s2
    ay = (dx + dy) * inv_s2

    nib_r = max(0.022, width_r * 0.50)
    nib_len = length * 0.25
    d_nib = sd_rounded_triangle(ax, ay, (nib_r * 1.15, 0.0), (nib_len, -width_r * 0.85), (nib_len, width_r * 0.85), nib_r)
    d_body = sd_capsule(ax, ay, nib_len, 0.0, length, 0.0, width_r)
    d_pen = smin(d_nib, d_body, nib_r * 0.55)

    grad = _primary_grad(canvas, nib_x, nib_y - length * inv_s2, length * 1.2, surface)
    _paint_primary(canvas, canvas.to_px(d_pen), grad, surface, rim_factor=0.98, halo_factor=0.98)

    d_band = sd_capsule(ax, ay, nib_len + 0.025, 0.0, nib_len + 0.082, 0.0, width_r * 0.72)
    canvas.paint_mask(canvas.to_px(d_band), sp.accent_band, alpha=0.92)

    d_nib_dot = sd_circle(ax, ay, nib_r * 1.55, 0.0, nib_r * 0.45)
    canvas.paint_mask(canvas.to_px(d_nib_dot), sp.sparkle_c0, alpha=0.95)

    if show_sparkle:
        sx = nib_x + (length + 0.07) * inv_s2 - 0.10
        sy = nib_y - (length + 0.07) * inv_s2 + 0.02
        sr = 0.068
        sparkle_layer(
            canvas,
            sx,
            sy,
            sr,
            fill_color=_gold_grad(canvas, sx, sy, sr, surface),
            rim_w=_stroke_rim_w(canvas.size, factor=0.72),
            halo_w=_stroke_halo_w(canvas.size, factor=0.78),
            surface=surface,
        )


def _draw_no_badge(canvas: Canvas, cx: float, cy: float, *, radius: float, thickness: float, surface: str = "light") -> None:
    px, py = canvas.nx, canvas.ny
    d_ring = np.abs(sd_circle(px, py, cx, cy, radius)) - thickness
    slash_off = radius * 0.68
    d_slash = sd_capsule(px, py, cx - slash_off, cy - slash_off, cx + slash_off, cy + slash_off, thickness * 0.88)
    d_no = smin(d_ring, d_slash, thickness * 0.45)
    # Slightly stronger pearl outer halo on No so dark-desktop legibility passes cleanly at 32px
    _paint_primary(canvas, canvas.to_px(d_no), _no_grad(canvas, cx, cy, radius, surface), surface, rim_factor=0.95, halo_factor=1.45)


def _double_arrow_sdf(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    *,
    half_len: float,
    head_len: float,
    head_w: float,
    shaft_r: float,
    tip_r: float,
    angle: float,
) -> np.ndarray:
    lx, ly = _rotate_local(px, py, cx, cy, angle)
    shaft_end = max(0.01, half_len - head_len * 0.72)
    d_shaft = sd_capsule(lx, ly, 0.0, -shaft_end, 0.0, shaft_end, shaft_r)

    tip_off = half_len - tip_r
    base_y = half_len - head_len
    d_top = sd_rounded_triangle(lx, ly, (0.0, -tip_off), (-head_w + tip_r, -base_y), (head_w - tip_r, -base_y), tip_r)
    d_bot = sd_rounded_triangle(lx, ly, (0.0, tip_off), (-head_w + tip_r, base_y), (head_w - tip_r, base_y), tip_r)
    return smin(d_shaft, np.minimum(d_top, d_bot), tip_r * 0.50)


def _draw_double_arrow(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    half_len: float,
    head_len: float,
    head_w: float,
    shaft_r: float,
    tip_r: float,
    angle: float,
    center_dot: bool = False,
    surface: str = "light",
) -> None:
    sp = get_surface_palette(surface)
    d_arr = _double_arrow_sdf(
        canvas.nx,
        canvas.ny,
        cx,
        cy,
        half_len=half_len,
        head_len=head_len,
        head_w=head_w,
        shaft_r=shaft_r,
        tip_r=tip_r,
        angle=angle,
    )
    grad = _primary_grad(canvas, cx - half_len, cy - half_len, 2.5 * half_len, surface)
    _paint_primary(canvas, canvas.to_px(d_arr), grad, surface, rim_factor=0.95, halo_factor=0.95)
    if center_dot:
        d_dot = sd_circle(canvas.nx, canvas.ny, cx, cy, shaft_r * 0.68)
        canvas.paint_mask(canvas.to_px(d_dot), sp.accent_band, alpha=0.92)


def _draw_size_all(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    half_len: float,
    head_len: float,
    head_w: float,
    shaft_r: float,
    tip_r: float,
    surface: str = "light",
) -> None:
    sp = get_surface_palette(surface)
    px, py = canvas.nx, canvas.ny
    d_vert = _double_arrow_sdf(px, py, cx, cy, half_len=half_len, head_len=head_len, head_w=head_w, shaft_r=shaft_r, tip_r=tip_r, angle=0.0)
    d_horz = _double_arrow_sdf(px, py, cx, cy, half_len=half_len, head_len=head_len, head_w=head_w, shaft_r=shaft_r, tip_r=tip_r, angle=math.pi * 0.5)
    hub_r = shaft_r * 1.55
    d_hub = sd_rounded_box(px, py, cx, cy, hub_r, hub_r, hub_r * 0.45, angle=math.pi * 0.25)
    d_all = smin(np.minimum(d_vert, d_horz), d_hub, tip_r * 0.32)

    grad = _primary_grad(canvas, cx - half_len, cy - half_len, 2.5 * half_len, surface)
    _paint_primary(canvas, canvas.to_px(d_all), grad, surface, rim_factor=0.86, halo_factor=0.88)

    # Center curved Gemini micro-sparkle
    d_gem = sd_gemini_sparkle(px, py, cx, cy, hub_r * 0.96, concavity=0.020, tip_r_ratio=0.09)
    canvas.paint_mask(canvas.to_px(d_gem), sp.accent_band, alpha=0.95)


def _draw_up_arrow(
    canvas: Canvas,
    tip_x: float,
    tip_y: float,
    *,
    height: float,
    head_len: float,
    head_w: float,
    shaft_r: float,
    tip_r: float,
    surface: str = "light",
) -> None:
    sp = get_surface_palette(surface)
    px, py = canvas.nx, canvas.ny
    tip_cy = tip_y + tip_r
    base_y = tip_y + height * 0.42
    d_head = sd_rounded_triangle(px, py, (tip_x, tip_cy), (tip_x - head_w + tip_r, base_y), (tip_x + head_w - tip_r, base_y), tip_r)
    d_shaft = sd_capsule(px, py, tip_x, base_y - 0.02, tip_x, tip_y + height - shaft_r, shaft_r)
    d_arr = smin(d_head, d_shaft, tip_r * 0.45)

    grad = _primary_grad(canvas, tip_x - head_w, tip_y, height * 1.3, surface)
    _paint_primary(canvas, canvas.to_px(d_arr), grad, surface, rim_factor=0.96, halo_factor=0.96)

    d_dot = sd_circle(px, py, tip_x, tip_y + height * 0.72, shaft_r * 0.55)
    canvas.paint_mask(canvas.to_px(d_dot), sp.accent_band, alpha=0.90)


def _draw_hand(
    canvas: Canvas,
    tip_x: float,
    tip_y: float,
    *,
    scale: float = 1.0,
    surface: str = "light",
) -> None:
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    r_f = 0.032 * s
    idx_top_y = tip_y + r_f

    d_idx = sd_capsule(px, py, tip_x, idx_top_y, tip_x, idx_top_y + 0.255 * s, r_f)
    d_mid = sd_capsule(px, py, tip_x + 0.072 * s, idx_top_y + 0.138 * s, tip_x + 0.072 * s, idx_top_y + 0.255 * s, r_f * 0.96)
    d_rng = sd_capsule(px, py, tip_x + 0.138 * s, idx_top_y + 0.156 * s, tip_x + 0.138 * s, idx_top_y + 0.262 * s, r_f * 0.94)
    d_pnk = sd_capsule(px, py, tip_x + 0.200 * s, idx_top_y + 0.184 * s, tip_x + 0.196 * s, idx_top_y + 0.275 * s, r_f * 0.88)
    d_thumb = sd_capsule(px, py, tip_x - 0.088 * s, idx_top_y + 0.185 * s, tip_x - 0.015 * s, idx_top_y + 0.282 * s, r_f * 0.98)
    d_palm = sd_rounded_box(px, py, tip_x + 0.095 * s, idx_top_y + 0.295 * s, 0.132 * s, 0.095 * s, 0.068 * s)

    d_fingers = smin(d_idx, smin(d_mid, smin(d_rng, d_pnk, 0.018 * s), 0.018 * s), 0.018 * s)
    d_hand = smin(smin(d_fingers, d_thumb, 0.024 * s), d_palm, 0.026 * s)

    grad = _primary_grad(canvas, tip_x - 0.10 * s, tip_y, 0.55 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_hand), grad, surface, rim_factor=0.95, halo_factor=0.95)

    c_mid = sd_capsule(px, py, tip_x + 0.036 * s, idx_top_y + 0.165 * s, tip_x + 0.036 * s, idx_top_y + 0.220 * s, 0.008 * s)
    c_rng = sd_capsule(px, py, tip_x + 0.105 * s, idx_top_y + 0.180 * s, tip_x + 0.105 * s, idx_top_y + 0.226 * s, 0.008 * s)
    canvas.paint_mask(canvas.to_px(np.minimum(c_mid, c_rng)), sp.crease, alpha=sp.crease_alpha)

    d_cuff = sd_capsule(px, py, tip_x + 0.015 * s, idx_top_y + 0.365 * s, tip_x + 0.175 * s, idx_top_y + 0.365 * s, 0.016 * s)
    canvas.paint_mask(canvas.to_px(d_cuff), sp.accent_band, alpha=0.90)


def _draw_pin(canvas: Canvas, tip_x: float, tip_y: float, *, scale: float = 1.0, surface: str = "light") -> None:
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    head_r = 0.155 * s
    head_cy = tip_y - 0.245 * s
    tip_r = 0.030 * s

    d_head = sd_circle(px, py, tip_x, head_cy, head_r)
    d_tail = sd_rounded_triangle(
        px,
        py,
        (tip_x, tip_y - tip_r),
        (tip_x - head_r * 0.72, head_cy + head_r * 0.22),
        (tip_x + head_r * 0.72, head_cy + head_r * 0.22),
        tip_r,
    )
    d_pin = smin(d_head, d_tail, 0.022 * s)

    grad = _primary_grad(canvas, tip_x - head_r, head_cy - head_r, 0.55 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_pin), grad, surface, rim_factor=0.95, halo_factor=0.95)

    d_inner = sd_circle(px, py, tip_x, head_cy, head_r * 0.58)
    canvas.paint_mask(canvas.to_px(d_inner), sp.pin_core_bg)
    sparkle_layer(
        canvas,
        tip_x,
        head_cy,
        head_r * 0.48,
        fill_color=sp.pin_core_star,
        halo=False,
        concavity=0.020,
    )


def _draw_person(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    head_cy = cy - 0.020 * s
    head_r = 0.090 * s
    d_head = sd_circle(px, py, cx, head_cy, head_r)
    body_cy = cy + 0.190 * s
    d_body = sd_rounded_box(px, py, cx, body_cy, 0.155 * s, 0.082 * s, 0.072 * s)

    grad_b = _primary_grad(canvas, cx - 0.16 * s, body_cy - 0.09 * s, 0.35 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_body), grad_b, surface, rim_factor=0.92, halo_factor=0.92)

    d_collar = sd_ellipse(px, py, cx, body_cy - 0.028 * s, 0.085 * s, 0.028 * s)
    canvas.paint_mask(canvas.to_px(d_collar), sp.accent_band, alpha=0.88)

    grad_h = _primary_grad(canvas, cx - head_r, head_cy - head_r, 0.25 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_head), grad_h, surface, rim_factor=0.92, halo_factor=0.92)


# ---------------------------------------------------------------------------
# Curved Gemini sparkle swirl & vortex animations (glare-free!)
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
    rim_w = _stroke_rim_w(canvas.size, factor=0.72)
    halo_w = _stroke_halo_w(canvas.size, factor=0.78)

    # Trailing curved stardust arcs
    arc_specs = (
        (theta - 1.18, 1.18, sp.sparkle_c1, 0.90),
        (theta + math.pi - 1.18, 1.18, sp.sparkle_c2, 0.90),
    )
    for start_a, sweep_a, color_hex, alpha in arc_specs:
        d_arc = sd_ring_arc(canvas.nx, canvas.ny, cx, cy, orbit_r, 0.015 * star_scale, start_a, sweep_a)
        canvas.paint_sdf_element(
            canvas.to_px(d_arc),
            color_hex,
            alpha=alpha,
            rim_w=rim_w,
            halo_w=halo_w,
            rim_color=sp.rim,
            halo_color=sp.halo,
            halo_alpha=sp.halo_alpha,
        )

    # Orbiting curved Gemini 4-point sparkles
    if count == 2:
        orb_specs = ((0.0, 0.088, "gemini"), (math.pi, 0.068, "gold"))
    else:
        orb_specs = ((0.0, 0.082, "gemini"), (2.0 * math.pi / 3.0, 0.064, "gold"), (4.0 * math.pi / 3.0, 0.070, "rose"))

    for phase, r_out, mode in orb_specs:
        ang = theta + phase
        sx = cx + orbit_r * math.cos(ang)
        sy = cy + orbit_r * math.sin(ang)
        r_dyn = r_out * star_scale * (0.93 + 0.12 * pulse)
        fill = _gemini_grad(canvas, sx, sy, r_dyn, surface) if mode == "gemini" else (_gold_grad(canvas, sx, sy, r_dyn, surface) if mode == "gold" else sp.sparkle_c2)
        sparkle_layer(
            canvas,
            sx,
            sy,
            r_dyn,
            fill_color=fill,
            angle=ang * 0.5,
            halo=True,
            rim_w=rim_w,
            halo_w=halo_w,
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
    rim_w = _stroke_rim_w(canvas.size, factor=0.74)
    halo_w = _stroke_halo_w(canvas.size, factor=1.30)
    ring_r = 0.345 if with_companion_core else 0.315

    arm_colors = (sp.sparkle_c0, sp.gold_c1, sp.sparkle_c2)
    for idx, col in enumerate(arm_colors):
        base_ang = theta + idx * (2.0 * math.pi / 3.0)
        d_arc = sd_ring_arc(canvas.nx, canvas.ny, cx, cy, ring_r, 0.020, base_ang - 0.72, 0.96)
        canvas.paint_sdf_element(
            canvas.to_px(d_arc),
            col,
            alpha=0.95,
            rim_w=rim_w,
            halo_w=halo_w,
            rim_color=sp.rim,
            halo_color=sp.halo,
            halo_alpha=sp.halo_alpha,
        )

        sx = cx + ring_r * math.cos(base_ang + 0.30)
        sy = cy + ring_r * math.sin(base_ang + 0.30)
        r_out = 0.088 * (0.93 + 0.12 * pulse)
        fill = _gemini_grad(canvas, sx, sy, r_out, surface) if idx == 0 else (_gold_grad(canvas, sx, sy, r_out, surface) if idx == 1 else col)
        sparkle_layer(
            canvas,
            sx,
            sy,
            r_out,
            fill_color=fill,
            angle=base_ang,
            halo=True,
            rim_w=rim_w,
            halo_w=halo_w,
            concavity=0.020,
            surface=surface,
        )

    if not with_companion_core:
        # Pure-Sparkle central rotating curved Gemini 4-point star (glare-free continuous gradient!)
        core_r = 0.195 * (0.94 + 0.08 * pulse)
        sparkle_layer(
            canvas,
            cx,
            cy,
            core_r,
            fill_color=_gemini_grad(canvas, cx, cy, core_r, surface),
            angle=theta * 0.5,
            halo=True,
            rim_w=_stroke_rim_w(canvas.size, factor=0.86),
            halo_w=_stroke_halo_w(canvas.size, factor=1.30),
            concavity=0.020,
            surface=surface,
        )


# ---------------------------------------------------------------------------
# Curated motion timelines (expressive roles animate, precision roles stay steady)
# ---------------------------------------------------------------------------


def build_role_timeline(theme: str, role: str) -> MotionTimeline | None:
    family, _ = theme_parts(theme)

    if family == "Pure-Sparkle":
        if role == "Arrow":
            return build_sparkle_idle_timeline(rest_jiffies=96)
        if role == "AppStarting":
            return build_swirl_timeline(n_frames=30, rate=JIFFIES_PER_FRAME, companion_sway=False)
        if role == "Wait":
            return build_vortex_timeline(n_frames=32, rate=JIFFIES_PER_FRAME, vortex_morph=1.0)
        if role == "Hand":
            return build_sparkle_hand_timeline(rest_jiffies=58)
        return None

    # Soft-Companion: 6 curated animated roles, 11 crisp steady roles
    if role == "Arrow":
        return build_idle_blink_timeline(rest_jiffies=84, breathe_amp=0.024)
    if role == "Help":
        return build_curious_tilt_timeline(rest_jiffies=58, hold_jiffies=22, tilt_rad=0.12)
    if role == "AppStarting":
        return build_swirl_timeline(n_frames=30, rate=JIFFIES_PER_FRAME, companion_sway=True)
    if role == "Wait":
        return build_vortex_timeline(n_frames=32, rate=JIFFIES_PER_FRAME, vortex_morph=1.0)
    if role == "No":
        return build_hiss_timeline(rest_jiffies=44, peak_jiffies=16)
    if role == "Hand":
        return build_excited_bounce_timeline(rest_jiffies=48, bounce_dy=-0.022)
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
            _draw_crosshair(canvas, 0.34, 0.34, arm_inner=0.238, arm_outer=0.272, arm_r=0.014, dot_r=0.014, surface=surface)
            return
        if role == "IBeam":
            _draw_ibeam(canvas, 0.34, 0.34, scale=0.84, surface=surface)
            return
        if role == "NWPen":
            _draw_nwpen(canvas, 0.14, 0.52, length=0.34, width_r=0.042, show_sparkle=False, surface=surface)
            return
        if role == "No":
            _draw_no_badge(canvas, 0.32, 0.32, radius=0.195, thickness=0.025, surface=surface)
            return
        if role == "SizeNS":
            _draw_double_arrow(canvas, 0.34, 0.34, half_len=0.230, head_len=0.088, head_w=0.090, shaft_r=0.024, tip_r=0.026, angle=0.0, surface=surface)
            return
        if role == "SizeWE":
            _draw_double_arrow(canvas, 0.34, 0.34, half_len=0.230, head_len=0.088, head_w=0.090, shaft_r=0.024, tip_r=0.026, angle=math.pi * 0.5, surface=surface)
            return
        if role == "SizeNWSE":
            _draw_double_arrow(canvas, 0.34, 0.34, half_len=0.234, head_len=0.088, head_w=0.090, shaft_r=0.024, tip_r=0.026, angle=-math.pi * 0.25, surface=surface)
            return
        if role == "SizeNESW":
            _draw_double_arrow(canvas, 0.34, 0.34, half_len=0.234, head_len=0.088, head_w=0.090, shaft_r=0.024, tip_r=0.026, angle=math.pi * 0.25, surface=surface)
            return
        if role == "SizeAll":
            _draw_size_all(canvas, 0.34, 0.34, half_len=0.278, head_len=0.056, head_w=0.052, shaft_r=0.014, tip_r=0.014, surface=surface)
            return
        if role == "UpArrow":
            _draw_up_arrow(canvas, 0.34, 0.14, height=0.40, head_len=0.16, head_w=0.142, shaft_r=0.036, tip_r=0.032, surface=surface)
            return
        if role == "Hand":
            _draw_hand(canvas, 0.26, 0.10, scale=0.84, surface=surface)
            return
        if role == "Pin":
            _draw_pin(canvas, 0.34, 0.56, scale=0.90, surface=surface)
            return
        if role == "Person":
            _draw_person(canvas, 0.34, 0.34, scale=0.90, surface=surface)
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
        _draw_crosshair(canvas, 0.50, 0.50, arm_inner=0.245, arm_outer=0.395, arm_r=0.022, dot_r=0.018, surface=surface)
        sr = 0.068
        sparkle_layer(canvas, 0.79, 0.21, sr, fill_color=_gold_grad(canvas, 0.79, 0.21, sr, surface), rim_w=_stroke_rim_w(canvas.size, factor=0.70), halo_w=_stroke_halo_w(canvas.size, factor=0.78), surface=surface)
        return
    if role == "IBeam":
        _draw_ibeam(canvas, 0.50, 0.50, scale=1.42, surface=surface)
        return
    if role == "NWPen":
        _draw_nwpen(canvas, 0.18, 0.82, length=0.68, width_r=0.058, show_sparkle=True, surface=surface)
        return
    if role == "No":
        _draw_no_badge(canvas, 0.50, 0.50, radius=0.31, thickness=0.046, surface=surface)
        return
    if role == "SizeNS":
        _draw_double_arrow(canvas, 0.50, 0.50, half_len=0.37, head_len=0.135, head_w=0.135, shaft_r=0.032, tip_r=0.034, angle=0.0, center_dot=True, surface=surface)
        return
    if role == "SizeWE":
        _draw_double_arrow(canvas, 0.50, 0.50, half_len=0.37, head_len=0.135, head_w=0.135, shaft_r=0.032, tip_r=0.034, angle=math.pi * 0.5, center_dot=True, surface=surface)
        return
    if role == "SizeNWSE":
        _draw_double_arrow(canvas, 0.50, 0.50, half_len=0.37, head_len=0.135, head_w=0.135, shaft_r=0.032, tip_r=0.034, angle=-math.pi * 0.25, center_dot=True, surface=surface)
        return
    if role == "SizeNESW":
        _draw_double_arrow(canvas, 0.50, 0.50, half_len=0.37, head_len=0.135, head_w=0.135, shaft_r=0.032, tip_r=0.034, angle=math.pi * 0.25, center_dot=True, surface=surface)
        return
    if role == "SizeAll":
        _draw_size_all(canvas, 0.50, 0.50, half_len=0.375, head_len=0.120, head_w=0.112, shaft_r=0.030, tip_r=0.032, surface=surface)
        return
    if role == "UpArrow":
        _draw_up_arrow(canvas, 0.50, 0.12, height=0.72, head_len=0.25, head_w=0.215, shaft_r=0.052, tip_r=0.038, surface=surface)
        return
    if role == "Hand":
        _draw_hand(canvas, 0.36, 0.10, scale=1.35, surface=surface)
        return
    if role == "Pin":
        _draw_pin(canvas, 0.50, 0.84, scale=1.45, surface=surface)
        return
    if role == "Person":
        _draw_person(canvas, 0.50, 0.36, scale=1.42, surface=surface)
        sr = 0.068
        sparkle_layer(canvas, 0.77, 0.24, sr, fill_color=_gold_grad(canvas, 0.77, 0.24, sr, surface), rim_w=_stroke_rim_w(canvas.size, factor=0.70), halo_w=_stroke_halo_w(canvas.size, factor=0.78), surface=surface)
        return

    raise ValueError(f"Unsupported theme/role pair: {(theme, role)!r}")


def _draw_dynamic_sdf_overlay(canvas: Canvas, theme: str, role: str, pose: CompanionPose) -> None:
    """Draw dynamic SDF elements (curved Gemini sparkles, swirls, vortex arms) on `canvas`."""
    family, surface = theme_parts(theme)

    if family == "Pure-Sparkle":
        if role == "Arrow":
            # Hero glare-free curved Gemini 4-point sparkle (subtle breathing bloom)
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
                halo_w=_stroke_halo_w(canvas.size, factor=0.82),
                concavity=0.020,
                surface=surface,
            )
            # Mini warm-gold companion sparkle (gentle shimmer twist)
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
                halo_w=_stroke_halo_w(canvas.size, factor=0.68),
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
                halo_w=_stroke_halo_w(canvas.size, factor=0.76),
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
            halo_w=_stroke_halo_w(canvas.size, factor=0.72),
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
            halo_w=_stroke_halo_w(canvas.size, factor=0.72),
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


def build_theme(
    theme: str,
    output_dir: str | Path,
    *,
    supersample: int = 4,
    progress_cb: Callable[[str], None] | None = None,
) -> Path:
    """Generate all 17 roles, Normal-Still.cur, and Scheme.json for `theme` into `output_dir`."""
    if theme not in THEME_NAMES:
        raise ValueError(f"Unknown theme {theme!r}")

    theme_dir = Path(output_dir)
    theme_dir.mkdir(parents=True, exist_ok=True)
    # Clean stale files from old theme layouts inside output_dir
    for sub in ("Motions", "Shapes"):
        p = theme_dir / sub
        if p.is_dir():
            for old_f in p.iterdir():
                if old_f.is_file():
                    old_f.unlink()

    role_map = ROLE_FILES[theme]

    if progress_cb:
        progress_cb(f"[{theme}] Normal-Still.cur")
    still_imgs = {sz: render_role_frame(theme, "Arrow", sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
    write_cur(theme_dir / "Normal-Still.cur", still_imgs, hotspots_for_sizes(theme, "Arrow", CUR_SIZES))

    for role in CANONICAL_ROLES:
        rel_path = role_map[role]
        out_path = theme_dir / rel_path
        if progress_cb:
            progress_cb(f"[{theme}] {role} -> {rel_path}")

        timeline = build_role_timeline(theme, role)
        if timeline is None:
            imgs = {sz: render_role_frame(theme, role, sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
            write_cur(out_path, imgs, hotspots_for_sizes(theme, role, CUR_SIZES))
        else:
            timeline.validate()
            hs_map = hotspots_for_sizes(theme, role, ANI_SIZES)
            base_cache = _make_static_base_cache(theme, role, ANI_SIZES, supersample)
            frame_cur_bytes: list[bytes] = []
            for pose in timeline.frames:
                imgs = {
                    sz: render_role_frame(theme, role, sz, pose, supersample=supersample, base_canvas=base_cache[sz])
                    for sz in ANI_SIZES
                }
                frame_cur_bytes.append(encode_cur(imgs, hs_map))
            write_ani(out_path, frame_cur_bytes, list(timeline.seq), list(timeline.rates), default_rate=timeline.default_rate)

    scheme_payload = {
        "Theme": theme,
        "Roles": {role: role_map[role] for role in CANONICAL_ROLES},
    }
    (theme_dir / "Scheme.json").write_text(json.dumps(scheme_payload, indent=2) + "\n", encoding="utf-8")
    return theme_dir
