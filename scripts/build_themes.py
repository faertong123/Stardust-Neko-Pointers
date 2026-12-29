"""Canonical CLI to build all 4 Stardust-Neko-Pointers v3 17-role cursor themes."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import sys
import time

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.motion import SUPPORTED_FPS
from engine.preview import generate_theme_previews
from engine.roles import THEME_NAMES, build_theme


def _copy_installer_scripts(repo_root: Path, theme_dir: Path) -> None:
    """Copy root Install.cmd and Install-Cursors.ps1 verbatim (preserving UTF-8 BOM + CRLF)."""
    for filename in ("Install.cmd", "Install-Cursors.ps1"):
        src = repo_root / filename
        if src.is_file():
            shutil.copy2(src, theme_dir / filename)


def _cleanup_legacy_themes(themes_root: Path) -> None:
    for legacy in ("Soft-Companion", "Pure-Sparkle"):
        legacy_dir = themes_root / legacy
        if legacy_dir.is_dir():
            shutil.rmtree(legacy_dir)


def build_all_themes(
    *,
    themes: tuple[str, ...] = THEME_NAMES,
    supersample: int = 4,
    fps_modes: tuple[int, ...] = SUPPORTED_FPS,
    verbose: bool = True,
    clean_legacy: bool = False,
) -> list[Path]:
    """Build requested themes under `<repo_root>/themes/<Theme>` (30 FPS & 60 FPS)."""
    themes_root = REPO_ROOT / "themes"
    if clean_legacy:
        _cleanup_legacy_themes(themes_root)

    built_dirs: list[Path] = []
    t0 = time.perf_counter()

    def _log(msg: str) -> None:
        if verbose:
            print(msg, flush=True)

    for theme_name in themes:
        t_theme = time.perf_counter()
        target_dir = themes_root / theme_name
        _log(f"Building theme '{theme_name}' (fps={fps_modes}) -> {target_dir}")
        build_theme(theme_name, target_dir, supersample=supersample, fps_modes=fps_modes, progress_cb=_log)
        _log(f"[{theme_name}] Generating previews...")
        generate_theme_previews(target_dir)
        _copy_installer_scripts(REPO_ROOT, target_dir)
        _log(f"[{theme_name}] Completed in {time.perf_counter() - t_theme:.2f}s")
        built_dirs.append(target_dir)

    _log(f"All requested themes built in {time.perf_counter() - t0:.2f}s")
    return built_dirs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build Stardust-Neko-Pointers Windows HD cursor themes (30 & 60 FPS).")
    parser.add_argument("--theme", choices=("all", *THEME_NAMES), default="all", help="Theme to generate (default: all).")
    parser.add_argument("--fps", choices=("all", "30", "60"), default="all", help="Framerate edition(s) to generate (default: all).")
    parser.add_argument("--supersample", type=int, default=4, help="SDF supersampling factor for <=64px (default: 4).")
    parser.add_argument("--quiet", action="store_true", help="Suppress per-role progress logs.")
    args = parser.parse_args(argv)

    selected = THEME_NAMES if args.theme == "all" else (args.theme,)
    fps_modes = SUPPORTED_FPS if args.fps == "all" else (int(args.fps),)
    build_all_themes(
        themes=selected,
        supersample=max(1, int(args.supersample)),
        fps_modes=fps_modes,
        verbose=not args.quiet,
        clean_legacy=(args.theme == "all"),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
