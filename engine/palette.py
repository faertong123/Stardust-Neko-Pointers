"""Color palette tokens, adaptive halo parameters, and WCAG 2.1 / APCA contrast utilities."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable

import numpy as np


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert '#RRGGBB' (or 'RRGGBB') hex string into an (R, G, B) uint8 tuple."""
    cleaned = hex_color.strip().lstrip("#")
    if len(cleaned) != 6:
        raise ValueError(f"Expected 6-digit hex color, got {hex_color!r}")
    return (
        int(cleaned[0:2], 16),
        int(cleaned[2:4], 16),
        int(cleaned[4:6], 16),
    )


def hex_to_rgba(hex_color: str, alpha: float = 1.0) -> tuple[int, int, int, int]:
    """Convert hex color and normalized alpha [0, 1] into straight RGBA uint8 tuple."""
    r, g, b = hex_to_rgb(hex_color)
    a_u8 = int(round(max(0.0, min(1.0, float(alpha))) * 255.0))
    return (r, g, b, a_u8)


@dataclass(frozen=True, slots=True)
class ColorToken:
    """Semantic color token storing sRGB hex, integer RGB, and float [0, 1] RGBA."""

    name: str
    hex: str
    role: str

    @property
    def rgb(self) -> tuple[int, int, int]:
        return hex_to_rgb(self.hex)

    @property
    def rgb_float(self) -> tuple[float, float, float]:
        r, g, b = self.rgb
        return (r / 255.0, g / 255.0, b / 255.0)

    def rgba(self, alpha: float = 1.0) -> tuple[int, int, int, int]:
        return hex_to_rgba(self.hex, alpha)

    def rgba_float(self, alpha: float = 1.0) -> tuple[float, float, float, float]:
        r, g, b = self.rgb_float
        return (r, g, b, max(0.0, min(1.0, float(alpha))))


PALETTE: dict[str, ColorToken] = {
    "pearl_fill": ColorToken(
        name="pearl_fill",
        hex="#FAF8FF",
        role="Primary pointer fill & adaptive outer light halo",
    ),
    "lavender_mist": ColorToken(
        name="lavender_mist",
        hex="#ECE4FF",
        role="Soft inner body shading / secondary bevel",
    ),
    "plum_stroke": ColorToken(
        name="plum_stroke",
        hex="#211438",
        role="Primary dark outline ring around pointers & strokes",
    ),
    "deep_violet": ColorToken(
        name="deep_violet",
        hex="#2D1B54",
        role="Cat-spirit companion base fill (hair/silhouette)",
    ),
    "amethyst_mid": ColorToken(
        name="amethyst_mid",
        hex="#7E57D6",
        role="Purple hair highlight, inner ear tint, primary accent",
    ),
    "amethyst_soft": ColorToken(
        name="amethyst_soft",
        hex="#A78BFA",
        role="Soft inner ear / swirl trail tint",
    ),
    "eye_cyan": ColorToken(
        name="eye_cyan",
        hex="#4CE8FF",
        role="Left heterochromatic eye & sparkle accent",
    ),
    "eye_gold": ColorToken(
        name="eye_gold",
        hex="#FFD166",
        role="Right heterochromatic eye & sparkle accent",
    ),
    "sparkle_rose": ColorToken(
        name="sparkle_rose",
        hex="#FF7AD9",
        role="Orbiting stardust trail accent",
    ),
    "crimson_hiss": ColorToken(
        name="crimson_hiss",
        hex="#FF5C7A",
        role="Minimalist grumpy/hissing accent in No",
    ),
}

BG_LIGHT = "#FFFFFF"
BG_DARK = "#111111"


@dataclass(frozen=True, slots=True)
class HaloSpec:
    """Dual-layer adaptive halo thickness rules for light/dark contrast."""

    outer_color: str = PALETTE["pearl_fill"].hex
    outer_alpha: float = 0.94
    rim_color: str = PALETTE["plum_stroke"].hex
    rim_alpha: float = 1.0

    def outer_width(self, size: int) -> float:
        scale = float(size) / 32.0
        return max(0.85, 1.0 * scale)

    def rim_width(self, size: int, *, companion: bool = False) -> float:
        scale = float(size) / 32.0
        if companion:
            return max(0.9, 1.05 * scale)
        return max(1.0, 1.3 * scale)


HALO_SPEC = HaloSpec()


