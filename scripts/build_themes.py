"""Canonical CLI to build separated 60 FPS & 30 FPS Stardust-Neko-Pointers 32-role full-animated themes."""

from __future__ import annotations

import argparse
from concurrent.futures import ProcessPoolExecutor, as_completed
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


def _sync_installer_scripts(repo_root: Path, dest_dir: Path, *, include_windhawk: bool = True) -> None:
    """Write pure ASCII CRLF Install.cmd, copy UTF-8 BOM Install-Cursors.ps1, and sync windhawk/."""
    dest_dir.mkdir(parents=True, exist_ok=True)
    (dest_dir / "Install.cmd").write_bytes(_STANDARD_INSTALL_CMD.encode("ascii"))
    src_ps1 = repo_root / "Install-Cursors.ps1"
    if src_ps1.is_file():
        shutil.copy2(src_ps1, dest_dir / "Install-Cursors.ps1")
    if include_windhawk:
        src_wh = repo_root / "windhawk"
        if src_wh.is_dir():
            dst_wh = dest_dir / "windhawk"
            dst_wh.mkdir(parents=True, exist_ok=True)
            for fname in ("stardust-neko-extra-cursors.wh.cpp", "Install-WindhawkMod.ps1"):
                sf = src_wh / fname
                if sf.is_file():
                    shutil.copy2(sf, dst_wh / fname)


def _build_one_theme_worker(theme_name: str, fps_modes: tuple[int, ...], supersample: int, quiet: bool) -> list[str]:
    themes_root = REPO_ROOT / "themes"
    previews_root = REPO_ROOT / "previews"
    logs: list[str] = []

    def _log(msg: str) -> None:
        if not quiet:
            print(msg, flush=True)
        logs.append(msg)

    t_theme = time.perf_counter()
    _log(f"Building theme '{theme_name}' (32 full-animated roles, fps={fps_modes})")
    edition_dirs = build_theme_editions(
        theme_name,
        themes_root,
        fps_modes=fps_modes,
        supersample=supersample,
        progress_cb=_log,
    )
    for _fps, tdir in edition_dirs.items():
        _sync_installer_scripts(REPO_ROOT, tdir, include_windhawk=True)

    preview_src = edition_dirs.get(60) or edition_dirs.get(30) or next(iter(edition_dirs.values()))
    preview_dst = previews_root / theme_name
    _log(f"[{theme_name}] Generating 32-role previews -> {preview_dst}")
    generate_theme_previews(preview_src, out_dir=preview_dst)
    _log(f"[{theme_name}] Completed in {time.perf_counter() - t_theme:.2f}s")
    return [str(p) for p in edition_dirs.values()]


def build_all_themes(
    *,
    themes: tuple[str, ...] = THEME_NAMES,
    supersample: int = 4,
    fps_modes: tuple[int, ...] = SUPPORTED_FPS,
    verbose: bool = True,
    workers: int = 4,
) -> list[Path]:
    """Build separated `<repo_root>/themes/<fps>fps/<Theme>` 32-role editions in parallel."""
    themes_root = REPO_ROOT / "themes"
    t0 = time.perf_counter()
    built_dirs: list[Path] = []

    if len(themes) > 1 and workers > 1:
        max_w = min(workers, len(themes))
        with ProcessPoolExecutor(max_workers=max_w) as ex:
            futs = {
                ex.submit(_build_one_theme_worker, t_name, fps_modes, supersample, not verbose): t_name
                for t_name in themes
            }
            for fut in as_completed(futs):
                built_dirs.extend(Path(p) for p in fut.result())
    else:
        for t_name in themes:
            built_dirs.extend(Path(p) for p in _build_one_theme_worker(t_name, fps_modes, supersample, not verbose))

    for fps in fps_modes:
        edition_root = themes_root / f"{fps}fps"
        if edition_root.is_dir():
            _sync_installer_scripts(REPO_ROOT, edition_root, include_windhawk=True)

    if verbose:
        print(f"All requested 32-role themes built in {time.perf_counter() - t0:.2f}s", flush=True)
    return built_dirs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build separated 60 & 30 FPS Stardust-Neko-Pointers 32-role themes.")
    parser.add_argument("--theme", choices=("all", *THEME_NAMES), default="all", help="Theme to generate (default: all).")
    parser.add_argument("--fps", choices=("all", "30", "60"), default="all", help="Framerate edition(s) to generate (default: all).")
    parser.add_argument("--supersample", type=int, default=4, help="SDF supersampling factor for <=64px (default: 4).")
    parser.add_argument("--workers", type=int, default=4, help="Parallel theme workers (default: 4).")
    parser.add_argument("--quiet", action="store_true", help="Suppress per-role progress logs.")
    args = parser.parse_args(argv)

    selected = THEME_NAMES if args.theme == "all" else (args.theme,)
    fps_modes = SUPPORTED_FPS if args.fps == "all" else (int(args.fps),)
    build_all_themes(
        themes=selected,
        supersample=max(1, int(args.supersample)),
        fps_modes=fps_modes,
        verbose=not args.quiet,
        workers=max(1, int(args.workers)),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
