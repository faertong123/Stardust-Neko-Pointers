"""Vectorized NumPy 2D analytical SDF engine, 4x4 SSAA, and dual-layer adaptive halo compositor."""

from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Sequence

import numpy as np

from engine.binary_io import unpremultiply_rgba
from engine.palette import HALO_SPEC, PALETTE, get_surface_palette, hex_to_rgb, hex_to_rgba


def make_grid(size: int, supersample: int = 4) -> tuple[np.ndarray, np.ndarray]:
    """Build normalized [0, 1] x [0, 1] coordinate grids at `size * supersample` resolution."""
    if size <= 0 or supersample <= 0:
        raise ValueError(f"size and supersample must be positive, got {(size, supersample)}")
    dim = size * supersample
    coords = (np.arange(dim, dtype=np.float32) + 0.5) / np.float32(dim)
    nx, ny = np.meshgrid(coords, coords)
    return nx, ny


def smin(d1: np.ndarray | float, d2: np.ndarray | float, k: float) -> np.ndarray:
    """Polynomial smooth minimum (union) of two signed distance fields."""
    if k <= 0.0:
        return np.minimum(d1, d2)
    h = np.clip(0.5 + 0.5 * (d2 - d1) / k, 0.0, 1.0)
    return d2 * (1.0 - h) + d1 * h - k * h * (1.0 - h)


def smax(d1: np.ndarray | float, d2: np.ndarray | float, k: float) -> np.ndarray:
    """Polynomial smooth maximum (intersection) of two signed distance fields."""
    return -smin(-d1, -d2, k)


def _rotate_local(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    angle: float,
) -> tuple[np.ndarray, np.ndarray]:
    dx = px - cx
    dy = py - cy
    if angle == 0.0:
        return dx, dy
    c = math.cos(angle)
    s = math.sin(angle)
    lx = c * dx + s * dy
    ly = -s * dx + c * dy
    return lx, ly


def sd_circle(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    r: float,
) -> np.ndarray:
    """Exact SDF of a circle."""
    return np.hypot(px - cx, py - cy) - r


def sd_ellipse(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    rx: float,
    ry: float,
    angle: float = 0.0,
) -> np.ndarray:
    """Gradient-normalized SDF of a rotated ellipse with uniform stroke distance."""
    lx, ly = _rotate_local(px, py, cx, cy, angle)
    rx_s = max(1e-6, float(rx))
    ry_s = max(1e-6, float(ry))
    k0 = np.hypot(lx / rx_s, ly / ry_s)
    k1 = np.hypot(lx / (rx_s * rx_s), ly / (ry_s * ry_s))
    return np.where(k1 > 1e-8, (k0 * (k0 - 1.0)) / np.maximum(k1, 1e-8), -min(rx_s, ry_s))


def sd_capsule(
    px: np.ndarray,
    py: np.ndarray,
    ax: float,
    ay: float,
    bx: float,
    by: float,
    r: float,
) -> np.ndarray:
    """Exact SDF of a rounded line segment (capsule)."""
    pax = px - ax
    pay = py - ay
    bax = bx - ax
    bay = by - ay
    denom = max(1e-12, bax * bax + bay * bay)
    h = np.clip((pax * bax + pay * bay) / denom, 0.0, 1.0)
    return np.hypot(pax - bax * h, pay - bay * h) - r


def sd_rounded_box(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    half_w: float,
    half_h: float,
    r: float,
    angle: float = 0.0,
) -> np.ndarray:
    """Exact SDF of a rotated rounded rectangle with corner radius `r`."""
    lx, ly = _rotate_local(px, py, cx, cy, angle)
    r_clamped = max(0.0, min(float(r), float(half_w), float(half_h)))
    qx = np.abs(lx) - (half_w - r_clamped)
    qy = np.abs(ly) - (half_h - r_clamped)
    outside = np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0))
    inside = np.minimum(np.maximum(qx, qy), 0.0)
    return outside + inside - r_clamped