@dataclass(frozen=True, slots=True)
class SurfacePalette:
    """Theme surface color tokens for Light (porcelain) and Dark (obsidian) Fluent v4 cursor editions."""

    name: str
    fill_start: str
    fill_end: str
    rim: str
    halo: str
    halo_alpha: float
    line_fill_start: str
    line_fill_end: str
    line_rim: str
    shadow_color: str
    shadow_alpha: float
    sparkle_c0: str
    sparkle_c1: str
    sparkle_c2: str
    gold_c0: str
    gold_c1: str
    no_c0: str
    no_c1: str
    accent_band: str
    crease: str
    crease_alpha: float
    pin_core_bg: str
    pin_core_star: str
    avatar_halo: str
    avatar_halo_alpha: float
    avatar_shadow_alpha: float = 0.22
    avatar_outer_rim: str | None = None
    avatar_outer_rim_alpha: float = 0.0


SURFACE_PALETTES: dict[str, SurfacePalette] = {
    "light": SurfacePalette(
        name="light",
        fill_start="#FFFFFF",
        fill_end="#F2ECFF",
        rim="#221738",
        halo="#FAF8FF",
        halo_alpha=0.0,
        line_fill_start="#2A1E46",
        line_fill_end="#1B1230",
        line_rim="#FFFFFF",
        shadow_color="#130B24",
        shadow_alpha=0.22,
        sparkle_c0="#5EC4FF",
        sparkle_c1="#9B82FF",
        sparkle_c2="#FF94EA",
        gold_c0="#FFF088",
        gold_c1="#FFC042",
        no_c0="#FFA2B4",
        no_c1="#F874B8",
        accent_band="#7E57D6",
        crease="#221738",
        crease_alpha=0.20,
        pin_core_bg="#7E57D6",
        pin_core_star="#FFFFFF",
        avatar_halo="#FAF8FF",
        avatar_halo_alpha=0.0,
        avatar_shadow_alpha=0.22,
        avatar_outer_rim=None,
        avatar_outer_rim_alpha=0.0,
    ),
    "dark": SurfacePalette(
        name="dark",
        fill_start="#261D3E",
        fill_end="#140E24",
        rim="#F8F5FF",
        halo="#160F26",
        halo_alpha=0.0,
        line_fill_start="#241B3B",
        line_fill_end="#150F26",
        line_rim="#F8F5FF",
        shadow_color="#090512",
        shadow_alpha=0.28,
        sparkle_c0="#2A6EF0",
        sparkle_c1="#6A3CE6",
        sparkle_c2="#CC389A",
        gold_c0="#FFE678",
        gold_c1="#FFAA28",
        no_c0="#E6486E",
        no_c1="#8840D6",
        accent_band="#A78BFA",
        crease="#F8F5FF",
        crease_alpha=0.24,
        pin_core_bg="#A78BFA",
        pin_core_star="#160F26",
        avatar_halo="#F4EEFF",
        avatar_halo_alpha=0.0,
        avatar_shadow_alpha=0.28,
        avatar_outer_rim=None,
        avatar_outer_rim_alpha=0.0,
    ),
}


def get_surface_palette(surface: str = "light") -> SurfacePalette:
    key = str(surface).lower()
    if key not in SURFACE_PALETTES:
        raise ValueError(f"Unknown surface palette {surface!r}; expected 'light' or 'dark'")
    return SURFACE_PALETTES[key]


def _normalize_rgb(color: str | Iterable[float] | np.ndarray) -> np.ndarray:
    """Normalize hex string or RGB(A) sequence/array into float64 array in [0, 1] with shape (..., 3)."""
    if isinstance(color, str):
        r, g, b = hex_to_rgb(color)
        return np.array([r / 255.0, g / 255.0, b / 255.0], dtype=np.float64)
    arr = np.asarray(color, dtype=np.float64)
    if arr.shape[-1] == 4:
        arr = arr[..., :3]
    if arr.shape[-1] != 3:
        raise ValueError(f"Expected RGB or RGBA color, got shape {arr.shape}")
    if np.issubdtype(np.asarray(color).dtype, np.integer) or arr.max() > 1.0:
        arr = arr / 255.0
    return np.clip(arr, 0.0, 1.0)


