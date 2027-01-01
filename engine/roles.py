"""17-role Windows Fluent HDPI cursor composer for Stardust-Neko-Pointers (Light & Dark, 30 & 60 FPS)."""

from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable

import numpy as np
from PIL import Image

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
    build_forward_loop_timeline,
    build_gentle_breathe_timeline,
    build_hiss_timeline,
    build_idle_blink_timeline,
    build_pan_glide_timeline,
    build_pan_orbit_timeline,
    build_resize_pulse_timeline,
    build_sparkle_hand_timeline,
    build_sparkle_idle_timeline,
    build_squeeze_timeline,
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

EXTENDED_ROLES: tuple[str, ...] = (
    "PanCenter",
    "PanUp",
    "PanDown",
    "PanLeft",
    "PanRight",
    "Grab",
    "Grabbing",
    "ZoomIn",
    "ZoomOut",
    "Copy",
    "Alias",
    "ColResize",
    "RowResize",
    "Cell",
    "VerticalText",
)

ALL_ROLES: tuple[str, ...] = CANONICAL_ROLES + EXTENDED_ROLES

THEME_NAMES: tuple[str, ...] = (
    "Soft-Companion-Light",
    "Soft-Companion-Dark",
    "Pure-Sparkle-Light",
    "Pure-Sparkle-Dark",
)

_NATIVE_ANI_ROLE_FILES: dict[str, str] = {
    "Arrow": "Motions/normal-cycle.ani",
    "Help": "Motions/role-help.ani",
    "AppStarting": "Motions/role-app-starting.ani",
    "Wait": "Motions/role-wait.ani",
    "Crosshair": "Motions/role-crosshair.ani",
    "IBeam": "Motions/role-ibeam.ani",
    "NWPen": "Motions/role-pen.ani",
    "No": "Motions/role-unavailable.ani",
    "SizeNS": "Motions/role-size-ns.ani",
    "SizeWE": "Motions/role-size-we.ani",
    "SizeNWSE": "Motions/role-size-nwse.ani",
    "SizeNESW": "Motions/role-size-nesw.ani",
    "SizeAll": "Motions/role-size-all.ani",
    "UpArrow": "Motions/role-up-arrow.ani",
    "Hand": "Motions/role-link.ani",
    "Pin": "Motions/role-pin.ani",
    "Person": "Motions/role-person.ani",
}

EXTENDED_ROLE_FILES: dict[str, str] = {
    "PanCenter": "Extended/ext-pan-center.ani",
    "PanUp": "Extended/ext-pan-up.ani",
    "PanDown": "Extended/ext-pan-down.ani",
    "PanLeft": "Extended/ext-pan-left.ani",
    "PanRight": "Extended/ext-pan-right.ani",
    "Grab": "Extended/ext-grab.ani",
    "Grabbing": "Extended/ext-grabbing.ani",
    "ZoomIn": "Extended/ext-zoom-in.ani",
    "ZoomOut": "Extended/ext-zoom-out.ani",
    "Copy": "Extended/ext-copy.ani",
    "Alias": "Extended/ext-alias.ani",
    "ColResize": "Extended/ext-col-resize.ani",
    "RowResize": "Extended/ext-row-resize.ani",
    "Cell": "Extended/ext-cell.ani",
    "VerticalText": "Extended/ext-vertical-text.ani",
}

ROLE_FILES: dict[str, dict[str, str]] = {
    t: dict(_NATIVE_ANI_ROLE_FILES) for t in THEME_NAMES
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
    # Extended 15 roles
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
    # Extended 15 roles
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
    # Extended 15 roles
    "PanCenter": "Autoscroll center",
    "PanUp": "Scroll up",
    "PanDown": "Scroll down",
    "PanLeft": "Scroll left",
    "PanRight": "Scroll right",
    "Grab": "Grab hand",
    "Grabbing": "Grabbing",
    "ZoomIn": "Zoom in",
    "ZoomOut": "Zoom out",
    "Copy": "Copy",
    "Alias": "Shortcut / alias",
    "ColResize": "Column resize",
    "RowResize": "Row resize",
    "Cell": "Table cell",
    "VerticalText": "Vertical text",
}