def sd_rounded_polygon(
    px: np.ndarray,
    py: np.ndarray,
    vertices: Sequence[tuple[float, float]],
    r: float,
) -> np.ndarray:
    """Exact SDF of a simple polygon expanded/rounded by corner radius `r`."""
    pts = np.asarray(vertices, dtype=np.float32)
    if pts.ndim != 2 or pts.shape[1] != 2 or len(pts) < 3:
        raise ValueError(f"Expected (N>=3, 2) polygon vertices, got {pts.shape}")

    vx = pts[:, 0]
    vy = pts[:, 1]
    vx_prev = np.roll(vx, 1)
    vy_prev = np.roll(vy, 1)

    d2 = (px - vx[0]) ** 2 + (py - vy[0]) ** 2
    inside = np.ones(px.shape, dtype=bool)
    parity = np.zeros(px.shape, dtype=bool)

    n = len(pts)
    for i in range(n):
        ax, ay = float(vx_prev[i]), float(vy_prev[i])
        bx, by = float(vx[i]), float(vy[i])
        ex, ey = ax - bx, ay - by
        wx, wy = px - bx, py - by
        denom = max(1e-12, ex * ex + ey * ey)
        t = np.clip((wx * ex + wy * ey) / denom, 0.0, 1.0)
        dx = wx - ex * t
        dy = wy - ey * t
        d2 = np.minimum(d2, dx * dx + dy * dy)

        cond1 = py >= by
        cond2 = py < ay
        cond3 = (ex * wy) > (ey * wx)
        flip = (cond1 & cond2 & cond3) | ((~cond1) & (~cond2) & (~cond3))
        parity ^= flip

    sign = np.where(parity, -1.0, 1.0)
    return sign * np.sqrt(d2) - float(r)


def sd_rounded_triangle(
    px: np.ndarray,
    py: np.ndarray,
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    r: float,
) -> np.ndarray:
    """Exact SDF of a rounded triangle."""
    return sd_rounded_polygon(px, py, (p0, p1, p2), r)


def _sample_quad_bezier(
    p0: tuple[float, float],
    p1: tuple[float, float],
    p2: tuple[float, float],
    steps: int,
    *,
    include_end: bool = False,
) -> list[tuple[float, float]]:
    pts: list[tuple[float, float]] = []
    count = steps + 1 if include_end else steps
    for i in range(count):
        t = i / float(steps)
        mt = 1.0 - t
        x = mt * mt * p0[0] + 2.0 * mt * t * p1[0] + t * t * p2[0]
        y = mt * mt * p0[1] + 2.0 * mt * t * p1[1] + t * t * p2[1]
        pts.append((x, y))
    return pts


def sd_gemini_sparkle(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    r_outer: float,
    concavity: float = 0.020,
    tip_r_ratio: float = 0.075,
    angle: float = 0.0,
) -> np.ndarray:
    """True concave-arc Gemini 4-point star sampled from 4 quadratic Bézier curves."""
    lx, ly = _rotate_local(px, py, cx, cy, angle)
    tip_r = max(1e-4, float(r_outer) * float(tip_r_ratio))
    r_in = max(1e-4, float(r_outer) - tip_r)
    k = float(concavity) * r_in

    steps = 18
    verts: list[tuple[float, float]] = []
    verts.extend(_sample_quad_bezier((0.0, -r_in), (k, -k), (r_in, 0.0), steps))
    verts.extend(_sample_quad_bezier((r_in, 0.0), (k, k), (0.0, r_in), steps))
    verts.extend(_sample_quad_bezier((0.0, r_in), (-k, k), (-r_in, 0.0), steps))
    verts.extend(_sample_quad_bezier((-r_in, 0.0), (-k, -k), (0.0, -r_in), steps))
    return sd_rounded_polygon(lx, ly, verts, tip_r)


