import ctypes
from ctypes import wintypes
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
import uuid
import winreg


REPO_ROOT = Path(__file__).resolve().parent.parent
ROOT_PS1 = REPO_ROOT / "Install-Cursors.ps1"
ROOT_CMD_60 = REPO_ROOT / "Install-60fps.cmd"
ROOT_CMD_30 = REPO_ROOT / "Install-30fps.cmd"
THEMES_DIR = REPO_ROOT / "themes"
THEMES_30_DIR = THEMES_DIR / "30fps"
THEMES_60_DIR = THEMES_DIR / "60fps"

CANONICAL_ROLES = [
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
]

TRACKED_VALUES = ["", "Scheme Source", "CursorBaseSize"] + CANONICAL_ROLES
ACCESSIBILITY_SUBKEY = r"Software\Microsoft\Accessibility"
SCHEME_NAMES = {
    "Soft-Companion-Light": "Stardust Neko (Soft-Companion Light)",
    "Soft-Companion-Dark": "Stardust Neko (Soft-Companion Dark)",
    "Pure-Sparkle-Light": "Stardust Neko (Pure-Sparkle Light)",
    "Pure-Sparkle-Dark": "Stardust Neko (Pure-Sparkle Dark)",
}
SCHEME_NAMES_60FPS = {
    "Soft-Companion-Light": "Stardust Neko (Soft-Companion Light 60fps)",
    "Soft-Companion-Dark": "Stardust Neko (Soft-Companion Dark 60fps)",
    "Pure-Sparkle-Light": "Stardust Neko (Pure-Sparkle Light 60fps)",
    "Pure-Sparkle-Dark": "Stardust Neko (Pure-Sparkle Dark 60fps)",
}
ALL_SCHEME_DISPLAY_NAMES = list(SCHEME_NAMES.values()) + list(SCHEME_NAMES_60FPS.values())


def _run_ps1(
    ps1_path: Path,
    args: list[str],
    env_overrides: dict[str, str] | None = None,
    stdin_text: str | None = None,
) -> subprocess.CompletedProcess:
    env = os.environ.copy()
    if env_overrides:
        env.update(env_overrides)
    cmd = [
        "powershell.exe",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(ps1_path),
        *args,
    ]
    return subprocess.run(
        cmd,
        cwd=str(ps1_path.parent),
        env=env,
        input=stdin_text,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def _snapshot_hkcu_values(subkey_path: str, names: list[str]) -> dict[str, tuple[bool, int | None, object]]:
    snapshot: dict[str, tuple[bool, int | None, object]] = {}
    with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey_path, 0, winreg.KEY_READ) as key:
        for name in names:
            try:
                val, reg_type = winreg.QueryValueEx(key, name)
                snapshot[name] = (True, reg_type, val)
            except FileNotFoundError:
                snapshot[name] = (False, None, None)
    return snapshot


def _snapshot_schemes(subkey_path: str) -> dict[str, tuple[bool, int | None, object]]:
    schemes_path = f"{subkey_path}\\Schemes"
    try:
        return _snapshot_hkcu_values(schemes_path, ALL_SCHEME_DISPLAY_NAMES)
    except FileNotFoundError:
        return {name: (False, None, None) for name in ALL_SCHEME_DISPLAY_NAMES}


def _restore_hkcu_values(
    subkey_path: str, snapshot: dict[str, tuple[bool, int | None, object]]
) -> None:
    with winreg.CreateKeyEx(
        winreg.HKEY_CURRENT_USER, subkey_path, 0, winreg.KEY_SET_VALUE
    ) as key:
        for name, (present, reg_type, val) in snapshot.items():
            if present:
                winreg.SetValueEx(key, name, 0, reg_type, val)
            else:
                try:
                    winreg.DeleteValue(key, name)
                except FileNotFoundError:
                    pass


def _reload_win32_cursors() -> None:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SystemParametersInfoW.argtypes = [
        wintypes.UINT,
        wintypes.UINT,
        wintypes.LPVOID,
        wintypes.UINT,
    ]
    user32.SystemParametersInfoW.restype = wintypes.BOOL
    ok = user32.SystemParametersInfoW(0x0057, 0, None, 0)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())


def _query_win32_cursor_size() -> int:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SystemParametersInfoW.argtypes = [
        wintypes.UINT,
        wintypes.UINT,
        ctypes.c_void_p,
        wintypes.UINT,
    ]
    user32.SystemParametersInfoW.restype = wintypes.BOOL
    val = wintypes.DWORD(0)
    ok = user32.SystemParametersInfoW(0x2028, 0, ctypes.byref(val), 0)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())
    return int(val.value)


def _set_win32_cursor_size(size: int) -> None:
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    user32.SystemParametersInfoW.argtypes = [
        wintypes.UINT,
        wintypes.UINT,
        ctypes.c_void_p,
        wintypes.UINT,
    ]
    user32.SystemParametersInfoW.restype = wintypes.BOOL
    ok = user32.SystemParametersInfoW(0x2029, 0, ctypes.c_void_p(int(size)), 0x03)
    if not ok:
        raise ctypes.WinError(ctypes.get_last_error())


def _delete_hkcu_tree(subkey_path: str) -> None:
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, subkey_path, 0, winreg.KEY_READ | winreg.KEY_WRITE
        ) as key:
            while True:
                try:
                    child = winreg.EnumKey(key, 0)
                    _delete_hkcu_tree(f"{subkey_path}\\{child}")
                except OSError:
                    break
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, subkey_path)
    except FileNotFoundError:
        pass