def relative_luminance(color: str | Iterable[float] | np.ndarray) -> np.ndarray | float:
    """Compute WCAG 2.1 relative luminance Y in [0, 1] for sRGB color(s)."""
    srgb = _normalize_rgb(color)
    linear = np.where(
        srgb <= 0.04045,
        srgb / 12.92,
        ((srgb + 0.055) / 1.055) ** 2.4,
    )
    lum = 0.2126 * linear[..., 0] + 0.7152 * linear[..., 1] + 0.0722 * linear[..., 2]
    if lum.ndim == 0:
        return float(lum)
    return lum


def wcag_contrast(
    fg: str | Iterable[float],
    bg: str | Iterable[float],
) -> float:
    """Compute scalar WCAG 2.1 contrast ratio in [1.0, 21.0]."""
    y1 = float(relative_luminance(fg))
    y2 = float(relative_luminance(bg))
    lighter = max(y1, y2)
    darker = min(y1, y2)
    return (lighter + 0.05) / (darker + 0.05)


def wcag_contrast_array(
    fg_rgb: np.ndarray,
    bg: str | Iterable[float],
) -> np.ndarray:
    """Vectorized WCAG 2.1 contrast ratio for an array of foreground RGB colors vs bg."""
    y_fg = np.asarray(relative_luminance(fg_rgb), dtype=np.float64)
    y_bg = float(relative_luminance(bg))
    lighter = np.maximum(y_fg, y_bg)
    darker = np.minimum(y_fg, y_bg)
    return (lighter + 0.05) / (darker + 0.05)


def _apca_luminance(srgb: np.ndarray) -> np.ndarray:
    """Compute APCA W3 0.0.98G-4g luminance Y with black soft clamp."""
    y = (
        0.2126729 * (srgb[..., 0] ** 2.4)
        + 0.7151522 * (srgb[..., 1] ** 2.4)
        + 0.0721750 * (srgb[..., 2] ** 2.4)
    )
    return np.where(y >= 0.022, y, y + np.power(np.maximum(0.0, 0.022 - y), 1.414))


def apca_contrast(
    fg: str | Iterable[float],
    bg: str | Iterable[float],
) -> float:
    """Compute scalar APCA W3 0.0.98G-4g Lc value (positive = dark on light, negative = light on dark)."""
    yt = float(_apca_luminance(_normalize_rgb(fg)))
    yb = float(_apca_luminance(_normalize_rgb(bg)))
    if abs(yb - yt) < 0.0005:
        return 0.0
    if yb > yt:
        sapc = (yb ** 0.56 - yt ** 0.57) * 1.14
        return 0.0 if sapc < 0.1 else (sapc - 0.027) * 100.0
    sapc = (yb ** 0.65 - yt ** 0.62) * 1.14
    return 0.0 if sapc > -0.1 else (sapc + 0.027) * 100.0


def apca_contrast_array(
    fg_rgb: np.ndarray,
    bg: str | Iterable[float],
) -> np.ndarray:
    """Vectorized APCA W3 0.0.98G-4g Lc calculation for foreground RGB array vs bg."""
    yt = _apca_luminance(_normalize_rgb(fg_rgb))
    yb = float(_apca_luminance(_normalize_rgb(bg)))

    sapc_bow = (np.power(yb, 0.56) - np.power(yt, 0.57)) * 1.14
    lc_bow = np.where(sapc_bow < 0.1, 0.0, (sapc_bow - 0.027) * 100.0)

    sapc_wob = (np.power(yb, 0.65) - np.power(yt, 0.62)) * 1.14
    lc_wob = np.where(sapc_wob > -0.1, 0.0, (sapc_wob + 0.027) * 100.0)

    lc = np.where(yb > yt, lc_bow, lc_wob)
    return np.where(np.abs(yb - yt) < 0.0005, 0.0, lc)


def alpha_composite_over(
    straight_rgba: np.ndarray,
    bg: str | Iterable[float],
) -> np.ndarray:
    """Alpha-composite straight uint8/float RGBA image over opaque background, returning uint8 RGB."""
    rgba = np.asarray(straight_rgba, dtype=np.float64)
    if rgba.max() > 1.0 or np.issubdtype(np.asarray(straight_rgba).dtype, np.integer):
        rgba = rgba / 255.0
    bg_rgb = _normalize_rgb(bg)
    alpha = np.clip(rgba[..., 3:4], 0.0, 1.0)
    out = rgba[..., :3] * alpha + bg_rgb * (1.0 - alpha)
    return np.clip(np.round(out * 255.0), 0, 255).astype(np.uint8)