def sd_star4_rounded(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    r_outer: float,
    r_inner: float | None = None,
    tip_r: float | None = None,
    angle: float = 0.0,
    concavity: float = 0.020,
) -> np.ndarray:
    """Backward-compatible wrapper returning a true curved concave-arc Gemini 4-point sparkle."""
    if tip_r is not None and r_outer > 0:
        tip_ratio = max(0.055, min(0.14, float(tip_r) / float(r_outer)))
    else:
        tip_ratio = 0.075
    return sd_gemini_sparkle(
        px,
        py,
        cx,
        cy,
        r_outer,
        concavity=concavity,
        tip_r_ratio=tip_ratio,
        angle=angle,
    )


def sd_ring_arc(
    px: np.ndarray,
    py: np.ndarray,
    cx: float,
    cy: float,
    radius: float,
    thickness: float,
    start_angle: float,
    sweep_angle: float,
) -> np.ndarray:
    """Exact analytical SDF of a circular arc with smooth rounded endcaps."""
    half_sweep = max(1e-5, min(math.pi, abs(float(sweep_angle)) * 0.5))
    mid_angle = float(start_angle) + 0.5 * float(sweep_angle)

    # Rotate so the arc's bisector points along +Y (Inigo Quilez sdArc convention)
    lx, ly = _rotate_local(px, py, cx, cy, mid_angle - math.pi * 0.5)
    lx = np.abs(lx)

    sc_x = math.sin(half_sweep)
    sc_y = math.cos(half_sweep)
    inside_sector = (sc_y * lx) < (sc_x * ly)
    d_arc = np.where(
        inside_sector,
        np.abs(np.hypot(lx, ly) - radius),
        np.hypot(lx - radius * sc_x, ly - radius * sc_y),
    )
    return d_arc - float(thickness)


def _to_premul_array(
    color: str | tuple[int, int, int, int] | tuple[float, float, float, float] | np.ndarray,
    shape: tuple[int, int],
    alpha_mul: float = 1.0,
) -> np.ndarray:
    """Convert hex color, RGBA tuple, or (H, W, 4) float/uint8 array into premultiplied float32."""
    if isinstance(color, str):
        r, g, b, a = hex_to_rgba(color, alpha_mul)
        rf, gf, bf, af = r / 255.0, g / 255.0, b / 255.0, a / 255.0
        out = np.empty((*shape, 4), dtype=np.float32)
        out[..., 0] = rf * af
        out[..., 1] = gf * af
        out[..., 2] = bf * af
        out[..., 3] = af
        return out

    if isinstance(color, np.ndarray):
        arr = color.astype(np.float32, copy=False)
        if arr.max() > 1.0 or np.issubdtype(color.dtype, np.integer):
            arr = arr / np.float32(255.0)
        a = np.clip(arr[..., 3:4] * np.float32(alpha_mul), 0.0, 1.0)
        out = np.empty((*shape, 4), dtype=np.float32)
        out[..., :3] = np.clip(arr[..., :3], 0.0, 1.0) * a
        out[..., 3:4] = a
        return out

    vals = tuple(color)
    if len(vals) == 3:
        r, g, b = vals
        a = 255 if max(vals) > 1.0 else 1.0
    elif len(vals) == 4:
        r, g, b, a = vals
    else:
        raise ValueError(f"Expected 3 or 4 color components, got {vals}")

    if any(isinstance(v, int) for v in vals) or max(vals) > 1.0:
        rf, gf, bf, af = r / 255.0, g / 255.0, b / 255.0, (a / 255.0) * alpha_mul
    else:
        rf, gf, bf, af = float(r), float(g), float(b), float(a) * alpha_mul
    af = max(0.0, min(1.0, af))
    out = np.empty((*shape, 4), dtype=np.float32)
    out[..., 0] = rf * af
    out[..., 1] = gf * af
    out[..., 2] = bf * af
    out[..., 3] = af
    return out