class TestInstallerAndHygiene(unittest.TestCase):
    def test_gitignore_excludes_agents_and_untracked(self) -> None:
        gitignore = REPO_ROOT / ".gitignore"
        self.assertTrue(gitignore.is_file(), "Missing .gitignore at repository root")
        lines = [
            ln.strip()
            for ln in gitignore.read_text(encoding="utf-8").splitlines()
            if ln.strip() and not ln.strip().startswith("#")
        ]
        self.assertTrue(
            any(ln in (".agents", ".agents/", "/.agents", "/.agents/") for ln in lines),
            f".gitignore does not exclude .agents/: {lines}",
        )

        git_check = subprocess.run(
            ["git", "rev-parse", "--is-inside-work-tree"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        if git_check.returncode == 0 and git_check.stdout.strip() == "true":
            tracked = subprocess.run(
                ["git", "ls-files", ".agents"],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                check=True,
            )
            self.assertEqual(
                tracked.stdout.strip(),
                "",
                f".agents/ files are tracked by git:\n{tracked.stdout}",
            )

    def test_ps1_encoding_utf8_bom_crlf_and_ast_syntax(self) -> None:
        ps1_files = [
            ROOT_PS1,
            THEMES_30_DIR / "Install-Cursors.ps1",
            THEMES_60_DIR / "Install-Cursors.ps1",
        ]
        for ed_dir in (THEMES_30_DIR, THEMES_60_DIR):
            ps1_files.extend(ed_dir / t / "Install-Cursors.ps1" for t in SCHEME_NAMES.keys())
        # Also include any other .ps1 under repo
        for discovered in REPO_ROOT.rglob("*.ps1"):
            if ".agents" not in discovered.parts and discovered not in ps1_files:
                ps1_files.append(discovered)

        for ps1 in ps1_files:
            with self.subTest(script=str(ps1.relative_to(REPO_ROOT))):
                self.assertTrue(ps1.is_file(), f"Missing script: {ps1}")
                raw = ps1.read_bytes()
                self.assertTrue(
                    raw.startswith(b"\xef\xbb\xbf"),
                    f"{ps1} must start with UTF-8 BOM (EF BB BF)",
                )
                text = raw[3:].decode("utf-8")
                self.assertIn("\r\n", text, f"{ps1} must use CRLF line endings")
                self.assertNotIn(
                    "\n",
                    text.replace("\r\n", ""),
                    f"{ps1} contains bare LF without CR",
                )

                ast_cmd = (
                    "$errs = $null; $toks = $null; "
                    f"[void][System.Management.Automation.Language.Parser]::ParseFile('{str(ps1)}', [ref]$toks, [ref]$errs); "
                    "if ($errs -and $errs.Count -gt 0) { $errs | ForEach-Object { $_.Message }; exit 1 }"
                )
                res = subprocess.run(
                    ["powershell.exe", "-NoProfile", "-Command", ast_cmd],
                    capture_output=True,
                    text=True,
                    encoding="utf-8",
                    errors="replace",
                    timeout=30,
                )
                self.assertEqual(
                    res.returncode,
                    0,
                    f"PowerShell AST syntax error in {ps1}:\n{res.stdout}\n{res.stderr}",
                )

    def test_cmd_wrappers_exist_with_crlf_and_pure_ascii(self) -> None:
        self.assertFalse((REPO_ROOT / "Install.cmd").exists(), "Merged root Install.cmd should be split into Install-60fps.cmd and Install-30fps.cmd")
        cmd_files = [
            ROOT_CMD_60,
            ROOT_CMD_30,
            THEMES_30_DIR / "Install.cmd",
            THEMES_60_DIR / "Install.cmd",
        ]
        for ed_dir in (THEMES_30_DIR, THEMES_60_DIR):
            cmd_files.extend(ed_dir / t / "Install.cmd" for t in SCHEME_NAMES.keys())
        for cmd_file in cmd_files:
            with self.subTest(cmd=str(cmd_file.relative_to(REPO_ROOT))):
                self.assertTrue(cmd_file.is_file(), f"Missing {cmd_file}")
                raw = cmd_file.read_bytes()
                self.assertTrue(all(b <= 127 for b in raw), f"{cmd_file} must be pure ASCII")
                text = raw.decode("ascii")
                self.assertIn("\r\n", text)
                self.assertNotIn("\n", text.replace("\r\n", ""))

    def test_validate_mode_root_and_standalone_themes(self) -> None:
        targets = [
            (ROOT_PS1, ["-Action", "Validate"]),
            (THEMES_30_DIR / "Install-Cursors.ps1", ["-Action", "Validate"]),
            (THEMES_60_DIR / "Install-Cursors.ps1", ["-Action", "Validate"]),
        ]
        for ed_dir in (THEMES_30_DIR, THEMES_60_DIR):
            targets.extend(
                (ed_dir / t / "Install-Cursors.ps1", ["-Action", "Validate"])
                for t in SCHEME_NAMES.keys()
            )
        for script, args in targets:
            with self.subTest(script=str(script.relative_to(REPO_ROOT))):
                res = _run_ps1(script, args)
                self.assertEqual(
                    res.returncode,
                    0,
                    f"Validate failed for {script}:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
                )

    def test_isolated_registry_install_restore_and_rollback(self) -> None:
        test_subkey = f"Software\\StardustNekoPointersTest_{uuid.uuid4().hex[:12]}"
        try:
            # Seed isolated HKCU key with sentinel values
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, test_subkey, 0, winreg.KEY_SET_VALUE
            ) as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "Original Test Scheme")
                winreg.SetValueEx(k, "Scheme Source", 0, winreg.REG_DWORD, 2)
                winreg.SetValueEx(k, "Arrow", 0, winreg.REG_EXPAND_SZ, "%SystemRoot%\\cursors\\aero_arrow.cur")

            with tempfile.TemporaryDirectory() as tmp_local:
                env_ovr = {"LOCALAPPDATA": tmp_local}

                # Install 30fps edition into isolated key with -SkipReload
                res = _run_ps1(
                    THEMES_30_DIR / "Install-Cursors.ps1",
                    [
                        "-Action", "Install",
                        "-Theme", "Soft-Companion-Light",
                        "-RegistryPath", test_subkey,
                        "-SkipReload",
                    ],
                    env_ovr,
                )
                self.assertEqual(res.returncode, 0, f"Isolated install failed:\n{res.stdout}\n{res.stderr}")

                snap_file = Path(tmp_local) / "Stardust-Neko-Pointers" / "previous-pointers.clixml"
                self.assertTrue(snap_file.is_file(), "Snapshot .clixml was not created")

                snap = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                self.assertEqual(snap[""][2], SCHEME_NAMES["Soft-Companion-Light"])
                self.assertEqual(snap["Scheme Source"][2], 1)

                # Corrupt snapshot and verify Restore fails cleanly without deleting snapshot
                orig_snap_bytes = snap_file.read_bytes()
                snap_file.write_text("<Objs Version=\"1.1.0.1\" xmlns=\"http://schemas.microsoft.com/powershell/2004/04\"><Obj RefId=\"0\"><TN RefId=\"0\"><T>System.String</T></TN><S>bad</S></Obj></Objs>", encoding="utf-8")
                bad_restore = _run_ps1(
                    ROOT_PS1,
                    ["-Action", "Restore", "-RegistryPath", test_subkey, "-SkipReload"],
                    env_ovr,
                )
                self.assertNotEqual(bad_restore.returncode, 0)
                self.assertTrue(snap_file.is_file())

                # Restore original snapshot bytes and run Restore
                snap_file.write_bytes(orig_snap_bytes)
                good_restore = _run_ps1(
                    ROOT_PS1,
                    ["-Action", "Restore", "-RegistryPath", test_subkey, "-SkipReload"],
                    env_ovr,
                )
                self.assertEqual(good_restore.returncode, 0, f"Isolated restore failed:\n{good_restore.stdout}\n{good_restore.stderr}")
                self.assertFalse(snap_file.exists())

                restored = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                self.assertEqual(restored[""], (True, winreg.REG_SZ, "Original Test Scheme"))
                self.assertEqual(restored["Scheme Source"], (True, winreg.REG_DWORD, 2))
                self.assertEqual(restored["Arrow"], (True, winreg.REG_EXPAND_SZ, "%SystemRoot%\\cursors\\aero_arrow.cur"))
                self.assertEqual(restored["Wait"][0], False)

                # Test rollback on failure with invalid -RootDir
                empty_root = Path(tmp_local) / "empty_root"
                empty_root.mkdir()
                fail_install = _run_ps1(
                    ROOT_PS1,
                    [
                        "-Action", "Install",
                        "-Theme", "Soft-Companion-Light",
                        "-RootDir", str(empty_root),
                        "-RegistryPath", test_subkey,
                        "-SkipReload",
                    ],
                    env_ovr,
                )
                self.assertNotEqual(fail_install.returncode, 0)
                self.assertFalse(snap_file.exists(), "Failed install should not leave snapshot behind")
                after_fail = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                self.assertEqual(after_fail, restored)
        finally:
            _delete_hkcu_tree(test_subkey)

    def test_isolated_menu_two_level_size_selection_and_restore(self) -> None:
        uid = uuid.uuid4().hex[:12]
        test_subkey = f"Software\\StardustNekoPointersMenu_{uid}"
        test_acc_subkey = f"Software\\StardustNekoPointersAcc_{uid}"
        try:
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, test_subkey, 0, winreg.KEY_SET_VALUE
            ) as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "Menu Original Scheme")
                winreg.SetValueEx(k, "Scheme Source", 0, winreg.REG_DWORD, 2)
                winreg.SetValueEx(k, "CursorBaseSize", 0, winreg.REG_DWORD, 32)
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, test_acc_subkey, 0, winreg.KEY_SET_VALUE
            ) as ak:
                winreg.SetValueEx(ak, "CursorSize", 0, winreg.REG_DWORD, 1)

            with tempfile.TemporaryDirectory() as tmp_local:
                env_ovr = {"LOCALAPPDATA": tmp_local}
                snap_file = Path(tmp_local) / "Stardust-Neko-Pointers" / "previous-pointers.clixml"

                # 1. Cancel in Level-2 size menu ("1\n0\n\n") on 60fps edition must leave registry & snapshot untouched
                ps1_60 = THEMES_60_DIR / "Install-Cursors.ps1"
                cancel_res = _run_ps1(
                    ps1_60,
                    [
                        "-Action", "Menu",
                        "-RegistryPath", test_subkey,
                        "-AccessibilityRegistryPath", test_acc_subkey,
                        "-SkipReload",
                    ],
                    env_ovr,
                    stdin_text="1\n0\n\n",
                )
                self.assertEqual(cancel_res.returncode, 0, f"Menu cancel failed:\n{cancel_res.stdout}\n{cancel_res.stderr}")
                self.assertFalse(snap_file.exists(), "Cancel in size menu should not create snapshot")
                after_cancel = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                self.assertEqual(after_cancel[""][2], "Menu Original Scheme")
                self.assertEqual(after_cancel["CursorBaseSize"][2], 32)
                after_cancel_acc = _snapshot_hkcu_values(test_acc_subkey, ["CursorSize"])
                self.assertEqual(after_cancel_acc["CursorSize"][2], 1)

                # 2. Clean 2-level flow on 60fps edition: theme [1] Soft-Companion-Light -> size [2] 48px ("1\n2\n\n")
                apply_res = _run_ps1(
                    ps1_60,
                    [
                        "-Action", "Menu",
                        "-RegistryPath", test_subkey,
                        "-AccessibilityRegistryPath", test_acc_subkey,
                        "-SkipReload",
                    ],
                    env_ovr,
                    stdin_text="1\n2\n\n",
                )
                self.assertEqual(apply_res.returncode, 0, f"Menu install failed:\n{apply_res.stdout}\n{apply_res.stderr}")
                self.assertTrue(snap_file.is_file(), "Snapshot missing after menu install")
                after_apply = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                self.assertEqual(after_apply[""][2], SCHEME_NAMES_60FPS["Soft-Companion-Light"])
                self.assertIn("v3.0-60fps", str(after_apply["Arrow"][2]))
                self.assertEqual(after_apply["CursorBaseSize"][2], 48)
                after_apply_acc = _snapshot_hkcu_values(test_acc_subkey, ["CursorSize"])
                self.assertEqual(after_apply_acc["CursorSize"][2], 2)

                # Verify ONLY the 4 60fps schemes were registered (never mixed with 30fps!)
                menu_schemes = _snapshot_schemes(test_subkey)
                for s60 in SCHEME_NAMES_60FPS.values():
                    self.assertTrue(menu_schemes[s60][0], f"Missing 60fps scheme {s60}")
                for s30 in SCHEME_NAMES.values():
                    self.assertFalse(menu_schemes[s30][0], f"60fps installer should NOT register 30fps scheme {s30}")

                # 3. Restore via menu [5] puts both theme and size back
                restore_res = _run_ps1(
                    ps1_60,
                    [
                        "-Action", "Menu",
                        "-RegistryPath", test_subkey,
                        "-AccessibilityRegistryPath", test_acc_subkey,
                        "-SkipReload",
                    ],
                    env_ovr,
                    stdin_text="5\n\n",
                )
                self.assertEqual(restore_res.returncode, 0, f"Menu restore failed:\n{restore_res.stdout}\n{restore_res.stderr}")
                self.assertFalse(snap_file.exists())
                restored = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                self.assertEqual(restored[""][2], "Menu Original Scheme")
                self.assertEqual(restored["CursorBaseSize"][2], 32)
                restored_acc = _snapshot_hkcu_values(test_acc_subkey, ["CursorSize"])
                self.assertEqual(restored_acc["CursorSize"][2], 1)
        finally:
            _delete_hkcu_tree(test_subkey)
            _delete_hkcu_tree(test_acc_subkey)

    def test_live_round_trip_install_switch_and_restore(self) -> None:
        live_subkey = r"Control Panel\Cursors"
        before_cursors = _snapshot_hkcu_values(live_subkey, TRACKED_VALUES)
        before_schemes = _snapshot_schemes(live_subkey)
        try:
            before_acc = _snapshot_hkcu_values(ACCESSIBILITY_SUBKEY, ["CursorSize"])
        except FileNotFoundError:
            before_acc = {"CursorSize": (False, None, None)}
        before_live_size = _query_win32_cursor_size()

        try:
            with tempfile.TemporaryDirectory() as tmp_local:
                env_ovr = {"LOCALAPPDATA": tmp_local}
                install_base = Path(tmp_local) / "Stardust-Neko-Pointers"
                snap_file = install_base / "previous-pointers.clixml"

                # 1. Install Soft-Companion-Light from dedicated 60 FPS edition with Medium (48px)
                res1 = _run_ps1(
                    THEMES_60_DIR / "Install-Cursors.ps1",
                    ["-Action", "Install", "-Theme", "Soft-Companion-Light", "-Size", "Medium"],
                    env_ovr,
                )
                self.assertEqual(
                    res1.returncode,
                    0,
                    f"Live Install Soft-Companion-Light 60fps failed:\nSTDOUT:\n{res1.stdout}\nSTDERR:\n{res1.stderr}",
                )
                self.assertTrue(snap_file.is_file(), "previous-pointers.clixml not created")
                snap_bytes_initial = snap_file.read_bytes()

                schemes_after = _snapshot_schemes(live_subkey)
                for scheme_name in SCHEME_NAMES_60FPS.values():
                    self.assertTrue(
                        schemes_after[scheme_name][0],
                        f"Scheme {scheme_name} not registered in HKCU\\Control Panel\\Cursors\\Schemes",
                    )
                    scheme_entries = str(schemes_after[scheme_name][2]).split(",")
                    self.assertEqual(len(scheme_entries), 17)
                    for p_str in scheme_entries:
                        self.assertTrue(
                            Path(p_str).is_file(),
                            f"Scheme {scheme_name} references missing file: {p_str}",
                        )

                active1 = _snapshot_hkcu_values(live_subkey, TRACKED_VALUES)
                self.assertEqual(active1[""][2], SCHEME_NAMES_60FPS["Soft-Companion-Light"])
                self.assertIn("v3.0-60fps", str(active1["Arrow"][2]))
                self.assertEqual(active1["Scheme Source"][2], 1)
                self.assertEqual(active1["CursorBaseSize"][2], 48)
                acc1 = _snapshot_hkcu_values(ACCESSIBILITY_SUBKEY, ["CursorSize"])
                self.assertEqual(acc1["CursorSize"][2], 2)
                self.assertEqual(_query_win32_cursor_size(), 48)
                for role in CANONICAL_ROLES:
                    p = Path(str(active1[role][2]))
                    self.assertTrue(p.is_file(), f"Active {role} pointer missing: {p}")
                    self.assertIn("Soft-Companion-Light", str(p))

                # 2. Switch to Pure-Sparkle-Dark from dedicated 30 FPS edition with Large (64px);
                # pre-install snapshot must NOT be overwritten
                res2 = _run_ps1(
                    THEMES_30_DIR / "Install-Cursors.ps1",
                    ["-Action", "Install", "-Theme", "Pure-Sparkle-Dark", "-Size", "Large"],
                    env_ovr,
                )
                self.assertEqual(
                    res2.returncode,
                    0,
                    f"Live Install Pure-Sparkle-Dark 30fps failed:\nSTDOUT:\n{res2.stdout}\nSTDERR:\n{res2.stderr}",
                )
                self.assertEqual(
                    snap_file.read_bytes(),
                    snap_bytes_initial,
                    "previous-pointers.clixml was overwritten when switching editions!",
                )

                active2 = _snapshot_hkcu_values(live_subkey, TRACKED_VALUES)
                self.assertEqual(active2[""][2], SCHEME_NAMES["Pure-Sparkle-Dark"])
                self.assertIn("v3.0-30fps", str(active2["Arrow"][2]))
                self.assertEqual(active2["Scheme Source"][2], 1)
                self.assertEqual(active2["CursorBaseSize"][2], 64)
                acc2 = _snapshot_hkcu_values(ACCESSIBILITY_SUBKEY, ["CursorSize"])
                self.assertEqual(acc2["CursorSize"][2], 3)
                self.assertEqual(_query_win32_cursor_size(), 64)
                for role in CANONICAL_ROLES:
                    p = Path(str(active2[role][2]))
                    self.assertTrue(p.is_file(), f"Active {role} pointer missing: {p}")
                    self.assertIn("Pure-Sparkle-Dark", str(p))

                # 3. Restore original operator pointers and size
                res3 = _run_ps1(ROOT_PS1, ["-Action", "Restore"], env_ovr)
                self.assertEqual(
                    res3.returncode,
                    0,
                    f"Live Restore failed:\nSTDOUT:\n{res3.stdout}\nSTDERR:\n{res3.stderr}",
                )
                self.assertFalse(
                    snap_file.exists(),
                    "previous-pointers.clixml should be removed after Restore",
                )

                after_restore = _snapshot_hkcu_values(live_subkey, TRACKED_VALUES)
                self.assertEqual(
                    after_restore,
                    before_cursors,
                    "Restored HKCU\\Control Panel\\Cursors does not match pre-install snapshot",
                )
                after_restore_acc = _snapshot_hkcu_values(ACCESSIBILITY_SUBKEY, ["CursorSize"])
                self.assertEqual(after_restore_acc, before_acc)
                self.assertEqual(_query_win32_cursor_size(), before_live_size)
        finally:
            # Unconditional safety guard restoring the operator's exact original registry & live size state
            _restore_hkcu_values(f"{live_subkey}\\Schemes", before_schemes)
            _restore_hkcu_values(live_subkey, before_cursors)
            _restore_hkcu_values(ACCESSIBILITY_SUBKEY, before_acc)
            _set_win32_cursor_size(before_live_size)
            _reload_win32_cursors()

    def test_extended_cursor_auto_and_fixed_size(self) -> None:
        compiler = Path(r"C:\Program Files\Windhawk\Compiler\bin\clang++.exe")
        if not compiler.exists():
            self.skipTest("Windhawk compiler not installed")
        with tempfile.TemporaryDirectory() as tmp:
            exe = Path(tmp) / "cursor-size.exe"
            source = REPO_ROOT / "tests" / "test_cursor_scaling.cpp"
            subprocess.run([
                str(compiler), "-std=c++23", "-DWH_MOD", "-DWH_EDITING", "-DUNICODE", "-D_UNICODE",
                "-DWINVER=0x0A00", "-D_WIN32_WINNT=0x0A00", "-DNTDDI_VERSION=0x0A000008",
                "-municode", "-static", str(source), "-o", str(exe), "-lgdi32", "-luser32", "-ladvapi32",
            ], check=True, timeout=60)
            asset = THEMES_60_DIR / "Soft-Companion-Light" / "Extended" / "ext-grab.ani"
            result = subprocess.run([str(exe), str(asset)], capture_output=True, text=True, timeout=15)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            roots = [Path(os.environ[name]) for name in ("ProgramFiles", "ProgramFiles(x86)", "LOCALAPPDATA") if name in os.environ]
            chrome_dlls = [p for root in roots for p in (root / "Google/Chrome/Application").glob("[0-9]*.*.*.*/chrome.dll")]
            if chrome_dlls:
                chrome_dll = max(chrome_dlls, key=lambda p: tuple(map(int, p.parent.name.split("."))))
                pan = subprocess.run([str(exe), "--chrome-pan", str(chrome_dll)], capture_output=True, text=True, timeout=15)
                self.assertEqual(pan.returncode, 0, pan.stdout + pan.stderr)

    def test_check_update_version_compare_mirror_fallback_and_reapply(self) -> None:
        import http.server
        import io
        import json
        import threading
        import zipfile

        uid = uuid.uuid4().hex[:12]
        test_subkey = f"Software\\StardustNekoPointersUpdate_{uid}"
        test_acc_subkey = f"Software\\StardustNekoPointersUpdateAcc_{uid}"
        try:
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, test_subkey, 0, winreg.KEY_SET_VALUE
            ) as k:
                winreg.SetValueEx(k, "", 0, winreg.REG_SZ, "Update Original Scheme")
                winreg.SetValueEx(k, "Scheme Source", 0, winreg.REG_DWORD, 2)
                winreg.SetValueEx(k, "Arrow", 0, winreg.REG_EXPAND_SZ, "%SystemRoot%\\cursors\\aero_arrow.cur")
                winreg.SetValueEx(k, "CursorBaseSize", 0, winreg.REG_DWORD, 48)
            with winreg.CreateKeyEx(
                winreg.HKEY_CURRENT_USER, test_acc_subkey, 0, winreg.KEY_SET_VALUE
            ) as ak:
                winreg.SetValueEx(ak, "CursorSize", 0, winreg.REG_DWORD, 2)

            src_theme = THEMES_60_DIR / "Soft-Companion-Light"
            scheme = json.loads((src_theme / "Scheme.json").read_text(encoding="utf-8"))
            scheme["Version"] = "9.9.9"
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
                zf.writestr("Scheme.json", json.dumps(scheme, indent=2) + "\n")
                zf.write(src_theme / "Normal-Still.cur", "Normal-Still.cur")
                for rel in list(scheme["Roles"].values()) + list(scheme["ExtendedRoles"].values()):
                    zf.writestr(rel, b"RIFF")
                zf.write(src_theme / "Install-Cursors.ps1", "Install-Cursors.ps1")
                zf.write(src_theme / "Install.cmd", "Install.cmd")
            zip_bytes = buf.getvalue()

            state = {"direct_hits": 0, "mirror_hits": 0}
            server_holder: dict[str, int] = {}

            class Handler(http.server.BaseHTTPRequestHandler):
                def log_message(self, format, *args):
                    pass

                def do_GET(self):
                    port = server_holder["port"]
                    if self.path == "/latest":
                        payload = json.dumps({
                            "tag_name": "v9.9.9",
                            "name": "Stardust Neko Pointers v9.9.9",
                            "body": "测试更新说明",
                            "html_url": f"http://127.0.0.1:{port}/releases/tag/v9.9.9",
                            "assets": [
                                {
                                    "name": "Stardust-Neko-Pointers-v9.9.9-60fps-All-Themes.zip",
                                    "browser_download_url": f"http://127.0.0.1:{port}/download/All-Themes.zip",
                                },
                                {
                                    "name": "Stardust-Neko-Pointers-v9.9.9-60fps-Soft-Companion-Light.zip",
                                    "browser_download_url": f"http://127.0.0.1:{port}/download/fail-direct.zip",
                                },
                            ],
                        }).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(payload)))
                        self.end_headers()
                        self.wfile.write(payload)
                    elif self.path == "/latest-same":
                        payload = json.dumps({
                            "tag_name": "v4.0.0",
                            "name": "Stardust Neko Pointers v4.0.0",
                            "body": "",
                            "html_url": f"http://127.0.0.1:{port}/releases/tag/v4.0.0",
                            "assets": [],
                        }).encode("utf-8")
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(payload)))
                        self.end_headers()
                        self.wfile.write(payload)
                    elif self.path == "/download/fail-direct.zip":
                        state["direct_hits"] += 1
                        self.send_response(404)
                        self.end_headers()
                    elif self.path.startswith("/mirror/http://"):
                        state["mirror_hits"] += 1
                        self.send_response(200)
                        self.send_header("Content-Type", "application/zip")
                        self.send_header("Content-Length", str(len(zip_bytes)))
                        self.end_headers()
                        self.wfile.write(zip_bytes)
                    else:
                        self.send_response(404)
                        self.end_headers()

            httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Handler)
            server_holder["port"] = httpd.server_address[1]
            thread = threading.Thread(target=httpd.serve_forever, daemon=True)
            thread.start()
            try:
                with tempfile.TemporaryDirectory() as tmp_local:
                    env_ovr = {"LOCALAPPDATA": tmp_local}
                    install_base = Path(tmp_local) / "Stardust-Neko-Pointers"
                    snap_file = install_base / "previous-pointers.clixml"
                    ver_file = install_base / "installed-version.txt"
                    ps1_standalone = src_theme / "Install-Cursors.ps1"
                    port = server_holder["port"]

                    init_res = _run_ps1(
                        ps1_standalone,
                        [
                            "-Action", "Install",
                            "-Theme", "Soft-Companion-Light",
                            "-Size", "Medium",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                    )
                    self.assertEqual(init_res.returncode, 0, f"Initial install failed:\n{init_res.stdout}\n{init_res.stderr}")
                    self.assertTrue(snap_file.is_file())
                    self.assertTrue(ver_file.is_file())
                    self.assertEqual(ver_file.read_text(encoding="utf-8").strip(), "4.0.0")
                    snap_before = snap_file.read_bytes()

                    check_res = _run_ps1(
                        ps1_standalone,
                        [
                            "-Action", "CheckUpdate",
                            "-CheckOnly",
                            "-UpdateApiUrl", f"http://127.0.0.1:{port}/latest",
                            "-UpdateMirrorPrefixes", f"http://127.0.0.1:{port}/mirror/",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                    )
                    self.assertEqual(check_res.returncode, 0, f"CheckOnly failed:\n{check_res.stdout}\n{check_res.stderr}")
                    self.assertIn("v9.9.9", check_res.stdout)
                    self.assertIn("Soft-Companion-Light.zip", check_res.stdout)
                    self.assertEqual(state["direct_hits"], 0)
                    self.assertEqual(state["mirror_hits"], 0)
                    self.assertEqual(_snapshot_hkcu_values(test_subkey, TRACKED_VALUES)[""][2], SCHEME_NAMES_60FPS["Soft-Companion-Light"])

                    all_check = _run_ps1(
                        ROOT_PS1,
                        [
                            "-Action", "CheckUpdate",
                            "-CheckOnly",
                            "-RootDir", str(THEMES_60_DIR),
                            "-UpdateApiUrl", f"http://127.0.0.1:{port}/latest",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                    )
                    self.assertEqual(all_check.returncode, 0, f"All-Themes check failed:\n{all_check.stdout}\n{all_check.stderr}")
                    self.assertIn("All-Themes.zip", all_check.stdout)

                    same_res = _run_ps1(
                        ps1_standalone,
                        [
                            "-Action", "CheckUpdate",
                            "-CheckOnly",
                            "-UpdateApiUrl", f"http://127.0.0.1:{port}/latest-same",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                    )
                    self.assertEqual(same_res.returncode, 0, f"Same check failed:\n{same_res.stdout}\n{same_res.stderr}")
                    self.assertIn("当前已是最新版本", same_res.stdout)

                    upd_res = _run_ps1(
                        ps1_standalone,
                        [
                            "-Action", "CheckUpdate",
                            "-Yes",
                            "-UpdateApiUrl", f"http://127.0.0.1:{port}/latest",
                            "-UpdateMirrorPrefixes", f"http://127.0.0.1:{port}/mirror/",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                    )
                    self.assertEqual(upd_res.returncode, 0, f"Update failed:\n{upd_res.stdout}\n{upd_res.stderr}")
                    self.assertIn("已更新到 v9.9.9", upd_res.stdout)
                    self.assertGreaterEqual(state["direct_hits"], 1)
                    self.assertGreaterEqual(state["mirror_hits"], 1)
                    installed_scheme = json.loads((install_base / "v3.0-60fps" / "Soft-Companion-Light" / "Scheme.json").read_text(encoding="utf-8"))
                    self.assertEqual(installed_scheme["Version"], "9.9.9")
                    self.assertEqual(ver_file.read_text(encoding="utf-8").strip(), "9.9.9")
                    self.assertEqual(snap_file.read_bytes(), snap_before, "Update must preserve original backup snapshot")
                    after_upd = _snapshot_hkcu_values(test_subkey, TRACKED_VALUES)
                    self.assertEqual(after_upd[""][2], SCHEME_NAMES_60FPS["Soft-Companion-Light"])
                    self.assertEqual(after_upd["CursorBaseSize"][2], 48)
                    after_acc = _snapshot_hkcu_values(test_acc_subkey, ["CursorSize"])
                    self.assertEqual(after_acc["CursorSize"][2], 2)

                    old_folder_res = _run_ps1(
                        ps1_standalone,
                        [
                            "-Action", "CheckUpdate",
                            "-CheckOnly",
                            "-UpdateApiUrl", f"http://127.0.0.1:{port}/latest",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                    )
                    self.assertEqual(old_folder_res.returncode, 0, f"Old folder check failed:\n{old_folder_res.stdout}\n{old_folder_res.stderr}")
                    self.assertIn("当前已是最新版本（v9.9.9）", old_folder_res.stdout)

                    menu_res = _run_ps1(
                        ps1_standalone,
                        [
                            "-Action", "Menu",
                            "-UpdateApiUrl", f"http://127.0.0.1:{port}/latest-same",
                            "-RegistryPath", test_subkey,
                            "-AccessibilityRegistryPath", test_acc_subkey,
                            "-SkipReload",
                        ],
                        env_ovr,
                        stdin_text="3\n\n",
                    )
                    self.assertEqual(menu_res.returncode, 0, f"Menu check update failed:\n{menu_res.stdout}\n{menu_res.stderr}")
                    self.assertIn("检查更新", menu_res.stdout)
                    self.assertIn("当前已是最新版本", menu_res.stdout)
            finally:
                httpd.shutdown()
                httpd.server_close()
        finally:
            _delete_hkcu_tree(test_subkey)
            _delete_hkcu_tree(test_acc_subkey)

    def test_windhawk_v113_sync_encoding_and_compile(self) -> None:
        src_wh_cpp = REPO_ROOT / "windhawk" / "stardust-neko-extra-cursors.wh.cpp"
        src_wh_ps1 = REPO_ROOT / "windhawk" / "Install-WindhawkMod.ps1"
        src_root_ps1 = ROOT_PS1

        cpp_text = src_wh_cpp.read_text(encoding="utf-8")
        for token in (
            "@version         1.1.3",
            "ole32.dll",
            "comctl32.dll",
            "explorerframe.dll",
            "MapSystemModuleCursor",
            "EnsureCursorKindLoaded",
            "g_slotLoaded",
            "IsElectronRunAsNode",
            "DestroyCollectedCursors",
        ):
            self.assertIn(token, cpp_text, f"Missing expected token in Windhawk mod: {token}")

        # Verify UTF-8 BOM + strict CRLF on both root PowerShell scripts
        for ps1 in (src_root_ps1, src_wh_ps1):
            raw = ps1.read_bytes()
            self.assertTrue(raw.startswith(b"\xef\xbb\xbf"), f"Missing UTF-8 BOM: {ps1}")
            stripped = raw[3:]
            self.assertNotIn(b"\n", stripped.replace(b"\r\n", b""), f"Found lone LF in {ps1}")

        # Verify all 10 synced destinations under themes/ match root byte-for-byte
        theme_names = (
            "Soft-Companion-Light",
            "Soft-Companion-Dark",
            "Pure-Sparkle-Light",
            "Pure-Sparkle-Dark",
        )
        sync_dirs: list[Path] = []
        for fps_dir in (THEMES_30_DIR, THEMES_60_DIR):
            sync_dirs.append(fps_dir)
            for t_name in theme_names:
                sync_dirs.append(fps_dir / t_name)
        self.assertEqual(len(sync_dirs), 10)

        root_ps1_bytes = src_root_ps1.read_bytes()
        self.assertIn(b"$InstallerVersion = '4.0.0'", root_ps1_bytes)
        for fps_dir in (THEMES_30_DIR, THEMES_60_DIR):
            for t_name in theme_names:
                scheme_obj = json.loads((fps_dir / t_name / "Scheme.json").read_text(encoding="utf-8"))
                self.assertEqual(str(scheme_obj.get("Version")), "4.0.0")
        wh_cpp_bytes = src_wh_cpp.read_bytes()
        wh_ps1_bytes = src_wh_ps1.read_bytes()
        for dest in sync_dirs:
            self.assertEqual((dest / "Install-Cursors.ps1").read_bytes(), root_ps1_bytes, f"Out-of-sync Install-Cursors.ps1 in {dest}")
            self.assertEqual((dest / "windhawk" / "stardust-neko-extra-cursors.wh.cpp").read_bytes(), wh_cpp_bytes, f"Out-of-sync mod cpp in {dest}")
            self.assertEqual((dest / "windhawk" / "Install-WindhawkMod.ps1").read_bytes(), wh_ps1_bytes, f"Out-of-sync Install-WindhawkMod.ps1 in {dest}")

        # Compile with real Windhawk clang++ for both 64-bit & 32-bit when installed
        compiler_dir = Path(r"C:\Program Files\Windhawk\Compiler")
        clang = compiler_dir / "bin" / "clang++.exe"
        engine_base = Path(r"C:\Program Files\Windhawk\Engine")
        if clang.is_file() and engine_base.is_dir():
            versions = sorted([p for p in engine_base.iterdir() if p.is_dir()], key=lambda p: p.name)
            self.assertTrue(versions, f"No Windhawk Engine version dir found under {engine_base}")
            engine_dir = versions[-1]
            mod_id = "local@stardust-neko-extra-cursors"
            mod_ver = "1.1.3"
            with tempfile.TemporaryDirectory() as tmp_dir:
                tmp_path = Path(tmp_dir)
                for sub, triple in (("64", "x86_64-w64-mingw32"), ("32", "i686-w64-mingw32")):
                    wh_lib = engine_dir / sub / "windhawk.lib"
                    self.assertTrue(wh_lib.is_file(), f"Missing {wh_lib}")
                    out_dll = tmp_path / f"mod_{sub}.dll"
                    rsp_path = tmp_path / f"wh_{sub}.rsp"
                    rsp_lines = [
                        "-std=c++23", "-O2", "-shared",
                        "-DUNICODE", "-D_UNICODE",
                        "-DWINVER=0x0A00", "-D_WIN32_WINNT=0x0A00",
                        "-D_WIN32_IE=0x0A00", "-DNTDDI_VERSION=0x0A000008",
                        "-D__USE_MINGW_ANSI_STDIO=0",
                        "-DWH_MOD",
                        f'-DWH_MOD_ID=L\\"{mod_id}\\"',
                        f'-DWH_MOD_VERSION=L\\"{mod_ver}\\"',
                        f'"{wh_lib.as_posix()}"',
                        "-x", "c++",
                        f'"{src_wh_cpp.as_posix()}"',
                        "-include", "windhawk_api.h",
                        "-target", triple,
                        "-Wl,--export-all-symbols",
                        "-o", f'"{out_dll.as_posix()}"',
                        "-lgdi32", "-luser32", "-ladvapi32",
                    ]
                    rsp_path.write_text("\r\n".join(rsp_lines), encoding="utf-8")
                    res = subprocess.run(
                        [str(clang), f"@{rsp_path}"],
                        cwd=str(compiler_dir),
                        capture_output=True,
                        text=True,
                        encoding="utf-8",
                        errors="replace",
                        timeout=60,
                    )
                    self.assertEqual(
                        res.returncode,
                        0,
                        f"clang++ failed for {sub}-bit:\nSTDOUT:\n{res.stdout}\nSTDERR:\n{res.stderr}",
                    )
                    self.assertTrue(out_dll.is_file() and out_dll.stat().st_size > 0, f"Empty DLL output for {sub}-bit")


if __name__ == "__main__":
    unittest.main()