ROLE_LABELS_CN: dict[str, str] = {
    "Arrow": "常规选择",
    "Help": "帮助选择",
    "AppStarting": "后台运行",
    "Wait": "系统忙",
    "Crosshair": "精确十字",
    "IBeam": "文本选择",
    "NWPen": "手写笔",
    "No": "不可用",
    "SizeNS": "垂直调整",
    "SizeWE": "水平调整",
    "SizeNWSE": "对角 ↖↘",
    "SizeNESW": "对角 ↗↙",
    "SizeAll": "移动调整",
    "UpArrow": "备用向上",
    "Hand": "链接手形",
    "Pin": "位置选择",
    "Person": "人员选择",
    "PanCenter": "中键平移",
    "PanUp": "向上滚动",
    "PanDown": "向下滚动",
    "PanLeft": "向左滚动",
    "PanRight": "向右滚动",
    "Grab": "抓手",
    "Grabbing": "抓取拖动",
    "ZoomIn": "放大",
    "ZoomOut": "缩小",
    "Copy": "复制",
    "Alias": "快捷方式",
    "ColResize": "调整列宽",
    "RowResize": "调整行高",
    "Cell": "表格选格",
    "VerticalText": "竖排文本",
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
# Extended 15 Windhawk Chromium / Electron / Autoscroll fluent renderers
# ---------------------------------------------------------------------------


def _draw_grab_hand(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    scale: float = 1.0,
    closed: bool = False,
    squeeze: float = 0.0,
    surface: str = "light",
) -> None:
    """Sleek Fluent open-palm Grab / curled closed Grabbing hand."""
    sp = get_surface_palette(surface)
    s = float(scale) * (1.0 - 0.045 * float(squeeze))
    px, py = canvas.nx, canvas.ny

    if not closed:
        r_f = 0.025 * s
        spread = 0.012 * float(squeeze)
        d_f1 = sd_capsule(px, py, cx - 0.088 * s - spread, cy - 0.095 * s, cx - 0.068 * s, cy + 0.020 * s, r_f)
        d_f2 = sd_capsule(px, py, cx - 0.032 * s, cy - 0.145 * s, cx - 0.026 * s, cy + 0.010 * s, r_f * 1.02)
        d_f3 = sd_capsule(px, py, cx + 0.028 * s, cy - 0.152 * s, cx + 0.022 * s, cy + 0.012 * s, r_f * 1.02)
        d_f4 = sd_capsule(px, py, cx + 0.086 * s + spread, cy - 0.105 * s, cx + 0.066 * s, cy + 0.030 * s, r_f * 0.96)
        d_th = sd_capsule(px, py, cx - 0.152 * s - spread, cy - 0.012 * s, cx - 0.082 * s, cy + 0.092 * s, r_f * 1.05)
        d_palm = sd_ellipse(px, py, cx + 0.002 * s, cy + 0.072 * s, 0.105 * s, 0.096 * s)
        d_wrist = sd_rounded_box(px, py, cx + 0.002 * s, cy + 0.132 * s, 0.074 * s, 0.038 * s, 0.034 * s)
        d_hand = smin(
            smin(smin(d_f1, d_f2, 0.014 * s), smin(d_f3, d_f4, 0.014 * s), 0.014 * s),
            smin(d_th, smin(d_palm, d_wrist, 0.026 * s), 0.024 * s),
            0.022 * s,
        )
    else:
        r_f = 0.032 * s
        d_f1 = sd_capsule(px, py, cx - 0.078 * s, cy - 0.042 * s, cx - 0.072 * s, cy + 0.028 * s, r_f)
        d_f2 = sd_capsule(px, py, cx - 0.026 * s, cy - 0.056 * s, cx - 0.022 * s, cy + 0.028 * s, r_f * 1.02)
        d_f3 = sd_capsule(px, py, cx + 0.028 * s, cy - 0.052 * s, cx + 0.024 * s, cy + 0.028 * s, r_f * 1.02)
        d_f4 = sd_capsule(px, py, cx + 0.078 * s, cy - 0.034 * s, cx + 0.068 * s, cy + 0.036 * s, r_f * 0.96)
        d_th = sd_capsule(px, py, cx - 0.118 * s, cy + 0.016 * s, cx - 0.044 * s, cy + 0.058 * s, r_f * 0.95)
        d_palm = sd_ellipse(px, py, cx + 0.002 * s, cy + 0.052 * s, 0.106 * s, 0.090 * s)
        d_wrist = sd_rounded_box(px, py, cx + 0.002 * s, cy + 0.112 * s, 0.074 * s, 0.036 * s, 0.032 * s)
        d_hand = smin(
            smin(smin(d_f1, d_f2, 0.018 * s), smin(d_f3, d_f4, 0.018 * s), 0.018 * s),
            smin(d_th, smin(d_palm, d_wrist, 0.026 * s), 0.022 * s),
            0.024 * s,
        )

    grad = _primary_grad(canvas, cx - 0.14 * s, cy - 0.16 * s, 0.36 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_hand), grad, surface, rim_factor=0.92, shadow_factor=1.0)
    if closed:
        # Subtle finger-curl crease strokes so Grabbing reads cleanly as a curled fist even at 32/64px
        for fx in (-0.052, 0.002, 0.052):
            d_crease = sd_capsule(px, py, cx + fx * s, cy - 0.032 * s, cx + fx * s, cy + 0.022 * s, 0.0075 * s)
            canvas.paint_mask(canvas.to_px(d_crease), sp.rim, alpha=0.34)
    d_cuff = sd_capsule(px, py, cx - 0.046 * s, cy + (0.140 if not closed else 0.118) * s, cx + 0.050 * s, cy + (0.140 if not closed else 0.118) * s, 0.011 * s)
    canvas.paint_mask(canvas.to_px(d_cuff), sp.accent_band, alpha=0.84)


def _draw_zoom_lens(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    scale: float = 1.0,
    is_in: bool = True,
    pulse: float = 0.0,
    surface: str = "light",
) -> None:
    """Clean Fluent magnifying glass with crisp + (ZoomIn) or - (ZoomOut) symbol."""
    sp = get_surface_palette(surface)
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    r = 0.145 * s * (1.0 + 0.035 * float(pulse))
    thick = 0.031 * s

    d_ring = np.abs(sd_circle(px, py, cx, cy, r)) - thick
    # Angle handle down-left for Soft-Companion so it stays 100% clear of the bottom-right avatar!
    dir_x = -0.72 if cx < 0.36 else 0.72
    hx0, hy0 = cx + r * dir_x, cy + r * 0.72
    hx1, hy1 = cx + r * (dir_x * 2.12), cy + r * 1.54
    d_handle = sd_capsule(px, py, hx0, hy0, hx1, hy1, thick * 1.08)
    d_glass = smin(d_ring, d_handle, 0.012 * s)

    d_inner = sd_circle(px, py, cx, cy, max(0.02, r - thick * 0.6))
    lens_tint = "#ede8ff" if surface == "light" else "#241d3c"
    canvas.paint_mask(canvas.to_px(d_inner), lens_tint, alpha=0.76)

    grad = _primary_grad(canvas, cx - r, cy - r, r * 2.8, surface)
    _paint_primary(canvas, canvas.to_px(d_glass), grad, surface, rim_factor=1.12, shadow_factor=0.92)

    bar_half = r * 0.46
    bar_t = 0.020 * s
    d_sym = sd_capsule(px, py, cx - bar_half, cy, cx + bar_half, cy, bar_t)
    if is_in:
        d_sym = np.minimum(d_sym, sd_capsule(px, py, cx, cy - bar_half, cx, cy + bar_half, bar_t))
    if surface == "light":
        sym_col = "#221738" if is_in else "#7C2D12"
    else:
        sym_col = "#F8F5FF" if is_in else "#FFE678"
    canvas.paint_mask(canvas.to_px(d_sym), sym_col, alpha=0.98)


def _draw_copy_badge(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, pulse: float = 0.0, surface: str = "light") -> None:
    """Rounded Fluent square badge with glowing emerald + symbol for Copy."""
    s = float(scale) * (1.0 + 0.05 * float(pulse))
    px, py = canvas.nx, canvas.ny
    d_box = sd_rounded_box(px, py, cx, cy, 0.095 * s, 0.095 * s, 0.030 * s)
    t_grad = np.clip((px - (cx - 0.1) + py - (cy - 0.1)) / 0.35, 0.0, 1.0)
    grad = rgb_grad("#4ade80", "#16a34a", t_grad) if surface == "light" else rgb_grad("#86efac", "#22c55e", t_grad)
    _paint_primary(canvas, canvas.to_px(d_box), grad, surface, rim_factor=0.80, shadow_factor=0.85)
    bh = 0.048 * s
    bt = 0.017 * s
    d_plus = np.minimum(
        sd_capsule(px, py, cx - bh, cy, cx + bh, cy, bt),
        sd_capsule(px, py, cx, cy - bh, cx, cy + bh, bt),
    )
    canvas.paint_mask(canvas.to_px(d_plus), "#ffffff" if surface == "light" else "#0f1f16", alpha=0.98)