class Canvas:
    """Supersampled premultiplied RGBA SDF canvas with dual-layer adaptive halo compositing."""

    def __init__(self, size: int, supersample: int = 4) -> None:
        self.size = int(size)
        self.supersample = int(supersample)
        self.scale = float(size) / 32.0
        self.nx, self.ny = make_grid(self.size, self.supersample)
        self.shape = self.nx.shape
        self.buf = np.zeros((*self.shape, 4), dtype=np.float32)

    def to_px(self, d_norm: np.ndarray | float) -> np.ndarray | float:
        """Convert normalized [0, 1] SDF distance into output pixel units."""
        return d_norm * np.float32(self.size)

    @staticmethod
    def coverage(d_px: np.ndarray, aa_px: float = 0.28) -> np.ndarray:
        """Smooth anti-aliased SDF coverage in [0, 1]."""
        w = max(1e-4, float(aa_px))
        t = np.clip(0.5 - d_px / (2.0 * w), 0.0, 1.0)
        return (t * t * (3.0 - 2.0 * t)).astype(np.float32)

    def composite_premul(self, src_premul: np.ndarray, mask: np.ndarray | None = None) -> None:
        """Porter-Duff source-over composite in premultiplied RGBA space."""
        if mask is not None:
            m = mask[..., None]
            src = src_premul * m
        else:
            src = src_premul
        inv_a = 1.0 - np.clip(src[..., 3:4], 0.0, 1.0)
        self.buf = src + self.buf * inv_a

    def paint_mask(
        self,
        d_px: np.ndarray,
        fill_color: str | tuple | np.ndarray,
        *,
        alpha: float = 1.0,
        aa_px: float = 0.28,
    ) -> None:
        """Paint an SDF mask without outer rim/halo (for internal layers/eyes/highlights)."""
        cov = self.coverage(d_px, aa_px=aa_px)
        src = _to_premul_array(fill_color, self.shape, alpha_mul=alpha)
        self.composite_premul(src, cov)

    def paint_drop_shadow(
        self,
        d_px: np.ndarray,
        *,
        dx_px: float,
        dy_px: float,
        spread_px: float = 0.0,
        blur_px: float = 1.4,
        color: str = "#130B24",
        alpha: float = 0.22,
    ) -> None:
        """Composite a fast vectorized soft Fluent elevation drop shadow from an SDF field."""
        if alpha <= 0.0:
            return
        h, w = d_px.shape
        sx = int(round(float(dx_px) * self.supersample))
        sy = int(round(float(dy_px) * self.supersample))

        shifted = np.full((h, w), 1e4, dtype=np.float32)
        src_y0 = max(0, -sy)
        src_y1 = min(h, h - sy)
        dst_y0 = max(0, sy)
        dst_y1 = dst_y0 + max(0, src_y1 - src_y0)

        src_x0 = max(0, -sx)
        src_x1 = min(w, w - sx)
        dst_x0 = max(0, sx)
        dst_x1 = dst_x0 + max(0, src_x1 - src_x0)

        if src_y1 > src_y0 and src_x1 > src_x0:
            shifted[dst_y0:dst_y1, dst_x0:dst_x1] = d_px[src_y0:src_y1, src_x0:src_x1]

        cov = self.coverage(shifted - float(spread_px), aa_px=max(0.5, float(blur_px)))
        src = _to_premul_array(color, self.shape, alpha_mul=alpha)
        self.composite_premul(src, cov)

    def paint_sdf_element(
        self,
        d_px: np.ndarray,
        fill_color: str | tuple | np.ndarray,
        *,
        alpha: float = 1.0,
        rim_w: float | None = None,
        halo_w: float | None = None,
        rim_color: str = HALO_SPEC.rim_color,
        halo_color: str = HALO_SPEC.outer_color,
        halo_alpha: float = HALO_SPEC.outer_alpha,
        shadow_alpha: float = 0.0,
        shadow_color: str = "#130B24",
        shadow_dx: float | None = None,
        shadow_dy: float | None = None,
        shadow_blur: float | None = None,
        companion: bool = False,
        draw_halo: bool = True,
        draw_rim: bool = True,
        aa_px: float = 0.28,
    ) -> None:
        """Composite soft drop shadow -> optional outer halo -> structural rim -> core fill."""
        rw = HALO_SPEC.rim_width(self.size, companion=companion) if rim_w is None else float(rim_w)
        hw = HALO_SPEC.outer_width(self.size) if halo_w is None else float(halo_w)

        if shadow_alpha > 0.0:
            sc = self.scale
            self.paint_drop_shadow(
                d_px,
                dx_px=(0.45 * sc if shadow_dx is None else float(shadow_dx)),
                dy_px=(0.82 * sc if shadow_dy is None else float(shadow_dy)),
                spread_px=(rw if draw_rim else 0.0) + 0.12 * sc,
                blur_px=(max(0.95, 1.35 * sc) if shadow_blur is None else float(shadow_blur)),
                color=shadow_color,
                alpha=shadow_alpha,
            )

        if draw_halo and hw > 0.0 and halo_alpha > 0.0:
            d_halo = d_px - ((rw if draw_rim else 0.0) + hw)
            self.paint_mask(d_halo, halo_color, alpha=halo_alpha, aa_px=aa_px)
        if draw_rim and rw > 0.0:
            d_rim = d_px - rw
            self.paint_mask(d_rim, rim_color, alpha=1.0, aa_px=aa_px)

        self.paint_mask(d_px, fill_color, alpha=alpha, aa_px=aa_px)

    def to_straight_rgba(self) -> np.ndarray:
        """Box-downsample supersampled buffer and unpremultiply to straight uint8 RGBA."""
        ss = self.supersample
        down = self.buf.reshape(self.size, ss, self.size, ss, 4).mean(axis=(1, 3))
        return unpremultiply_rgba(down)


