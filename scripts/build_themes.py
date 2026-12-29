"""Canonical CLI to build separated 30 FPS & 60 FPS Stardust-Neko-Pointers 17-role cursor themes."""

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
from engine.roles import THEME_NAMES, build_theme_editions

_STANDARD_INSTALL_CMD = (
    "@echo off\r\n"
    "setlocal\r\n"
    "powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"%~dp0Install-Cursors.ps1\" -Action Menu\r\n"
)


def _sync_installer_scripts(repo_root: Path, dest_dir: Path) -> None:
    """Write pure ASCII CRLF Install.cmd and copy UTF-8 BOM + CRLF Install-Cursors.ps1."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "Install.cmd").write_bytes(_STANDARD_INSTALL_CMD.encode("ascii"))
    src_ps1 = repo_root / "Install-Cursors.ps1"
    if src_ps1.is_file():
        shutil.copy2(src_ps1, dest_dir / "Install-Cursors.ps1")


def _cleanup_legacy_themes(themes_root: Path) -> None:
    for legacy in ("Soft-Companion", "Pure-Sparkle", *THEME_NAMES):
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
    """Build separated `<repo_root>/themes/<fps>fps/<Theme>` editions and `<repo_root>/previews/<Theme>`."""
    themes_root = REPO_ROOT / "themes"
    previews_root = REPO_ROOT / "previews"
    if clean_legacy:
        _cleanup_legacy_themes(themes_root)

    built_dirs: list[Path] = []
    t0 = time.perf_counter()

    def _log(msg: str) -> None:
        if verbose:
            print(msg, flush=True)

    for theme_name in themes:
        t_theme = time.perf_counter()
        _log(f"Building theme '{theme_name}' (separated fps={fps_modes})")
        edition_dirs = build_theme_editions(
            theme_name,
            themes_root,
            fps_modes=fps_modes,
            supersample=supersample,
            progress_cb=_log,
        )
        for fps, tdir in edition_dirs.items():
            _sync_installer_scripts(REPO_ROOT, tdir)
            built_dirs.append(tdir)

        preview_src = edition_dirs.get(60) or edition_dirs.get(30) or next(iter(edition_dirs.values()))
        preview_dst = previews_root / theme_name
        _log(f"[{theme_name}] Generating previews -> {preview_dst}")
        generate_theme_previews(preview_src, out_dir=preview_dst)
        _log(f"[{theme_name}] Completed in {time.perf_counter() - t_theme:.2f}s")

    for fps in fps_modes:
        edition_root = themes_root / f"{fps}fps"
        if edition_root.is_dir():
            _sync_installer_scripts(REPO_ROOT, edition_root)

    _log(f"All requested themes built in {time.perf_counter() - t0:.2f}s")
    return built_dirs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build separated 30 & 60 FPS Stardust-Neko-Pointers cursor themes.")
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