def _draw_alias_badge(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, pulse: float = 0.0, surface: str = "light") -> None:
    """Rounded Fluent square badge with curved upward-right arrow for Alias / Shortcut."""
    s = float(scale) * (1.0 + 0.05 * float(pulse))
    px, py = canvas.nx, canvas.ny
    d_box = sd_rounded_box(px, py, cx, cy, 0.095 * s, 0.095 * s, 0.030 * s)
    grad = _gemini_grad(canvas, cx, cy, 0.12 * s, surface)
    _paint_primary(canvas, canvas.to_px(d_box), grad, surface, rim_factor=0.80, shadow_factor=0.85)
    bt = 0.015 * s
    d_arc = sd_capsule(px, py, cx - 0.044 * s, cy + 0.042 * s, cx + 0.034 * s, cy - 0.036 * s, bt)
    d_h1 = sd_capsule(px, py, cx + 0.038 * s, cy - 0.038 * s, cx - 0.016 * s, cy - 0.038 * s, bt)
    d_h2 = sd_capsule(px, py, cx + 0.038 * s, cy - 0.038 * s, cx + 0.038 * s, cy + 0.016 * s, bt)
    d_arr = np.minimum(d_arc, np.minimum(d_h1, d_h2))
    canvas.paint_mask(canvas.to_px(d_arr), "#ffffff", alpha=0.98)


def _draw_col_row_resize(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    scale: float = 1.0,
    vertical: bool = False,
    pulse: float = 0.0,
    surface: str = "light",
) -> None:
    """Modern Fluent divider-bar resize cursor (←|→ ColResize or ↑—↓ RowResize)."""
    angle = 0.0 if vertical else math.pi * 0.5
    lx, ly = _rotate_local(canvas.nx, canvas.ny, cx, cy, angle)
    s = float(scale)
    spread = 0.022 * float(pulse) * s
    outer_tip = 0.242 * s + spread
    inner_gap = 0.056 * s + spread * 0.4
    wing_w = 0.068 * s
    wing_h = 0.062 * s
    sr = 0.016 * s

    d_top = _open_chevron_arrow_sdf(lx, ly, tip_y=outer_tip, inner_y=inner_gap, wing_w=wing_w, wing_h=wing_h, stroke_r=sr)
    d_bot = _open_chevron_arrow_sdf(lx, -ly, tip_y=outer_tip, inner_y=inner_gap, wing_w=wing_w, wing_h=wing_h, stroke_r=sr)
    d_bar = sd_capsule(lx, ly, -0.138 * s, 0.0, 0.138 * s, 0.0, sr * 0.92)
    d_all = np.minimum(d_bar, np.minimum(d_top, d_bot))
    grad = _linear_grad(canvas, cx - outer_tip, cy - outer_tip, 2.2 * outer_tip, surface)
    _paint_linear(canvas, canvas.to_px(d_all), grad, surface, rim_factor=0.88, shadow_factor=0.86)


def _draw_cell_cross(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, pulse: float = 0.0, surface: str = "light") -> None:
    """Thick rounded Fluent spreadsheet cell-selection cross (+)."""
    s = float(scale) * (1.0 + 0.04 * float(pulse))
    px, py = canvas.nx, canvas.ny
    arm = 0.185 * s
    half_t = 0.046 * s
    d_h = sd_rounded_box(px, py, cx, cy, arm, half_t, 0.024 * s)
    d_v = sd_rounded_box(px, py, cx, cy, half_t, arm, 0.024 * s)
    d_cross = np.minimum(d_h, d_v)
    grad = _primary_grad(canvas, cx - arm, cy - arm, arm * 2.4, surface)
    _paint_primary(canvas, canvas.to_px(d_cross), grad, surface, rim_factor=0.88, shadow_factor=0.92)
    d_dot = sd_circle(px, py, cx, cy, 0.022 * s)
    canvas.paint_mask(canvas.to_px(d_dot), get_surface_palette(surface).accent_band, alpha=0.90)


def _draw_vertical_ibeam(canvas: Canvas, cx: float, cy: float, *, scale: float = 1.0, surface: str = "light") -> None:
    """Horizontal rotated Fluent I-beam for vertical-text editing."""
    lx, ly = _rotate_local(canvas.nx, canvas.ny, cx, cy, math.pi * 0.5)
    s = float(scale)
    h = 0.195 * s
    serif_w = 0.078 * s
    sr = 0.024 * s
    d_stem = sd_capsule(lx, ly, 0.0, -h, 0.0, h, sr)
    d_top = sd_capsule(lx, ly, -serif_w, -h, serif_w, -h, sr * 0.94)
    d_bot = sd_capsule(lx, ly, -serif_w, h, serif_w, h, sr * 0.94)
    d_all = np.minimum(d_stem, np.minimum(d_top, d_bot))
    grad = _linear_grad(canvas, cx - h, cy - serif_w, h * 2.2, surface)
    _paint_linear(canvas, canvas.to_px(d_all), grad, surface, rim_factor=1.18, shadow_factor=0.88)


def _draw_pan_center(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    scale: float = 1.0,
    pulse: float = 0.0,
    surface: str = "light",
) -> None:
    """Clean 4-way autoscroll compass anchor with glowing central orb."""
    s = float(scale)
    px, py = canvas.nx, canvas.ny
    r = 0.172 * s
    thick = 0.017 * s
    d_ring = np.abs(sd_circle(px, py, cx, cy, r)) - thick
    d_dot = sd_circle(px, py, cx, cy, 0.044 * s * (1.0 + 0.12 * float(pulse)))
    off = 0.105 * s
    wing = 0.040 * s
    d_n = _open_chevron_arrow_sdf(px - cx, py - cy, tip_y=off + 0.036 * s, inner_y=off, wing_w=wing, wing_h=0.036 * s, stroke_r=0.013 * s)
    d_s = _open_chevron_arrow_sdf(px - cx, -(py - cy), tip_y=off + 0.036 * s, inner_y=off, wing_w=wing, wing_h=0.036 * s, stroke_r=0.013 * s)
    d_w = _open_chevron_arrow_sdf(py - cy, px - cx, tip_y=off + 0.036 * s, inner_y=off, wing_w=wing, wing_h=0.036 * s, stroke_r=0.013 * s)
    d_e = _open_chevron_arrow_sdf(py - cy, -(px - cx), tip_y=off + 0.036 * s, inner_y=off, wing_w=wing, wing_h=0.036 * s, stroke_r=0.013 * s)
    d_all = np.minimum(d_ring, np.minimum(np.minimum(d_n, d_s), np.minimum(d_w, d_e)))
    grad = _linear_grad(canvas, cx - r, cy - r, r * 2.2, surface)
    _paint_linear(canvas, canvas.to_px(d_all), grad, surface, rim_factor=0.84, shadow_factor=0.82)
    _paint_primary(canvas, canvas.to_px(d_dot), _gemini_grad(canvas, cx, cy, 0.05 * s, surface), surface, rim_factor=0.72, shadow_factor=0.75)