def rgb_grad(c0_hex: str, c1_hex: str, t: np.ndarray) -> np.ndarray:
    """Smooth 2-stop float32 RGBA gradient array."""
    c0 = np.array(hex_to_rgb(c0_hex), dtype=np.float32) / 255.0
    c1 = np.array(hex_to_rgb(c1_hex), dtype=np.float32) / 255.0
    tf = np.clip(t, 0.0, 1.0)[..., None]
    out = np.empty((*t.shape, 4), dtype=np.float32)
    out[..., :3] = c0 * (1.0 - tf) + c1 * tf
    out[..., 3] = 1.0
    return out


def rgb_grad3(c0_hex: str, c1_hex: str, c2_hex: str, t: np.ndarray) -> np.ndarray:
    """Smooth 3-stop float32 RGBA gradient array (glare-free continuous Gemini ramp)."""
    c0 = np.array(hex_to_rgb(c0_hex), dtype=np.float32) / 255.0
    c1 = np.array(hex_to_rgb(c1_hex), dtype=np.float32) / 255.0
    c2 = np.array(hex_to_rgb(c2_hex), dtype=np.float32) / 255.0
    tf = np.clip(t, 0.0, 1.0)
    m1 = np.clip(tf * 2.0, 0.0, 1.0)[..., None]
    m2 = np.clip((tf - 0.5) * 2.0, 0.0, 1.0)[..., None]
    rgb = np.where(tf[..., None] < 0.5, c0 * (1.0 - m1) + c1 * m1, c1 * (1.0 - m2) + c2 * m2)
    out = np.empty((*t.shape, 4), dtype=np.float32)
    out[..., :3] = rgb
    out[..., 3] = 1.0
    return out


def soft_modern_pointer_sdf(
    nx: np.ndarray,
    ny: np.ndarray,
    *,
    tip: tuple[float, float] = (0.11, 0.09),
    scale: float = 1.0,
    angle: float = 0.0,
) -> np.ndarray:
    """Sleek tailless modern soft-rounded arrow inspired by W11-CC-V2.2 and GrokBot-Soft-Pointer."""
    s = float(scale)
    r = 0.033 * s
    ox = tip[0] + r * 0.70
    oy = tip[1] + r * 0.76
    lx, ly = _rotate_local(nx, ny, ox, oy, angle)

    p_tip = (0.0, 0.0)
    p_left = (0.016 * s, 0.395 * s)
    p_right = (0.312 * s, 0.240 * s)
    p_ctrl = (0.132 * s, 0.238 * s)

    verts: list[tuple[float, float]] = [p_tip, p_left]
    bottom_arc = _sample_quad_bezier(p_left, p_ctrl, p_right, 18, include_end=True)
    verts.extend(bottom_arc[1:])
    return sd_rounded_polygon(lx, ly, verts, r)


