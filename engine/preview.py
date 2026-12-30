"""Preview sheet and animated GIF generator for all 4 v3 Stardust-Neko-Pointers themes."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from engine.binary_io import AniFile, CurFile, read_ani, read_cur
from engine.palette import BG_DARK, BG_LIGHT, get_surface_palette, hex_to_rgb
from engine.roles import CANONICAL_ROLES, EXTENDED_ROLES, ROLE_LABELS, ROLE_LABELS_CN, theme_parts

_FONT_REGULAR = Path(r"C:\Windows\Fonts\msyh.ttc")
_FONT_BOLD = Path(r"C:\Windows\Fonts\msyhbd.ttc")
_FONT_FALLBACK = Path(r"C:\Windows\Fonts\segoeui.ttf")


def _load_font(size: int, *, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    candidates = (_FONT_BOLD, _FONT_REGULAR, _FONT_FALLBACK) if bold else (_FONT_REGULAR, _FONT_FALLBACK, _FONT_BOLD)
    for path in candidates:
        if path.is_file():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def _pick_size_rgba(cur: CurFile, target_size: int) -> np.ndarray:
    by_sz = {img.width: img.rgba for img in cur.images}
    if target_size in by_sz:
        return by_sz[target_size]
    best = min(by_sz.keys(), key=lambda s: abs(s - target_size))
    return by_sz[best]


def _rgba_to_pil(rgba: np.ndarray, size: int | None = None) -> Image.Image:
    im = Image.fromarray(rgba, mode="RGBA")
    if size is not None and im.size != (size, size):
        im = im.resize((size, size), Image.Resampling.LANCZOS)
    return im


def _paste_rgba(dest: Image.Image, rgba: np.ndarray, cx: int, cy: int, size: int | None = None) -> None:
    sprite = _rgba_to_pil(rgba, size=size)
    dest.paste(sprite, (int(cx - sprite.width // 2), int(cy - sprite.height // 2)), sprite)


def _load_role_preview_rgba(theme_dir: Path, rel_path: str, size: int) -> np.ndarray:
    asset_path = theme_dir / rel_path
    if asset_path.suffix.lower() == ".cur":
        return _pick_size_rgba(read_cur(asset_path), size)
    return _pick_size_rgba(read_ani(asset_path).frames[0], size)


def _draw_rounded_split_box(
    base: Image.Image,
    box: tuple[int, int, int, int],
    radius: int,
    left_rgb: tuple[int, int, int],
    right_rgb: tuple[int, int, int],
    border_rgb: tuple[int, int, int],
) -> None:
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    mid = w // 2
    panel = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(panel)
    draw.rectangle([0, 0, mid - 1, h], fill=(*left_rgb, 255))
    draw.rectangle([mid, 0, w, h], fill=(*right_rgb, 255))
    mask = Image.new("L", (w, h), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
    panel.putalpha(mask)
    base.paste(panel, (x0, y0), panel)
    outline = ImageDraw.Draw(base)
    outline.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=radius, outline=border_rgb, width=1)
    outline.line([(x0 + mid, y0 + 1), (x0 + mid, y1 - 2)], fill=border_rgb, width=1)


def _theme_chrome(surface: str) -> tuple[tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], tuple[int, int, int], tuple[int, int, int]]:
    if surface == "dark":
        return (18, 16, 28), (246, 242, 255), (176, 166, 204), (48, 40, 72), (30, 26, 46)
    return (247, 245, 252), (33, 20, 56), (96, 80, 128), (224, 215, 242), (255, 255, 255)


def generate_preview_banner(theme_dir: Path, scheme: dict, *, out_dir: Path | None = None) -> Path:
    theme_name = str(scheme["Theme"])
    family, surface = theme_parts(theme_name)
    sp = get_surface_palette(surface)
    roles_map = scheme["Roles"]

    w, h = 1600, 960
    bg_color, ink_main, ink_muted, border_col, _ = _theme_chrome(surface)
    light_rgb = hex_to_rgb(BG_LIGHT)
    dark_rgb = hex_to_rgb(BG_DARK)

    img = Image.new("RGBA", (w, h), (*bg_color, 255))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(40, bold=True)
    f_sub = _load_font(18, bold=False)
    f_badge = _load_font(15, bold=True)
    f_label = _load_font(16, bold=True)
    f_role = _load_font(13, bold=False)

    draw.text((56, 38), f"Stardust Neko v3 / {theme_name}", fill=ink_main, font=f_title)
    desc_cn = "圆润小Gem头像伴侣版 · 32枚全动态 60 FPS" if family == "Soft-Companion" else "纯净弧边 Gemini 四芒星版 · 32枚全动态 60 FPS"
    mode_cn = "深空紫黑主题" if surface == "dark" else "瓷白浅色主题"
    draw.text((58, 96), f"{mode_cn}  ·  {desc_cn}  ·  17 系统 + 15 Windhawk 扩展", fill=ink_muted, font=f_sub)

    swatches = (sp.fill_start, sp.rim, sp.sparkle_c0, sp.sparkle_c1, sp.sparkle_c2, sp.gold_c0, sp.no_c0)
    sx = w - 56 - len(swatches) * 34
    for hx in swatches:
        draw.ellipse([sx, 54, sx + 24, 78], fill=(*hex_to_rgb(hx), 255), outline=border_col, width=2)
        sx += 34

    hero_roles = ("Arrow", "Help", "AppStarting", "Wait", "Hand", "No", "Pin", "Person")
    panel_w, panel_h, top_y = 726, 710, 160
    panels = (
        ("浅色背景  #FFFFFF", 56, light_rgb, (33, 20, 56), (96, 80, 128), (224, 215, 242)),
        ("深色背景  #111111", 56 + panel_w + 36, dark_rgb, (244, 240, 255), (176, 165, 204), (44, 36, 62)),
    )
    for title_txt, px0, p_rgb, txt_main, txt_sub, b_col in panels:
        draw.rounded_rectangle([px0, top_y, px0 + panel_w, top_y + panel_h], radius=24, fill=(*p_rgb, 255), outline=b_col, width=2)
        draw.text((px0 + 28, top_y + 22), title_txt, fill=txt_sub, font=f_badge)
        col_w = (panel_w - 40) // 4
        for idx, role in enumerate(hero_roles):
            c, r = idx % 4, idx // 4
            cx = px0 + 20 + c * col_w + col_w // 2
            cy = top_y + 150 + r * 310
            _paste_rgba(img, _load_role_preview_rgba(theme_dir, roles_map[role], 96), cx, cy, size=96)
            draw.text((cx, cy + 78), role, fill=txt_main, font=f_label, anchor="mm")
            draw.text((cx, cy + 100), ROLE_LABELS[role], fill=txt_sub, font=f_role, anchor="mm")

    draw.text((58, h - 54), "全 32 枚连续丝滑动态 (.ani)  ·  32/48/64/96 px 多分辨率  ·  主力 60 FPS（另附 30 FPS）", fill=ink_muted, font=f_sub)
    dest = out_dir if out_dir is not None else theme_dir
    dest.mkdir(parents=True, exist_ok=True)
    out_path = dest / "Preview.png"
    img.convert("RGB").save(out_path, format="PNG", optimize=True)
    return out_path


def generate_windows_roles_sheet(theme_dir: Path, scheme: dict, *, out_dir: Path | None = None) -> Path:
    theme_name = str(scheme["Theme"])
    family, surface = theme_parts(theme_name)
    roles_map = scheme["Roles"]
    ext_map = scheme.get("ExtendedRoles", {})
    fps_val = int(scheme.get("Fps", 60))

    w, h = 1680, 1620 if ext_map else 900
    bg_color, ink_main, ink_muted, border_col, card_bg = _theme_chrome(surface)
    light_rgb = hex_to_rgb(BG_LIGHT)
    dark_rgb = hex_to_rgb(BG_DARK)

    img = Image.new("RGBA", (w, h), (*bg_color, 255))
    draw = ImageDraw.Draw(img)
    f_title = _load_font(36, bold=True)
    f_sub = _load_font(17, bold=False)
    f_sec = _load_font(20, bold=True)
    f_role = _load_font(16, bold=True)
    f_desc = _load_font(13, bold=False)
    f_tag = _load_font(12, bold=True)

    total_roles = len(roles_map) + len(ext_map)
    draw.text((48, 28), f"Stardust Neko v3 / {theme_name}", fill=ink_main, font=f_title)
    draw.text((50, 80), f"{total_roles} 枚全动态 (.ani) · {fps_val} FPS 连续丝滑 · 左 #FFFFFF / 右 #111111 · 64px", fill=ink_muted, font=f_sub)

    def _draw_card(x0: int, y0: int, card_w: int, card_h: int, role: str, rel_path: str, is_ext: bool) -> None:
        x1, y1 = x0 + card_w, y0 + card_h
        draw.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=16, fill=(*card_bg, 255), outline=border_col, width=1)
        split_box = (x0 + 8, y0 + 8, x1 - 8, y0 + 148)
        _draw_rounded_split_box(img, split_box, 12, light_rgb, dark_rgb, border_col)
        rgba64 = _load_role_preview_rgba(theme_dir, rel_path, 64)
        sw = (split_box[2] - split_box[0]) // 2
        cy = (split_box[1] + split_box[3]) // 2
        _paste_rgba(img, rgba64, split_box[0] + sw // 2, cy, size=64)
        _paste_rgba(img, rgba64, split_box[0] + sw + sw // 2, cy, size=64)
        draw.text((x0 + 14, y0 + 160), role, fill=ink_main, font=f_role)
        lbl_cn = ROLE_LABELS_CN.get(role, ROLE_LABELS.get(role, role))
        draw.text((x0 + 14, y0 + 186), lbl_cn, fill=ink_muted, font=f_desc)
        badge_txt = "EXT" if is_ext else "ANI"
        badge_bg = (40, 152, 224, 42) if (is_ext and surface == "dark") else ((40, 132, 210, 28) if is_ext else ((123, 100, 255, 42) if surface == "dark" else (123, 100, 255, 28)))
        badge_fg = (126, 220, 255) if (is_ext and surface == "dark") else ((32, 104, 196) if is_ext else ((186, 168, 255) if surface == "dark" else (102, 74, 224)))
        ImageDraw.Draw(img, "RGBA").rounded_rectangle([x1 - 54, y0 + 161, x1 - 14, y0 + 182], radius=6, fill=badge_bg)
        draw.text((x1 - 34, y0 + 171), badge_txt, fill=badge_fg, font=f_tag, anchor="mm")

    draw.text((48, 122), "Windows 原生 17 角色（免管理员直装）", fill=ink_main, font=f_sec)
    cols, gap_x, gap_y, margin_x, start_y = 6, 18, 16, 48, 158
    card_w = (w - 2 * margin_x - (cols - 1) * gap_x) // cols
    card_h = 216
    for idx, role in enumerate(CANONICAL_ROLES):
        col, row = idx % cols, idx // cols
        _draw_card(margin_x + col * (card_w + gap_x), start_y + row * (card_h + gap_y), card_w, card_h, role, roles_map[role], False)

    idx = 17
    col, row = idx % cols, idx // cols
    x0 = margin_x + col * (card_w + gap_x)
    y0 = start_y + row * (card_h + gap_y)
    x1, y1 = x0 + card_w, y0 + card_h
    draw.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=16, fill=(43, 29, 72, 255), outline=(126, 87, 214, 255), width=2)
    draw.text((x0 + 18, y0 + 20), "V3.0.0 SPEC", fill=(95, 228, 255), font=f_tag)
    lines = (
        f"Theme: {family}",
        f"Surface: {surface.title()}",
        f"Total: {total_roles} Full ANI",
        "Native: 17 Windows",
        f"Extended: {len(ext_map)} Windhawk",
        f"Rate: {fps_val} FPS Smooth",
        "Zero Frozen Holds",
        "Sizes: 32/48/64/96 px",
    )
    ly = y0 + 46
    for line in lines:
        draw.text((x0 + 18, ly), line, fill=(244, 240, 255), font=f_desc)
        ly += 20

    if ext_map:
        sec2_y = start_y + 3 * (card_h + gap_y) + 26
        draw.text((48, sec2_y), "Windhawk 扩展 15 角色（Chrome / Edge / VS Code / Electron 全接管）", fill=ink_main, font=f_sec)
        e_cols, e_gap_x, e_gap_y = 5, 18, 16
        e_card_w = (w - 2 * margin_x - (e_cols - 1) * e_gap_x) // e_cols
        e_start_y = sec2_y + 38
        for idx, role in enumerate(EXTENDED_ROLES):
            if role not in ext_map:
                continue
            col, row = idx % e_cols, idx // e_cols
            _draw_card(margin_x + col * (e_card_w + e_gap_x), e_start_y + row * (card_h + e_gap_y), e_card_w, card_h, role, ext_map[role], True)

    dest = out_dir if out_dir is not None else theme_dir
    dest.mkdir(parents=True, exist_ok=True)
    out_path = dest / "Windows-Roles.png"
    img.convert("RGB").save(out_path, format="PNG", optimize=True)
    return out_path


def _save_gif(frames: Iterable[Image.Image], durations_ms: list[int], out_path: Path, *, optimize: bool = False) -> Path:
    rgb_frames = [f.convert("RGB") for f in frames]
    rgb_frames[0].save(out_path, format="GIF", save_all=True, append_images=rgb_frames[1:], duration=durations_ms, loop=0, optimize=optimize)
    return out_path


_ANIMATED_SHOWCASE_ROLES: tuple[str, ...] = ("Arrow", "Help", "AppStarting", "Wait", "Hand", "No")

_SOFT_MOTION_LABELS: dict[str, str] = {
    "Arrow": "眨眼呼吸",
    "Help": "好奇眼神",
    "AppStarting": "后台流光",
    "Wait": "繁忙旋涡",
    "Hand": "链接轻弹",
    "No": "禁止哈气",
}

_PURE_MOTION_LABELS: dict[str, str] = {
    "Arrow": "星光呼吸",
    "Help": "星芒疑问",
    "AppStarting": "后台流光",
    "Wait": "繁忙旋涡",
    "Hand": "星芒轻闪",
    "No": "红光警示",
}

_MOTION_PHASE_OFFSETS_MS: dict[str, float] = {
    "Arrow": 1050.0,
    "Help": 700.0,
    "Hand": 500.0,
    "No": 450.0,
    "AppStarting": 0.0,
    "Wait": 0.0,
}


def _sample_ani_frame_at_ms(ani: AniFile, t_ms: float) -> np.ndarray:
    step_durs: list[float] = []
    for step_idx in range(len(ani.seq)):
        jiffies = ani.rates[step_idx] if step_idx < len(ani.rates) else ani.header.disp_rate
        step_durs.append(max(1.0, float(jiffies) * 1000.0 / 60.0))
    total_ms = sum(step_durs)
    wrapped = t_ms % total_ms
    acc = 0.0
    chosen_step = 0
    for step_idx, dur in enumerate(step_durs):
        acc += dur
        if wrapped < acc:
            chosen_step = step_idx
            break
    frame_idx = ani.seq[chosen_step]
    return _pick_size_rgba(ani.frames[frame_idx], 96)


def _render_animated_roles_frames(
    theme_dir: Path,
    scheme: dict,
    *,
    durations_ms: list[int],
    subtitle_fps: int,
) -> list[Image.Image]:
    theme_name = str(scheme["Theme"])
    family, surface = theme_parts(theme_name)
    bg_col, ink_main, ink_muted, border_col, card_bg = _theme_chrome(surface)
    panel_rgb = hex_to_rgb(BG_DARK if surface == "dark" else BG_LIGHT)
    roles_map = scheme["Roles"]

    ani_roles = [r for r in _ANIMATED_SHOWCASE_ROLES if r in roles_map and str(roles_map[r]).endswith(".ani")]
    label_map = _SOFT_MOTION_LABELS if family == "Soft-Companion" else _PURE_MOTION_LABELS
    ani_by_role = {r: read_ani(theme_dir / roles_map[r]) for r in ani_roles}

    if len(ani_roles) >= 6:
        cols, rows = 3, 2
        w, h = 720, 460
    else:
        cols, rows = max(1, len(ani_roles)), 1
        w, h = 760, 250

    margin_x, top_y, bottom_pad, gap_x, gap_y = 24, 52, 20, 14, 14
    card_w = (w - 2 * margin_x - (cols - 1) * gap_x) // cols
    card_h = (h - top_y - bottom_pad - (rows - 1) * gap_y) // rows

    template = Image.new("RGBA", (w, h), (*bg_col, 255))
    td = ImageDraw.Draw(template)
    f_title = _load_font(18, bold=True)
    f_role = _load_font(15, bold=True)
    f_desc = _load_font(12, bold=False)

    td.text((margin_x, 16), f"{theme_name} · {subtitle_fps} FPS 动态预览", fill=ink_main, font=f_title)

    slots: list[tuple[str, int, int]] = []
    for idx, role in enumerate(ani_roles):
        c, r = idx % cols, idx // cols
        x0 = margin_x + c * (card_w + gap_x)
        y0 = top_y + r * (card_h + gap_y)
        x1, y1 = x0 + card_w, y0 + card_h
        td.rounded_rectangle([x0, y0, x1 - 1, y1 - 1], radius=14, fill=(*card_bg, 255), outline=border_col, width=1)
        px0, py0, px1, py1 = x0 + 8, y0 + 8, x1 - 8, y1 - 52
        td.rounded_rectangle([px0, py0, px1 - 1, py1 - 1], radius=10, fill=(*panel_rgb, 255), outline=border_col, width=1)
        cx = (px0 + px1) // 2
        cy = (py0 + py1) // 2
        slots.append((role, cx, cy))
        td.text((cx, y1 - 34), role, fill=ink_main, font=f_role, anchor="mm")
        td.text((cx, y1 - 15), label_map.get(role, ""), fill=ink_muted, font=f_desc, anchor="mm")

    frames: list[Image.Image] = []
    t_ms = 0.0
    for dur in durations_ms:
        frame_img = template.copy()
        for role, cx, cy in slots:
            offset = _MOTION_PHASE_OFFSETS_MS.get(role, 0.0)
            rgba96 = _sample_ani_frame_at_ms(ani_by_role[role], t_ms + offset)
            _paste_rgba(frame_img, rgba96, cx, cy, size=96)
        frames.append(frame_img)
        t_ms += float(dur)
    return frames


def generate_animated_roles_webp(
    theme_dir: Path,
    scheme: dict,
    *,
    out_dir: Path | None = None,
    quality: int = 90,
) -> Path:
    durations_ms = [17, 17, 16] * 60  # 180 frames, exact 3000 ms = 60.000 FPS
    frames = _render_animated_roles_frames(
        theme_dir,
        scheme,
        durations_ms=durations_ms,
        subtitle_fps=60,
    )
    rgb_frames = [f.convert("RGB") for f in frames]
    dest = out_dir if out_dir is not None else theme_dir
    dest.mkdir(parents=True, exist_ok=True)
    out_path = dest / "Animated-Roles.webp"
    rgb_frames[0].save(
        out_path,
        format="WEBP",
        save_all=True,
        append_images=rgb_frames[1:],
        duration=durations_ms,
        loop=0,
        quality=quality,
        method=4,
    )
    return out_path


def generate_animated_roles_gif(theme_dir: Path, scheme: dict, *, out_dir: Path | None = None) -> Path:
    durations_ms = [20] * 150  # 150 frames, 3000 ms = 50 FPS (browser-max GIF89a rate)
    gif_frames = _render_animated_roles_frames(
        theme_dir,
        scheme,
        durations_ms=durations_ms,
        subtitle_fps=50,
    )
    dest = out_dir if out_dir is not None else theme_dir
    dest.mkdir(parents=True, exist_ok=True)
    return _save_gif(gif_frames, durations_ms, dest / "Animated-Roles.gif", optimize=True)


def generate_normal_loop_gif(theme_dir: Path, scheme: dict, *, out_dir: Path | None = None) -> Path | None:
    arrow_rel = str(scheme["Roles"]["Arrow"])
    if not arrow_rel.endswith(".ani"):
        return None
    theme_name = str(scheme["Theme"])
    _, surface = theme_parts(theme_name)
    bg_col, ink_main, ink_muted, border_col, _ = _theme_chrome(surface)

    ani: AniFile = read_ani(theme_dir / arrow_rel)
    w, h = 520, 260
    template = Image.new("RGBA", (w, h), (*bg_col, 255))
    td = ImageDraw.Draw(template)
    f_lbl = _load_font(14, bold=True)
    td.text((22, 14), f"{theme_name} · Arrow Loop", fill=ink_main, font=f_lbl)
    td.rounded_rectangle([20, 44, 250, 240], radius=16, fill=(*hex_to_rgb(BG_LIGHT), 255), outline=border_col, width=1)
    td.rounded_rectangle([270, 44, 500, 240], radius=16, fill=(*hex_to_rgb(BG_DARK), 255), outline=(44, 36, 62), width=1)
    td.text((34, 214), "#FFFFFF", fill=(96, 80, 128), font=f_lbl)
    td.text((284, 214), "#111111", fill=(176, 165, 204), font=f_lbl)

    gif_frames: list[Image.Image] = []
    durations: list[int] = []
    for step_idx, frame_idx in enumerate(ani.seq):
        rgba96 = _pick_size_rgba(ani.frames[frame_idx], 96)
        canvas_img = template.copy()
        _paste_rgba(canvas_img, rgba96, 135, 134, size=96)
        _paste_rgba(canvas_img, rgba96, 385, 134, size=96)
        gif_frames.append(canvas_img)
        jiffies = ani.rates[step_idx] if step_idx < len(ani.rates) else ani.header.disp_rate
        durations.append(max(20, int(round(jiffies * 1000.0 / 60.0))))

    dest = out_dir if out_dir is not None else theme_dir
    dest.mkdir(parents=True, exist_ok=True)
    return _save_gif(gif_frames, durations, dest / "Normal-Loop.gif")


def generate_loading_roles_gif(theme_dir: Path, scheme: dict, *, out_dir: Path | None = None) -> Path:
    theme_name = str(scheme["Theme"])
    _, surface = theme_parts(theme_name)
    bg_col, ink_main, ink_muted, border_col, _ = _theme_chrome(surface)

    app_ani = read_ani(theme_dir / scheme["Roles"]["AppStarting"])
    wait_ani = read_ani(theme_dir / scheme["Roles"]["Wait"])

    w, h = 680, 340
    template = Image.new("RGBA", (w, h), (*bg_col, 255))
    td = ImageDraw.Draw(template)
    f_lbl = _load_font(15, bold=True)
    f_sub = _load_font(13, bold=False)
    td.text((24, 16), f"{theme_name} · AppStarting & Wait (30 / 60 FPS)", fill=ink_main, font=f_lbl)
    td.rounded_rectangle([24, 48, 332, 316], radius=18, fill=(*hex_to_rgb(BG_LIGHT), 255), outline=border_col, width=1)
    td.rounded_rectangle([348, 48, 656, 316], radius=18, fill=(*hex_to_rgb(BG_DARK), 255), outline=(44, 36, 62), width=1)
    td.text((100, 278), "AppStarting", fill=(96, 80, 128), font=f_sub, anchor="mm")
    td.text((254, 278), "Wait", fill=(96, 80, 128), font=f_sub, anchor="mm")
    td.text((424, 278), "AppStarting", fill=(176, 165, 204), font=f_sub, anchor="mm")
    td.text((578, 278), "Wait", fill=(176, 165, 204), font=f_sub, anchor="mm")

    n_steps = 40
    frame_ms = 25
    gif_frames: list[Image.Image] = []
    durations: list[int] = [frame_ms] * n_steps
    for i in range(n_steps):
        t_ms = float(i * frame_ms)
        app_rgba = _sample_ani_frame_at_ms(app_ani, t_ms)
        wait_rgba = _sample_ani_frame_at_ms(wait_ani, t_ms)
        canvas_img = template.copy()
        _paste_rgba(canvas_img, app_rgba, 100, 164, size=96)
        _paste_rgba(canvas_img, wait_rgba, 254, 164, size=96)
        _paste_rgba(canvas_img, app_rgba, 424, 164, size=96)
        _paste_rgba(canvas_img, wait_rgba, 578, 164, size=96)
        gif_frames.append(canvas_img)

    dest = out_dir if out_dir is not None else theme_dir
    dest.mkdir(parents=True, exist_ok=True)
    return _save_gif(gif_frames, durations, dest / "Loading-Roles.gif")


def generate_theme_previews(theme_dir: str | Path, *, out_dir: str | Path | None = None) -> list[Path]:
    tdir = Path(theme_dir)
    dest = Path(out_dir) if out_dir is not None else tdir
    dest.mkdir(parents=True, exist_ok=True)
    scheme = json.loads((tdir / "Scheme.json").read_text(encoding="utf-8"))
    created: list[Path] = [
        generate_preview_banner(tdir, scheme, out_dir=dest),
        generate_windows_roles_sheet(tdir, scheme, out_dir=dest),
        generate_animated_roles_webp(tdir, scheme, out_dir=dest),
        generate_animated_roles_gif(tdir, scheme, out_dir=dest),
        generate_loading_roles_gif(tdir, scheme, out_dir=dest),
    ]
    normal_gif = generate_normal_loop_gif(tdir, scheme, out_dir=dest)
    if normal_gif is not None:
        created.append(normal_gif)
    return created