def _draw_pan_direction(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    scale: float = 1.0,
    angle: float = 0.0,
    phase: float = 0.0,
    surface: str = "light",
) -> None:
    """Steady directional autoscroll double-chevron with smooth continuous shimmer wave flowing outward."""
    lx, ly = _rotate_local(canvas.nx, canvas.ny, cx, cy, angle)
    s = float(scale)
    sr = 0.016 * s
    # Inner chevron leads, outer chevron follows in smooth traveling brightness wave (zero physical bouncing!)
    w_inner = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(2.0 * math.pi * float(phase)))
    w_outer = 0.45 + 0.55 * (0.5 + 0.5 * math.sin(2.0 * math.pi * (float(phase) - 0.34)))
    d_c1 = np.minimum(
        sd_capsule(lx, ly, 0.0, -0.175 * s, -0.095 * s, -0.088 * s, sr),
        sd_capsule(lx, ly, 0.0, -0.175 * s, 0.095 * s, -0.088 * s, sr),
    )
    d_c2 = np.minimum(
        sd_capsule(lx, ly, 0.0, -0.072 * s, -0.072 * s, 0.002 * s, sr * 0.88),
        sd_capsule(lx, ly, 0.0, -0.072 * s, 0.072 * s, 0.002 * s, sr * 0.88),
    )
    grad = _linear_grad(canvas, cx - 0.16 * s, cy - 0.18 * s, 0.36 * s, surface)
    _paint_linear(canvas, canvas.to_px(d_c1), grad, surface, rim_factor=0.86, shadow_factor=0.84)
    _paint_linear(canvas, canvas.to_px(d_c2), grad, surface, rim_factor=0.86, shadow_factor=0.84)
    # Crisp luminous traveling tint over the steady chevrons
    sp = get_surface_palette(surface)
    glow_col = sp.sparkle_c1 if surface == "dark" else sp.sparkle_c0
    canvas.paint_mask(canvas.to_px(d_c1), glow_col, alpha=0.55 * w_outer)
    canvas.paint_mask(canvas.to_px(d_c2), glow_col, alpha=0.55 * w_inner)
    d_dot = sd_circle(lx, ly, 0.0, 0.092 * s, 0.036 * s)
    _paint_primary(canvas, canvas.to_px(d_dot), _gemini_grad(canvas, cx, cy, 0.06 * s, surface), surface, rim_factor=0.75, shadow_factor=0.75)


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