def pointer_sdf(
    nx: np.ndarray,
    ny: np.ndarray,
    *,
    tip: tuple[float, float] = (0.11, 0.09),
    scale: float = 1.0,
    angle: float = 0.0,
) -> np.ndarray:
    """Modern tailless soft-rounded pointer silhouette aligned to `tip`."""
    return soft_modern_pointer_sdf(nx, ny, tip=tip, scale=scale, angle=angle)


def render_pointer(
    canvas: Canvas,
    *,
    tip: tuple[float, float] = (0.11, 0.09),
    scale: float = 1.0,
    angle: float = 0.0,
    accent_tint: float = 0.0,
    surface: str = "light",
) -> None:
    """Render sleek 2-layer Fluent modern tailless pointer with soft elevation shadow."""
    sp = get_surface_palette(surface)
    sc = canvas.size / 32.0
    d_px = canvas.to_px(soft_modern_pointer_sdf(canvas.nx, canvas.ny, tip=tip, scale=scale, angle=angle))

    t = np.clip(((canvas.nx - tip[0]) * 0.72 + (canvas.ny - tip[1]) * 0.88) / max(1e-4, 0.48 * scale), 0.0, 1.0)
    grad = rgb_grad(sp.fill_start, sp.fill_end, t)
    if accent_tint > 0.0:
        c2 = np.array(hex_to_rgb(PALETTE["amethyst_soft"].hex), dtype=np.float32) / 255.0
        grad[..., :3] = grad[..., :3] * (1.0 - accent_tint * t[..., None]) + c2 * (accent_tint * t[..., None])

    rim_w = max(0.72, 0.84 * sc) if surface == "dark" else max(0.68, 0.78 * sc)
    canvas.paint_sdf_element(
        d_px,
        grad,
        rim_w=rim_w,
        halo_w=0.0,
        rim_color=sp.rim,
        halo_color=sp.halo,
        halo_alpha=0.0,
        shadow_alpha=sp.shadow_alpha,
        shadow_color=sp.shadow_color,
        companion=False,
    )


@dataclass(frozen=True, slots=True)
class CompanionState:
    """Visual parameters for rendering the minimalist geometric stardust cat-spirit companion."""

    head_dx: float = 0.0
    head_dy: float = 0.0
    tilt: float = 0.0
    ear_twitch: float = 0.0
    ear_flatten: float = 0.0
    scale_breathe: float = 1.0
    blink: float = 0.0
    squint: float = 0.0
    grumpy: float = 0.0
    gaze_dx: float = 0.0
    gaze_dy: float = 0.0
    hiss_pulse: float = 0.0


def companion_layer(
    canvas: Canvas,
    cx: float,
    cy: float,
    *,
    scale: float = 1.0,
    state: CompanionState = CompanionState(),
) -> None:
    """Render minimalist stardust cat-spirit companion with smooth-unioned ears and heterochromia."""
    s = float(scale) * float(state.scale_breathe)
    px = canvas.nx
    py = canvas.ny
    center_x = cx + state.head_dx
    center_y = cy + state.head_dy

    lx, ly = _rotate_local(px, py, center_x, center_y, state.tilt)

    # Rounded loaf/bean head
    d_head = sd_ellipse(lx, ly, 0.0, 0.018 * s, 0.146 * s, 0.120 * s)

    # Smooth-unioned soft rounded cat ears (ear_flatten lowers & spreads ears for No/hiss)
    flat = max(0.0, min(1.0, float(state.ear_flatten)))
    ear_y = (-0.090 + 0.028 * flat) * s
    ear_x = (0.094 + 0.020 * flat) * s
    ear_ang_l = -(0.28 + 0.52 * flat)
    ear_ang_r = +(0.28 + 0.52 * flat + state.ear_twitch)

    elx, ely = _rotate_local(lx, ly, -ear_x, ear_y, ear_ang_l)
    d_ear_l = sd_rounded_triangle(
        elx,
        ely,
        (0.0, -0.056 * s),
        (-0.044 * s, 0.036 * s),
        (0.044 * s, 0.036 * s),
        0.020 * s,
    )

    erx, ery = _rotate_local(lx, ly, ear_x, ear_y, ear_ang_r)
    d_ear_r = sd_rounded_triangle(
        erx,
        ery,
        (0.0, -0.056 * s),
        (-0.044 * s, 0.036 * s),
        (0.044 * s, 0.036 * s),
        0.020 * s,
    )

    d_sil = smin(d_head, smin(d_ear_l, d_ear_r, 0.014 * s), 0.026 * s)
    d_sil_px = canvas.to_px(d_sil)

    # Purple hair gradient: amethyst_mid highlight at crown -> deep_violet base
    grad_t = np.clip((ly / max(1e-4, 0.24 * s)) + 0.55, 0.0, 1.0)
    c_hi = np.array(PALETTE["amethyst_mid"].rgb_float, dtype=np.float32)
    c_lo = np.array(PALETTE["deep_violet"].rgb_float, dtype=np.float32)
    hair_grad = np.empty((*canvas.shape, 4), dtype=np.float32)
    hair_grad[..., :3] = c_hi * (1.0 - grad_t[..., None]) + c_lo * grad_t[..., None]
    hair_grad[..., 3] = 1.0

    canvas.paint_sdf_element(d_sil_px, hair_grad, companion=True)

    # Subtle inner ear ovals (amethyst_soft)
    d_in_l = sd_ellipse(elx, ely, 0.0, -0.004 * s, 0.019 * s, 0.026 * s)
    d_in_r = sd_ellipse(erx, ery, 0.0, -0.004 * s, 0.019 * s, 0.026 * s)
    canvas.paint_mask(canvas.to_px(np.minimum(d_in_l, d_in_r)), PALETTE["amethyst_soft"].hex, alpha=0.80)

    # Heterochromatic expressive eyes (eye_cyan left, eye_gold right)
    eye_dx = 0.052 * s
    eye_y = 0.012 * s + state.gaze_dy * s
    gx = state.gaze_dx * s

    if state.grumpy >= 0.40:
        # Slanted >_< minimalist capsules responding smoothly across 0.40..1.0
        g_t = max(0.0, min(1.0, (float(state.grumpy) - 0.40) / 0.60))
        arm = (0.022 + 0.004 * g_t) * s
        slant_y = (0.50 + 0.22 * g_t) * arm
        thick = (0.0085 + 0.0015 * g_t) * s
        d_left = np.minimum(
            sd_capsule(lx, ly, -eye_dx - arm * 0.72, eye_y - slant_y, -eye_dx + arm * 0.60, eye_y, thick),
            sd_capsule(lx, ly, -eye_dx - arm * 0.72, eye_y + slant_y, -eye_dx + arm * 0.60, eye_y, thick),
        )
        d_right = np.minimum(
            sd_capsule(lx, ly, eye_dx + arm * 0.72, eye_y - slant_y, eye_dx - arm * 0.60, eye_y, thick),
            sd_capsule(lx, ly, eye_dx + arm * 0.72, eye_y + slant_y, eye_dx - arm * 0.60, eye_y, thick),
        )
        canvas.paint_mask(canvas.to_px(d_left), PALETTE["eye_cyan"].hex)
        canvas.paint_mask(canvas.to_px(d_right), PALETTE["eye_gold"].hex)

        # Tiny crimson_hiss fang/sparkle pulse on lower cheek (smooth across 0.45..1.0)
        pulse = max(0.0, min(1.0, float(state.hiss_pulse)))
        fang_r = (0.038 + 0.016 * pulse) * s
        fang_alpha = min(1.0, 0.88 + 0.12 * pulse)
        d_fang = sd_star4_rounded(
            lx,
            ly,
            0.092 * s,
            0.060 * s,
            fang_r,
            fang_r * 0.55,
            max(0.007 * s, fang_r * 0.24),
            angle=0.2 + 0.12 * pulse,
        )
        canvas.paint_mask(canvas.to_px(d_fang), PALETTE["crimson_hiss"].hex, alpha=fang_alpha)
    else:
        blink = max(0.0, min(1.0, float(state.blink)))
        squint = max(0.0, min(1.0, float(state.squint)))
        grumpy_squint = max(0.0, min(1.0, float(state.grumpy) / 0.40))
        rx = 0.023 * s * (1.0 + 0.20 * blink + 0.08 * grumpy_squint)
        ry = max(
            0.008 * s,
            0.032 * s * (1.0 - 0.78 * blink) * (1.0 - 0.42 * squint) * (1.0 - 0.45 * grumpy_squint),
        )

        d_eye_l = sd_ellipse(lx, ly, -eye_dx + gx, eye_y, rx, ry)
        d_eye_r = sd_ellipse(lx, ly, +eye_dx + gx, eye_y, rx, ry)
        canvas.paint_mask(canvas.to_px(d_eye_l), PALETTE["eye_cyan"].hex)
        canvas.paint_mask(canvas.to_px(d_eye_r), PALETTE["eye_gold"].hex)

        if state.hiss_pulse > 0.05:
            pulse = max(0.0, min(1.0, float(state.hiss_pulse)))
            fang_r = (0.014 + 0.012 * pulse) * s
            d_fang = sd_star4_rounded(
                lx,
                ly,
                0.095 * s,
                0.068 * s,
                fang_r,
                fang_r * 0.38,
                max(0.004 * s, fang_r * 0.18),
                angle=0.2,
            )
            canvas.paint_mask(canvas.to_px(d_fang), PALETTE["crimson_hiss"].hex, alpha=min(0.85, pulse * 1.1))