def build_role_timeline(theme: str, role: str, *, fps: int = BASE_FPS) -> MotionTimeline:
    """Return a calm, razor-sharp, zero-jelly continuous animation timeline for ALL 32 roles."""
    family, _ = theme_parts(theme)

    if family == "Soft-Companion" and role in (
        "SizeNS",
        "SizeWE",
        "SizeNWSE",
        "SizeNESW",
        "SizeAll",
        "ColResize",
        "RowResize",
        "Grabbing",
        "Grab",
        "Person",
        "Pin",
        "Copy",
    ):
        return build_forward_loop_timeline(total_30=36, fps=fps)

    if role == "Arrow":
        return build_sparkle_idle_timeline(fps=fps) if family == "Pure-Sparkle" else build_idle_blink_timeline(fps=fps)
    if role == "Help":
        return build_curious_tilt_timeline(fps=fps)
    if role == "AppStarting":
        return build_swirl_timeline(n_frames=30, fps=fps)
    if role == "Wait":
        return build_vortex_timeline(n_frames=32, vortex_morph=1.0, fps=fps)
    if role == "No":
        return build_hiss_timeline(fps=fps) if family == "Soft-Companion" else build_gentle_breathe_timeline(fps=fps)
    if role == "Hand":
        return build_sparkle_hand_timeline(fps=fps) if family == "Pure-Sparkle" else build_excited_bounce_timeline(fps=fps)
    if role == "Grab":
        return build_excited_bounce_timeline(fps=fps)
    if role == "Grabbing":
        return build_squeeze_timeline(fps=fps)
    if role in ("SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "ColResize", "RowResize"):
        return build_resize_pulse_timeline(fps=fps)
    if role == "PanCenter":
        return build_pan_orbit_timeline(fps=fps)
    if role in ("PanUp", "PanDown", "PanLeft", "PanRight"):
        return build_pan_glide_timeline(fps=fps)
    return build_gentle_breathe_timeline(fps=fps)


def _draw_static_primary(canvas: Canvas, theme: str, role: str) -> None:
    family, surface = theme_parts(theme)
    is_soft = family == "Soft-Companion"
    cx, cy = (0.34, 0.34) if is_soft else (0.50, 0.50)
    sc = 1.0 if is_soft else 1.38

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
        if role == "VerticalText":
            _draw_vertical_ibeam(canvas, 0.34, 0.34, scale=0.92, surface=surface)
            return
        if role == "Copy":
            render_pointer(canvas, tip=(0.082, 0.070), scale=0.80, surface=surface)
            _draw_copy_badge(canvas, 0.565, 0.245, scale=0.98, pulse=0.0, surface=surface)
            return
        if role == "Alias":
            render_pointer(canvas, tip=(0.082, 0.070), scale=0.80, surface=surface)
            _draw_alias_badge(canvas, 0.565, 0.245, scale=0.98, pulse=0.0, surface=surface)
            return
    else:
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
        if role == "VerticalText":
            _draw_vertical_ibeam(canvas, 0.50, 0.50, scale=1.36, surface=surface)
            return
        if role == "Copy":
            render_pointer(canvas, tip=(0.10, 0.08), scale=1.06, surface=surface)
            _draw_copy_badge(canvas, 0.69, 0.55, scale=1.30, pulse=0.0, surface=surface)
            return
        if role == "Alias":
            render_pointer(canvas, tip=(0.10, 0.08), scale=1.06, surface=surface)
            _draw_alias_badge(canvas, 0.69, 0.55, scale=1.30, pulse=0.0, surface=surface)
            return

    # Shared rock-steady primary shapes (cached once, zero wobble, razor-sharp hotspots!)
    if role == "SizeNS":
        _draw_resize_arrows(canvas, cx, cy, outer_tip=0.244 * sc, inner_gap=0.056 * sc, wing_w=0.074 * sc, wing_h=0.068 * sc, stroke_r=0.018 * (1.0 if is_soft else 1.25), angle=0.0, surface=surface)
    elif role == "SizeWE":
        _draw_resize_arrows(canvas, cx, cy, outer_tip=0.244 * sc, inner_gap=0.056 * sc, wing_w=0.074 * sc, wing_h=0.068 * sc, stroke_r=0.018 * (1.0 if is_soft else 1.25), angle=math.pi * 0.5, surface=surface)
    elif role == "SizeNWSE":
        _draw_resize_arrows(canvas, cx, cy, outer_tip=0.248 * sc, inner_gap=0.058 * sc, wing_w=0.074 * sc, wing_h=0.068 * sc, stroke_r=0.018 * (1.0 if is_soft else 1.25), angle=-math.pi * 0.25, surface=surface)
    elif role == "SizeNESW":
        _draw_resize_arrows(canvas, cx, cy, outer_tip=0.248 * sc, inner_gap=0.058 * sc, wing_w=0.074 * sc, wing_h=0.068 * sc, stroke_r=0.018 * (1.0 if is_soft else 1.25), angle=math.pi * 0.25, surface=surface)
    elif role == "SizeAll":
        _draw_size_all(canvas, cx, cy, outer_tip=0.268 * (1.0 if is_soft else 1.32), inner_gap=0.056 * (1.0 if is_soft else 1.22), wing_w=0.066 * (1.0 if is_soft else 1.30), wing_h=0.062 * (1.0 if is_soft else 1.30), stroke_r=0.016 * (1.0 if is_soft else 1.25), surface=surface)
    elif role == "ColResize":
        _draw_col_row_resize(canvas, cx, cy, scale=1.02 if is_soft else 1.34, vertical=False, pulse=0.0, surface=surface)
    elif role == "RowResize":
        _draw_col_row_resize(canvas, cx, cy, scale=1.02 if is_soft else 1.34, vertical=True, pulse=0.0, surface=surface)
    elif role == "Grab":
        _draw_grab_hand(canvas, cx, cy, scale=1.18 if is_soft else 1.62, closed=False, squeeze=0.0, surface=surface)
    elif role == "Grabbing":
        _draw_grab_hand(canvas, cx, cy, scale=1.20 if is_soft else 1.66, closed=True, squeeze=0.0, surface=surface)
    elif role == "ZoomIn":
        _draw_zoom_lens(canvas, 0.30 if is_soft else 0.42, 0.30 if is_soft else 0.42, scale=1.04 if is_soft else 1.38, is_in=True, pulse=0.0, surface=surface)
    elif role == "ZoomOut":
        _draw_zoom_lens(canvas, 0.30 if is_soft else 0.42, 0.30 if is_soft else 0.42, scale=1.04 if is_soft else 1.38, is_in=False, pulse=0.0, surface=surface)
    elif role == "Cell":
        _draw_cell_cross(canvas, cx, cy, scale=1.04 if is_soft else 1.38, pulse=0.0, surface=surface)
    elif role == "PanCenter":
        _draw_pan_center(canvas, cx, cy, scale=0.88 if is_soft else 1.48, pulse=0.0, surface=surface)


def _draw_dynamic_sdf_overlay(canvas: Canvas, theme: str, role: str, pose: CompanionPose) -> None:
    """Draw ONLY calm, liquid-glass 60 FPS SDF sparkle / orbit / shimmer overlays on steady primaries."""
    family, surface = theme_parts(theme)
    is_soft = family == "Soft-Companion"
    cx, cy = (0.34, 0.34) if is_soft else (0.50, 0.50)

    # Continuous traveling shimmer wave on directional autoscroll chevrons
    if role == "PanUp":
        _draw_pan_direction(canvas, cx, cy, scale=1.12 if is_soft else 1.48, angle=0.0, phase=pose.motion_offset, surface=surface)
        return
    if role == "PanDown":
        _draw_pan_direction(canvas, cx, cy, scale=1.12 if is_soft else 1.48, angle=math.pi, phase=pose.motion_offset, surface=surface)
        return
    if role == "PanLeft":
        _draw_pan_direction(canvas, cx, cy, scale=1.12 if is_soft else 1.48, angle=-math.pi * 0.5, phase=pose.motion_offset, surface=surface)
        return
    if role == "PanRight":
        _draw_pan_direction(canvas, cx, cy, scale=1.12 if is_soft else 1.48, angle=math.pi * 0.5, phase=pose.motion_offset, surface=surface)
        return

    if not is_soft:
        if role == "Arrow":
            hc_x, hc_y = 0.675, 0.635
            hc_r = 0.212 * (0.98 + 0.06 * pose.sparkle_pulse)
            sparkle_layer(canvas, hc_x, hc_y, hc_r, fill_color=_gemini_grad(canvas, hc_x, hc_y, hc_r, surface), angle=pose.sparkle_angle * 0.20, rim_w=_stroke_rim_w(canvas.size, factor=0.80), halo_w=0.0, concavity=0.020, surface=surface)
            mc_x, mc_y = 0.815, 0.365
            mc_r = 0.092 * (0.92 + 0.16 * pose.sparkle_pulse)
            sparkle_layer(canvas, mc_x, mc_y, mc_r, fill_color=_gold_grad(canvas, mc_x, mc_y, mc_r, surface), angle=pose.sparkle_angle, rim_w=_stroke_rim_w(canvas.size, factor=0.68), halo_w=0.0, concavity=0.020, surface=surface)
        elif role == "AppStarting":
            _draw_sparkle_swirl(canvas, 0.67, 0.67, orbit_r=0.175, theta=pose.sparkle_angle, pulse=pose.sparkle_pulse, star_scale=1.06, surface=surface, count=2)
        elif role == "Wait":
            _draw_sparkle_vortex(canvas, 0.50, 0.50, theta=pose.sparkle_angle, pulse=pose.sparkle_pulse, with_companion_core=False, surface=surface)
        elif role == "PanCenter":
            _draw_sparkle_swirl(canvas, 0.50, 0.50, orbit_r=0.33, theta=pose.sparkle_angle, pulse=pose.sparkle_pulse, star_scale=0.72, surface=surface, count=2)
        else:
            sr = 0.068 * (0.76 + 0.34 * pose.sparkle_pulse)
            sx, sy = (0.78, 0.22) if role not in ("Copy", "Alias", "Help") else (0.78, 0.78)
            fill_fn = _gold_grad if role in ("Help", "ZoomOut", "UpArrow", "NWPen") else _gemini_grad
            sparkle_layer(canvas, sx, sy, sr, fill_color=fill_fn(canvas, sx, sy, sr, surface), angle=pose.sparkle_angle, alpha=0.55 + 0.45 * pose.sparkle_pulse, rim_w=_stroke_rim_w(canvas.size, factor=0.68), halo_w=0.0, concavity=0.020, surface=surface)
        return

    # Soft-Companion calm liquid-glass starlight overlays (avatar & tools stay 100% razor-sharp!)
    if role == "AppStarting":
        _draw_sparkle_swirl(canvas, 0.66, 0.66, orbit_r=0.255, theta=pose.sparkle_angle, pulse=pose.sparkle_pulse, star_scale=0.76, surface=surface, count=2)
    elif role == "Wait":
        _draw_sparkle_vortex(canvas, 0.50, 0.50, theta=pose.sparkle_angle, pulse=pose.sparkle_pulse, with_companion_core=True, surface=surface)
    elif role == "PanCenter":
        _draw_sparkle_swirl(canvas, 0.34, 0.34, orbit_r=0.220, theta=pose.sparkle_angle, pulse=pose.sparkle_pulse, star_scale=0.48, surface=surface, count=2)
    elif role == "Arrow":
        sr = 0.056 + 0.022 * pose.sparkle_pulse
        hw = max(0.55, 0.72 * (canvas.size / 32.0))
        sparkle_layer(canvas, 0.82, 0.25, sr, fill_color=_gold_grad(canvas, 0.82, 0.25, sr, surface), angle=pose.sparkle_angle, alpha=0.72 + 0.28 * pose.sparkle_pulse, rim_w=_stroke_rim_w(canvas.size, factor=0.62), halo_w=hw, surface=surface)
    elif role == "No":
        sr = 0.054 + 0.022 * pose.hiss_pulse
        hw = max(0.55, 0.72 * (canvas.size / 32.0))
        sparkle_layer(canvas, 0.80, 0.22, sr, fill_color=_no_grad(canvas, 0.80, 0.22, sr, surface), angle=pose.sparkle_angle, alpha=0.72 + 0.28 * pose.hiss_pulse, rim_w=_stroke_rim_w(canvas.size, factor=0.62), halo_w=hw, surface=surface)
    else:
        # Subtle jewel-like corner mini-sparkle with adaptive halo so it pops on BOTH #FFFFFF and #111111
        sr = 0.054 + 0.022 * pose.sparkle_pulse
        hw = max(0.55, 0.72 * (canvas.size / 32.0))
        sx, sy = (0.78, 0.24) if role in ("Help", "Hand", "Copy", "Alias", "Pin", "Person") else (0.82, 0.20)
        fill_fn = _gold_grad if role in ("Help", "ZoomOut", "UpArrow", "NWPen") else _gemini_grad
        sparkle_layer(canvas, sx, sy, sr, fill_color=fill_fn(canvas, sx, sy, sr, surface), angle=pose.sparkle_angle, alpha=0.70 + 0.30 * pose.sparkle_pulse, rim_w=_stroke_rim_w(canvas.size, factor=0.62), halo_w=hw, surface=surface)


_ROLE_EXPRESSION: dict[str, str] = {
    "Arrow": "normal",
    "Help": "wide_eyes",
    "AppStarting": "normal",
    "Wait": "dizzy",
    "Crosshair": "aim",
    "IBeam": "glasses",
    "NWPen": "blep",
    "No": "hiss",
    "SizeNS": "effort",
    "SizeWE": "effort",
    "SizeNWSE": "effort",
    "SizeNESW": "effort",
    "SizeAll": "effort",
    "UpArrow": "normal",
    "Hand": "starry",
    "Pin": "normal",
    "Person": "blush_heart",
    "PanCenter": "wide_eyes",
    "PanUp": "dash",
    "PanDown": "dash",
    "PanLeft": "dash",
    "PanRight": "dash",
    "Grab": "starry",
    "Grabbing": "cling",
    "ZoomIn": "wide_eyes",
    "ZoomOut": "squint",
    "Copy": "wink",
    "Alias": "wink",
    "ColResize": "effort",
    "RowResize": "effort",
    "Cell": "aim",
    "VerticalText": "glasses",
}


def _avatar_layout_for_role(role: str) -> tuple[float, float, float]:
    if role == "Arrow":
        return (0.655, 0.655, 0.58)
    if role == "AppStarting":
        return (0.66, 0.66, 0.48)
    if role == "Wait":
        return (0.50, 0.50, 0.46)
    if role == "No":
        return (0.66, 0.66, 0.56)
    if role in ("Crosshair", "SizeAll"):
        return (0.715, 0.715, 0.48)
    if role in ("PanCenter", "SizeNWSE"):
        return (0.745, 0.745, 0.44)
    if role in ("ZoomIn", "ZoomOut"):
        return (0.735, 0.720, 0.46)
    if role in ("ColResize", "RowResize", "Cell", "Grab", "Grabbing"):
        return (0.715, 0.715, 0.48)
    return (0.675, 0.675, 0.54)


def _draw_cat_paws_overlay(
    overlay: Canvas,
    av_cx: float,
    av_cy: float,
    av_ratio: float,
    *,
    wave: float,
    clutching: bool,
    surface: str,
) -> None:
    """Two adorable pastel-lavender cat paws with pink toe-beans waving (Grab) or clutching cheeks (Grabbing)."""
    px, py = overlay.nx, overlay.ny
    sp = get_surface_palette(surface)
    s = av_ratio
    if clutching:
        sq = 0.012 * math.sin(2.0 * math.pi * wave)
        left_p = (av_cx - 0.39 * s + sq, av_cy + 0.30 * s)
        right_p = (av_cx + 0.39 * s - sq, av_cy + 0.30 * s)
    else:
        w1 = 0.028 * math.sin(2.0 * math.pi * wave)
        w2 = -0.028 * math.sin(2.0 * math.pi * wave)
        left_p = (av_cx - 0.42 * s, av_cy + 0.34 * s + w1)
        right_p = (av_cx + 0.42 * s, av_cy + 0.34 * s + w2)

    pr = 0.088 * s
    paw_rim = "#6e5a94" if surface == "light" else "#3f3068"
    for (kx, ky) in (left_p, right_p):
        kx = max(0.08, min(0.935, kx))
        ky = max(0.08, min(0.935, ky))
        d_pad = sd_ellipse(px, py, kx, ky, pr * 1.04, pr * 0.90)
        d_t1 = sd_circle(px, py, kx - pr * 0.56, ky - pr * 0.68, pr * 0.35)
        d_t2 = sd_circle(px, py, kx, ky - pr * 0.86, pr * 0.37)
        d_t3 = sd_circle(px, py, kx + pr * 0.56, ky - pr * 0.68, pr * 0.35)
        d_paw = smin(d_pad, np.minimum(d_t1, np.minimum(d_t2, d_t3)), 0.012 * s)
        fill_col = "#f5eeff" if surface == "light" else "#e8dcff"
        overlay.paint_sdf_element(
            overlay.to_px(d_paw),
            fill_col,
            rim_w=max(0.45, _stroke_rim_w(overlay.size, factor=0.45)),
            halo_w=0.0,
            rim_color=paw_rim,
            halo_color=sp.halo,
            halo_alpha=0.0,
            shadow_alpha=0.14,
            shadow_color=sp.shadow_color,
            companion=False,
        )
        # Cute pastel pink toe-beans
        d_beans = np.minimum(
            sd_circle(px, py, kx, ky + pr * 0.12, pr * 0.35),
            np.minimum(
                sd_circle(px, py, kx - pr * 0.48, ky - pr * 0.58, pr * 0.17),
                sd_circle(px, py, kx + pr * 0.48, ky - pr * 0.58, pr * 0.17),
            ),
        )
        overlay.paint_mask(overlay.to_px(d_beans), "#ffa6c9", alpha=0.88)


def _draw_sweat_drop_overlay(overlay: Canvas, x: float, y: float, *, fall_t: float, scale: float = 1.0) -> None:
    """Glossy cyan anime sweat teardrop smoothly sliding downward."""
    px, py = overlay.nx, overlay.ny
    t = max(0.0, min(1.0, float(fall_t)))
    fade = min(1.0, t / 0.16) * min(1.0, (1.0 - t) / 0.24)
    if fade <= 0.01:
        return
    dy = (0.45 * t + 0.55 * t * t) * 0.105 * scale
    sy = y + dy
    r = 0.036 * scale
    d_body = sd_circle(px, py, x, sy + r * 0.35, r)
    d_tip = sd_rounded_triangle(px, py, (x, sy - r * 1.18), (x - r * 0.74, sy + r * 0.18), (x + r * 0.74, sy + r * 0.18), r * 0.24)
    d_drop = smin(d_body, d_tip, r * 0.25)
    overlay.paint_sdf_element(
        overlay.to_px(d_drop),
        "#45d6ff",
        alpha=fade,
        rim_w=max(0.60, _stroke_rim_w(overlay.size, factor=0.66)),
        halo_w=0.0,
        rim_color="#1b4965",
        halo_color="#ffffff",
        halo_alpha=0.0,
        shadow_alpha=0.14,
        shadow_color="#000000",
        companion=False,
    )
    d_glint = sd_circle(px, py, x - r * 0.28, sy + r * 0.04, r * 0.26)
    overlay.paint_mask(overlay.to_px(d_glint), "#ffffff", alpha=0.95 * fade)


def _draw_floating_heart_overlay(overlay: Canvas, x: float, y: float, *, rise_t: float, scale: float = 1.0) -> None:
    """Plump rose-pink heart drifting upward smoothly beside 小Gem's ear."""
    px, py = overlay.nx, overlay.ny
    t = max(0.0, min(1.0, float(rise_t)))
    fade = min(1.0, t / 0.18) * min(1.0, (1.0 - t) / 0.24)
    if fade <= 0.01:
        return
    hy = y - t * 0.095 * scale
    hx = x + math.sin(t * math.pi * 2.0) * 0.014 * scale
    pulse = 0.72 + 0.34 * math.sin(math.pi * t)
    r = 0.036 * scale * pulse
    d_l = sd_circle(px, py, hx - r * 0.48, hy - r * 0.22, r * 0.56)
    d_r = sd_circle(px, py, hx + r * 0.48, hy - r * 0.22, r * 0.56)
    d_b = sd_rounded_triangle(px, py, (hx - r * 0.94, hy + r * 0.02), (hx + r * 0.94, hy + r * 0.02), (hx, hy + r * 1.05), r * 0.14)
    d_h = smin(np.minimum(d_l, d_r), d_b, r * 0.12)
    overlay.paint_sdf_element(
        overlay.to_px(d_h),
        "#ff6b9d",
        alpha=fade,
        rim_w=max(0.55, _stroke_rim_w(overlay.size, factor=0.58)),
        halo_w=0.0,
        rim_color="#6b1d3d",
        halo_color="#ffffff",
        halo_alpha=0.0,
        shadow_alpha=0.0,
        shadow_color="#000000",
        companion=False,
    )
    d_glint = sd_circle(px, py, hx - r * 0.38, hy - r * 0.36, r * 0.20)
    overlay.paint_mask(overlay.to_px(d_glint), "#fff0f6", alpha=0.90 * fade)


def _draw_glasses_glint_overlay(overlay: Canvas, av_cx: float, av_cy: float, av_ratio: float, *, sweep_t: float) -> None:
    """Crisp angled specular glint sweeping smoothly across 小Gem's reading-glasses lenses."""
    px, py = overlay.nx, overlay.ny
    t = float(sweep_t)
    # Lens centers in avatar normalized space (331/901=0.367, 569/901=0.631, y=604/901=0.670)
    s = av_ratio
    lx_base = av_cx + (0.367 - 0.5) * s
    rx_base = av_cx + (0.631 - 0.5) * s
    ly = av_cy + (0.670 - 0.5) * s
    r_lens = 0.098 * s
    off = (t * 2.0 - 1.0) * r_lens * 1.25
    alpha = math.sin(math.pi * max(0.0, min(1.0, t))) * 0.72
    if alpha <= 0.05:
        return
    for cx_l in (lx_base, rx_base):
        d_lens = sd_circle(px, py, cx_l, ly, r_lens * 0.86)
        d_bar = sd_capsule(px, py, cx_l + off - 0.018 * s, ly + 0.055 * s, cx_l + off + 0.022 * s, ly - 0.055 * s, 0.012 * s)
        d_clip = np.maximum(d_lens, d_bar)
        overlay.paint_mask(overlay.to_px(d_clip), "#ffffff", alpha=alpha)


def _draw_speed_wind_lines_overlay(overlay: Canvas, cx: float, cy: float, *, angle: float, phase: float, surface: str) -> None:
    """Three crisp anime motion streaks zipping smoothly along scroll axis (PanUp/Down/Left/Right)."""
    lx, ly = _rotate_local(overlay.nx, overlay.ny, cx, cy, angle)
    col = "#7dd3fc" if surface == "dark" else "#3b82f6"
    for idx, (ox, ln, shift) in enumerate(((-0.20, 0.15, 0.0), (0.0, 0.18, 0.33), (0.20, 0.15, 0.66))):
        u = (float(phase) + shift) % 1.0
        # Travel from bottom (+Y) toward top (-Y) in rotated scroll coords
        y_head = 0.22 - u * 0.56
        alpha = max(0.32, math.sin(math.pi * u)) * 0.88
        d_ln = sd_capsule(lx, ly, ox, y_head, ox, y_head + ln, 0.013)
        overlay.paint_mask(overlay.to_px(d_ln), col, alpha=alpha)


def _draw_post_avatar_props(rgba: np.ndarray, theme: str, role: str, pose: CompanionPose) -> np.ndarray:
    """Draw expressive, role-matched 60 FPS SDF props cleanly on top of steady 小Gem avatar."""
    family, surface = theme_parts(theme)
    if family != "Soft-Companion":
        return rgba

    av_cx, av_cy, av_ratio = _avatar_layout_for_role(role)
    p = float(pose.sparkle_pulse)
    m = float(pose.motion_offset)
    ss = _ss_for_size(rgba.shape[1], 4)
    overlay = Canvas(rgba.shape[1], supersample=ss)
    has_prop = False

    if role == "Grab":
        _draw_cat_paws_overlay(overlay, av_cx, av_cy, av_ratio, wave=m, clutching=False, surface=surface)
        has_prop = True
    elif role == "Grabbing":
        _draw_cat_paws_overlay(overlay, av_cx, av_cy, av_ratio, wave=m, clutching=True, surface=surface)
        _draw_sweat_drop_overlay(overlay, min(0.92, av_cx + 0.34 * av_ratio), av_cy - 0.22 * av_ratio, fall_t=m, scale=1.25)
        has_prop = True
    elif role in ("SizeNS", "SizeWE", "SizeNWSE", "SizeNESW", "SizeAll", "ColResize", "RowResize"):
        _draw_sweat_drop_overlay(overlay, min(0.92, av_cx + 0.34 * av_ratio), av_cy - 0.26 * av_ratio, fall_t=m, scale=1.32)
        has_prop = True
    elif role == "Person":
        _draw_floating_heart_overlay(overlay, min(0.90, av_cx + 0.30 * av_ratio), av_cy - 0.32 * av_ratio, rise_t=m, scale=0.96)
        has_prop = True
    elif role in ("IBeam", "VerticalText"):
        _draw_glasses_glint_overlay(overlay, av_cx, av_cy, av_ratio, sweep_t=p)
        has_prop = True
    elif role == "Pin":
        # Expanding vivid lavender location radar ring
        t = max(0.0, min(1.0, m))
        fade = min(1.0, t / 0.14) * ((1.0 - t) ** 1.25)
        if fade > 0.01:
            r_ring = 0.062 + 0.095 * t
            d_r = np.abs(sd_circle(overlay.nx, overlay.ny, 0.585, 0.215, r_ring)) - 0.015
            overlay.paint_mask(overlay.to_px(d_r), "#8b5cf6" if surface == "light" else "#c4b5fd", alpha=fade * 0.92)
            has_prop = True
    elif role == "Copy":
        # Translucent floating emerald mini '+' echo rising up-right from copy badge
        t = max(0.0, min(1.0, m))
        fade = math.sin(math.pi * t)
        if fade > 0.02:
            ex = 0.63 + 0.06 * t
            ey = 0.19 - 0.07 * t
            d_e = np.minimum(
                sd_capsule(overlay.nx, overlay.ny, ex - 0.042, ey, ex + 0.042, ey, 0.013),
                sd_capsule(overlay.nx, overlay.ny, ex, ey - 0.042, ex, ey + 0.042, 0.013),
            )
            overlay.paint_mask(overlay.to_px(d_e), "#22c55e" if surface == "light" else "#4ade80", alpha=fade * 0.94)
            has_prop = True
    elif role == "PanUp":
        _draw_speed_wind_lines_overlay(overlay, 0.34, 0.34, angle=0.0, phase=m, surface=surface)
        has_prop = True
    elif role == "PanDown":
        _draw_speed_wind_lines_overlay(overlay, 0.34, 0.34, angle=math.pi, phase=m, surface=surface)
        has_prop = True
    elif role == "PanLeft":
        _draw_speed_wind_lines_overlay(overlay, 0.34, 0.34, angle=-math.pi * 0.5, phase=m, surface=surface)
        has_prop = True
    elif role == "PanRight":
        _draw_speed_wind_lines_overlay(overlay, 0.34, 0.34, angle=math.pi * 0.5, phase=m, surface=surface)
        has_prop = True

    if not has_prop:
        return rgba

    out_img = Image.fromarray(rgba, mode="RGBA")
    out_img.alpha_composite(Image.fromarray(overlay.to_straight_rgba(), mode="RGBA"))
    return np.asarray(out_img, dtype=np.uint8)


def _apply_avatar_companion(rgba: np.ndarray, theme: str, role: str, pose: CompanionPose) -> np.ndarray:
    family, surface = theme_parts(theme)
    if family != "Soft-Companion":
        return rgba

    expression = _ROLE_EXPRESSION.get(role, "normal")
    if role == "Arrow" and pose.blink >= 0.45:
        expression = "blink"
    elif role == "Pin" and pose.sparkle_pulse >= 0.88:
        expression = "blink"

    cx, cy, ratio = _avatar_layout_for_role(role)

    # Strictly ZERO whole-head wobble (head_dx=0, head_dy=0, tilt=0, scale_mul=1.0)!
    return composite_avatar(
        rgba,
        expression=expression,
        cx=cx,
        cy=cy,
        target_ratio=ratio,
        tilt_rad=0.0,
        scale_mul=1.0,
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
    if role not in ALL_ROLES:
        raise ValueError(f"Unknown role {role!r}")

    ss = _ss_for_size(size, supersample)
    canvas = Canvas(size, supersample=ss)
    if base_canvas is not None:
        canvas.buf = base_canvas.buf.copy()
    else:
        _draw_static_primary(canvas, theme, role)

    _draw_dynamic_sdf_overlay(canvas, theme, role, pose)
    rgba = canvas.to_straight_rgba()
    rgba = _apply_avatar_companion(rgba, theme, role, pose)
    return _draw_post_avatar_props(rgba, theme, role, pose)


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
    for sub in ("Motions", "Shapes", "Extended"):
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
    """Generate a single self-contained 32-role full-animated cursor theme (17 native + 15 extended)."""
    if theme not in THEME_NAMES:
        raise ValueError(f"Unknown theme {theme!r}")
    if fps not in SUPPORTED_FPS:
        raise ValueError(f"Unsupported fps={fps!r}; expected one of {SUPPORTED_FPS}")

    theme_dir = Path(output_dir)
    _clean_theme_subdirs(theme_dir)
    role_map = ROLE_FILES[theme]
    all_map = {**role_map, **EXTENDED_ROLE_FILES}

    if progress_cb:
        progress_cb(f"[{theme}@{fps}fps] Normal-Still.cur")
    still_imgs = {sz: render_role_frame(theme, "Arrow", sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
    write_cur(theme_dir / "Normal-Still.cur", still_imgs, hotspots_for_sizes(theme, "Arrow", CUR_SIZES))

    for role in ALL_ROLES:
        rel = all_map[role]
        timeline = build_role_timeline(theme, role, fps=fps)
        if progress_cb:
            progress_cb(f"[{theme}@{fps}fps] {role} -> {rel} ({timeline.unique_frame_count}u/{timeline.step_count}s)")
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
        "Version": "4.0.0",
        "Theme": theme,
        "Fps": int(fps),
        "Roles": {role: role_map[role] for role in CANONICAL_ROLES},
        "ExtendedRoles": {role: EXTENDED_ROLE_FILES[role] for role in EXTENDED_ROLES},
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
    """Generate separated `themes/<fps>fps/<Theme>` 32-role full-animated editions reusing static bases."""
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
    all_map = {**role_map, **EXTENDED_ROLE_FILES}

    if progress_cb:
        progress_cb(f"[{theme}] Normal-Still.cur -> {list(fps_modes)} fps")
    still_imgs = {sz: render_role_frame(theme, "Arrow", sz, CompanionPose(), supersample=supersample) for sz in CUR_SIZES}
    still_bytes = encode_cur(still_imgs, hotspots_for_sizes(theme, "Arrow", CUR_SIZES))
    for tdir in edition_dirs.values():
        (tdir / "Normal-Still.cur").write_bytes(still_bytes)

    for role in ALL_ROLES:
        rel = all_map[role]
        hs_map = hotspots_for_sizes(theme, role, ANI_SIZES)
        base_cache = _make_static_base_cache(theme, role, ANI_SIZES, supersample)
        for fps in fps_modes:
            timeline = build_role_timeline(theme, role, fps=fps)
            if progress_cb:
                progress_cb(f"[{theme}@{fps}fps] {role} -> {rel} ({timeline.unique_frame_count}u/{timeline.step_count}s)")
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
            "Version": "4.0.0",
            "Theme": theme,
            "Fps": int(fps),
            "Roles": {role: role_map[role] for role in CANONICAL_ROLES},
            "ExtendedRoles": {role: EXTENDED_ROLE_FILES[role] for role in EXTENDED_ROLES},
        }
        (tdir / "Scheme.json").write_text(json.dumps(scheme, indent=2) + "\n", encoding="utf-8")

    return edition_dirs