def sparkle_layer(
    canvas: Canvas,
    cx: float,
    cy: float,
    r_outer: float,
    r_inner: float | None = None,
    tip_r: float | None = None,
    fill_color: str | tuple | np.ndarray = "#7B64FF",
    *,
    angle: float = 0.0,
    alpha: float = 1.0,
    halo: bool = True,
    rim_w: float | None = None,
    halo_w: float | None = None,
    concavity: float = 0.020,
    surface: str = "light",
) -> None:
    """Render a glare-free curved Gemini 4-point sparkle with optional surface-aware adaptive halo."""
    sp = get_surface_palette(surface)
    tip_ratio = max(0.055, min(0.14, float(tip_r) / float(r_outer))) if (tip_r is not None and r_outer > 0) else 0.075
    d_star = sd_gemini_sparkle(
        canvas.nx,
        canvas.ny,
        cx,
        cy,
        r_outer,
        concavity=concavity,
        tip_r_ratio=tip_ratio,
        angle=angle,
    )
    d_px = canvas.to_px(d_star)
    if halo:
        sc = canvas.size / 32.0
        rw = max(0.55, 0.68 * sc) if rim_w is None else float(rim_w)
        hw = 0.0 if halo_w is None else float(halo_w)
        canvas.paint_sdf_element(
            d_px,
            fill_color,
            alpha=alpha,
            rim_w=rw,
            halo_w=hw,
            rim_color=sp.rim,
            halo_color=sp.halo,
            halo_alpha=sp.halo_alpha if hw > 0.0 else 0.0,
            shadow_alpha=sp.shadow_alpha * 0.85 * alpha,
            shadow_color=sp.shadow_color,
            companion=False,
        )
    else:
        canvas.paint_mask(d_px, fill_color, alpha=alpha)
