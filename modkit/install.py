"""Per-user installation, shortcuts, registration and conservative uninstall."""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from .patcher import APP_NAME, InstallError
from .bundle import extract_game, safe_path


UNINSTALL_KEY = r"Software\Microsoft\Windows\CurrentVersion\Uninstall\OrionMultiplayerEnhanced"


def file_hash(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def register_install(target: Path, version: str) -> None:
    if os.name != "nt":
        return
    import winreg

    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
        values = {
            "DisplayName": APP_NAME,
            "DisplayVersion": version,
            "Publisher": "Talleus and contributors (unofficial mod)",
            "InstallLocation": str(target),
            "DisplayIcon": str(target / "mod.ico"),
            "UninstallString": f'"{target / "Uninstall.exe"}" --uninstall',
            "URLInfoAbout": "https://github.com/Talleus/OrionMultiplayerEnhanced",
        }
        for name, value in values.items():
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        for name in ("NoModify", "NoRepair"):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, 1)


def known_shortcut_paths(desktop: bool = True) -> list[Path]:
    if os.name != "nt":
        return []
    import ctypes

    def folder(csidl):
        buffer = ctypes.create_unicode_buffer(32768)
        if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buffer):
            raise InstallError("Could not locate a Windows shortcut folder.")
        return Path(buffer.value)

    paths = [folder(2) / APP_NAME / (APP_NAME + ".lnk")]
    if desktop:
        paths.append(folder(0x10) / (APP_NAME + ".lnk"))
    return paths


def reject_links(path: Path) -> None:
    for item in (path, *path.parents):
        if item.is_symlink() or (hasattr(item, "is_junction") and item.is_junction()):
            raise InstallError("Linked installation metadata paths are unsupported.")


def registration_snapshot() -> list | None:
    if os.name != "nt":
        return None
    import winreg
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
            return [winreg.EnumValue(key, n) for n in range(winreg.QueryInfoKey(key)[1])]
    except FileNotFoundError:
        return None


def restore_registration(snapshot: list | None) -> None:
    if os.name != "nt":
        return
    import winreg
    try:
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except FileNotFoundError:
        pass
    if snapshot is not None:
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
            for name, value, kind in snapshot:
                winreg.SetValueEx(key, name, 0, kind, value)


def create_shortcuts(target: Path, desktop: bool) -> list[dict]:
    if os.name != "nt":
        return []
    # Paths are passed as environment data, never interpolated into shell code.
    env = dict(os.environ, OME_INSTALL_TARGET=str(target), OME_DESKTOP="1" if desktop else "0")
    code = """
$ErrorActionPreference = 'Stop'
$shell = New-Object -ComObject WScript.Shell
$folder = Join-Path ([Environment]::GetFolderPath('Programs')) 'OrionMultiplayerEnhanced'
New-Item -ItemType Directory -Force -Path $folder | Out-Null
$paths = @((Join-Path $folder 'OrionMultiplayerEnhanced.lnk'))
if ($env:OME_DESKTOP -eq '1') {
  $paths += Join-Path ([Environment]::GetFolderPath('Desktop')) 'OrionMultiplayerEnhanced.lnk'
}
foreach ($path in $paths) {
  $link = $shell.CreateShortcut($path)
  $link.TargetPath = Join-Path $env:OME_INSTALL_TARGET 'OrionMultiplayerEnhanced.exe'
  $link.WorkingDirectory = $env:OME_INSTALL_TARGET
  $link.IconLocation = Join-Path $env:OME_INSTALL_TARGET 'mod.ico'
  $link.Description = 'Unofficial modified edition of Orion Sandbox Enhanced'
  $link.Save()
  Write-Output $path
}
"""
    result = subprocess.run(
        ["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", code],
        env=env, capture_output=True, creationflags=0x08000000,
    )
    if result.returncode:
        raise InstallError("The game was prepared but Windows could not create its shortcuts.")
    return [{"path": str(path), "sha256": file_hash(path)}
            for path in known_shortcut_paths(desktop) if path.is_file()]


def _validate_install_record(target: Path, marker: Path) -> tuple[dict, list[tuple[str, Path, str]]]:
    """Validate an existing marker before an in-place update can mutate anything."""
    reject_links(marker)
    try:
        record = json.loads(marker.read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as exc:
        raise InstallError("The existing installation marker is unreadable. Nothing was changed.") from exc
    if (not isinstance(record, dict)
            or record.get("project") != APP_NAME
            or record.get("installation_type") != "standalone"
            or not isinstance(record.get("owned_files"), list)):
        raise InstallError("This folder is not a registered OrionMultiplayerEnhanced installation. Nothing was changed.")
    if len(record["owned_files"]) > 10000:
        raise InstallError("The existing ownership record is too large. Nothing was changed.")
    target = target.resolve()
    entries, seen = [], set()
    for item in record["owned_files"]:
        if (not isinstance(item, dict) or not isinstance(item.get("path"), str)
                or not isinstance(item.get("sha256"), str)
                or len(item["sha256"]) != 64
                or any(character not in "0123456789abcdefABCDEF" for character in item["sha256"])):
            raise InstallError("The existing ownership record is invalid. Nothing was changed.")
        relative = safe_path(item["path"])
        key = str(relative).casefold()
        if key in seen or key == "mod-install.json":
            raise InstallError("The existing ownership record contains a duplicate or marker path. Nothing was changed.")
        seen.add(key)
        path = target.joinpath(*relative.parts)
        reject_links(path)
        if not path.resolve().is_relative_to(target):
            raise InstallError("The existing ownership record contains an unsafe path. Nothing was changed.")
        if path.exists() and not path.is_file():
            raise InstallError("The existing installation contains a non-file owned path. Nothing was changed.")
        entries.append((key, path, item["sha256"]))
    launcher = target / (APP_NAME + ".exe")
    if not launcher.is_file():
        raise InstallError("The existing folder is missing the mod launcher. Nothing was changed.")
    return record, entries


def _validate_record_shortcuts(record: dict) -> None:
    shortcuts = record.get("shortcuts", [])
    if not isinstance(shortcuts, list) or len(shortcuts) > 2:
        raise InstallError("The existing shortcut record is invalid. Nothing was changed.")
    allowed = {str(path.absolute()).casefold() for path in known_shortcut_paths(True)}
    for item in shortcuts:
        if (not isinstance(item, dict) or not isinstance(item.get("path"), str)
                or not isinstance(item.get("sha256"), str) or len(item["sha256"]) != 64
                or any(character not in "0123456789abcdefABCDEF" for character in item["sha256"])):
            raise InstallError("The existing shortcut record is invalid. Nothing was changed.")
        path = Path(item["path"])
        if not path.is_absolute() or str(path.absolute()).casefold() not in allowed:
            raise InstallError("The existing shortcut record points outside the known shortcut folders. Nothing was changed.")
        reject_links(path)


def _complete_install(destination: Path, resources: Path, installer: Path | None,
                      record: dict) -> dict:
    """Add the public documentation and ownership list to an extracted game."""
    docs = destination / "mod-docs"
    docs.mkdir(exist_ok=True)
    for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "README.md", "README.ru.md"):
        item = resources / name
        if item.exists():
            shutil.copy2(item, docs / name)
    if (resources / "docs").is_dir():
        guides = docs / "guides"
        if guides.exists():
            shutil.rmtree(guides)
        shutil.copytree(resources / "docs", guides)
    if (resources / "assets/mod.ico").exists():
        shutil.copy2(resources / "assets/mod.ico", destination / "mod.ico")
    if installer is not None:
        shutil.copy2(installer, destination / "Uninstall.exe")
    record["owned_files"] = [
        {"path": path.relative_to(destination).as_posix(), "sha256": file_hash(path)}
        for path in destination.rglob("*") if path.is_file() and path.name != "mod-install.json"
    ]
    return record


def _upgrade_existing(destination: Path, resources: Path, installer: Path | None,
                      desktop: bool, shortcuts: bool, notify) -> dict:
    """Atomically refresh a previous mod install while leaving user files alone."""
    marker = destination / "mod-install.json"
    old_record, old_entries = _validate_install_record(destination, marker)
    _validate_record_shortcuts(old_record)
    old_marker = marker.read_bytes()
    old_keys = {key for key, _, _ in old_entries}
    old_paths = {key: path for key, path, _ in old_entries}
    shortcut_backup = []
    previous_registration = registration_snapshot() if shortcuts else None
    if shortcuts:
        for path in known_shortcut_paths(desktop):
            reject_links(path)
            if path.exists() and not path.is_file():
                raise InstallError("A shortcut destination is not a file.")
            shortcut_backup.append((path, path.read_bytes() if path.exists() else None))

    temp_root = Path(tempfile.mkdtemp(prefix=".ome-upgrade-", dir=str(destination.parent)))
    stage = temp_root / "game"
    backup = temp_root / "backup"
    new_entries: list[tuple[str, Path, str]] = []
    integrations_started = False
    mutation_started = False
    try:
        notify(5, "Verifying the bundled game...")
        extract_game(resources / "bundle", stage, notify)
        notify(75, "Installing documentation and uninstaller...")
        staged_record = json.loads((stage / "mod-install.json").read_text(encoding="utf-8"))
        staged_record = _complete_install(stage, resources, installer, staged_record)
        new_entries = [
            (str(safe_path(item["path"])).casefold(), stage.joinpath(*safe_path(item["path"]).parts), item["sha256"])
            for item in staged_record["owned_files"]
        ]
        new_keys = {key for key, _, _ in new_entries}
        if len(new_entries) > 10000 or len(new_keys) != len(new_entries):
            raise InstallError("The new ownership record is invalid.")

        # Never overwrite an unowned file supplied by the user. A clean old marker
        # owns the runtime, while screenshots, mods, and saves remain untouched.
        for key, staged_path, _ in new_entries:
            target_path = destination.joinpath(*staged_path.relative_to(stage).parts)
            reject_links(target_path)
            if target_path.exists() and key not in old_keys:
                raise InstallError("The existing folder contains an unowned file where the new mod needs to install. Nothing was changed.")

        backup.mkdir()
        old_state = {}
        for key, path, _ in old_entries:
            if path.exists():
                destination_relative = path.relative_to(destination)
                saved = backup.joinpath(*destination_relative.parts)
                saved.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(path, saved)
                old_state[key] = True
            else:
                old_state[key] = False

        # Remove old owned files first, including files no longer present in this release.
        mutation_started = True
        for key, path, _ in old_entries:
            if path.is_file():
                path.unlink()
        for staged_path in sorted(stage.rglob("*"), key=lambda item: len(item.parts)):
            if not staged_path.is_file():
                continue
            relative = staged_path.relative_to(stage)
            target_path = destination.joinpath(*relative.parts)
            reject_links(target_path)
            target_path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(staged_path, target_path)

        notify(90, "Creating shortcuts...")
        integrations_started = shortcuts
        staged_record["shortcuts"] = (create_shortcuts(destination, desktop)
                                       if shortcuts else old_record.get("shortcuts", []))
        if shortcuts:
            register_install(destination, staged_record["version"])
        (destination / "mod-install.json").write_text(
            json.dumps(staged_record, indent=2) + "\n", encoding="utf-8"
        )
        notify(100, "Installation complete.")
        return staged_record
    except Exception as exc:
        try:
            if integrations_started:
                for path, previous in shortcut_backup:
                    reject_links(path)
                    if previous is None:
                        path.unlink(missing_ok=True)
                    else:
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(previous)
                restore_registration(previous_registration)
            if mutation_started:
                # Remove newly introduced owned files and restore the exact old
                # state, including paths that were missing before the update.
                for key, staged_path, _ in new_entries:
                    relative = staged_path.relative_to(stage)
                    target_path = destination.joinpath(*relative.parts)
                    if key not in old_keys or not old_state.get(key, False):
                        if target_path.is_file() and not target_path.is_symlink():
                            target_path.unlink()
                for key, old_path in old_paths.items():
                    saved = backup.joinpath(*old_path.relative_to(destination).parts)
                    if saved.is_file():
                        old_path.parent.mkdir(parents=True, exist_ok=True)
                        shutil.copy2(saved, old_path)
                    elif not old_state.get(key, False) and old_path.is_file() and not old_path.is_symlink():
                        old_path.unlink()
                marker.write_bytes(old_marker)
        except Exception as rollback_error:
            raise InstallError("The update failed and its rollback could not be completed; the installation folder was preserved.") from rollback_error
        raise
    finally:
        shutil.rmtree(temp_root, ignore_errors=True)



def install_game(destination: Path, resources: Path, installer: Path | None = None,
                 desktop: bool = True, shortcuts: bool = True, progress=None) -> dict:
    notify = progress or (lambda percent, message: None)
    destination = Path(destination).expanduser()
    if destination.exists():
        reject_links(destination)
        destination = destination.resolve()
        return _upgrade_existing(destination, resources.resolve(), installer, desktop, shortcuts, notify)
    destination = destination.resolve()
    if destination.exists():
        raise InstallError("Destination already exists. Uninstall the previous mod first, or choose a new empty path.")
    notify(5, "Verifying the bundled game...")
    shortcut_backup = []
    previous_registration = None
    if shortcuts:
        for path in known_shortcut_paths(desktop):
            reject_links(path)
            if path.exists() and not path.is_file():
                raise InstallError("A shortcut destination is not a file.")
            shortcut_backup.append((path, path.read_bytes() if path.exists() else None))
        previous_registration = registration_snapshot()
    record = extract_game(resources / "bundle", destination, notify)
    integrations_started = False
    try:
        notify(75, "Installing documentation and uninstaller...")
        docs = destination / "mod-docs"
        docs.mkdir()
        for name in ("LICENSE", "THIRD_PARTY_NOTICES.md", "README.md", "README.ru.md"):
            item = resources / name
            if item.exists():
                shutil.copy2(item, docs / name)
        if (resources / "docs").is_dir():
            shutil.copytree(resources / "docs", docs / "guides")
        if (resources / "assets/mod.ico").exists():
            shutil.copy2(resources / "assets/mod.ico", destination / "mod.ico")
        if installer is not None:
            shutil.copy2(installer, destination / "Uninstall.exe")
        record["owned_files"] = [
            {"path": path.relative_to(destination).as_posix(), "sha256": file_hash(path)}
            for path in destination.rglob("*") if path.is_file() and path.name != "mod-install.json"
        ]
        notify(90, "Creating shortcuts...")
        integrations_started = shortcuts
        record["shortcuts"] = create_shortcuts(destination, desktop) if shortcuts else []
        if shortcuts:
            register_install(destination, record["version"])
        (destination / "mod-install.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
        notify(100, "Installation complete.")
        return record
    except Exception:
        if integrations_started:
            try:
                for path, previous in shortcut_backup:
                    reject_links(path)
                    if previous is None:
                        path.unlink(missing_ok=True)
                    else:
                        path.parent.mkdir(parents=True, exist_ok=True)
                        path.write_bytes(previous)
                restore_registration(previous_registration)
            except Exception as rollback_error:
                raise InstallError("Windows integration rollback failed; the installation folder was preserved.") from rollback_error
        # Only the previously absent directory created by extract_game is ours.
        shutil.rmtree(destination)
        raise


def uninstall_game(target: Path) -> dict:
    target = target.resolve()
    marker = target / "mod-install.json"
    if not marker.is_file():
        raise InstallError("This is not a registered mod installation.")
    record = json.loads(marker.read_text(encoding="utf-8"))
    if record.get("project") != APP_NAME or not isinstance(record.get("owned_files"), list):
        raise InstallError("Invalid mod ownership record. Nothing was removed.")
    reject_links(marker)
    removals, preserved = [], []
    shortcuts = record.get("shortcuts", [])
    if not isinstance(shortcuts, list) or len(shortcuts) > 2 or len(record["owned_files"]) > 10000:
        raise InstallError("Invalid installation file list. Nothing was removed.")
    seen = set()
    # Validate all owned files AND shortcut paths before removing the first file.
    for item in record["owned_files"]:
        if not isinstance(item, dict) or not isinstance(item.get("sha256"), str) or len(item["sha256"]) != 64:
            raise InstallError("Invalid ownership entry. Nothing was removed.")
        relative = safe_path(item["path"])
        if str(relative).casefold() in seen:
            raise InstallError("Duplicate ownership entry. Nothing was removed.")
        seen.add(str(relative).casefold())
        path = target.joinpath(*relative.parts)
        reject_links(path)
        if not path.resolve().is_relative_to(target):
            raise InstallError("Unsafe ownership path. Nothing was removed.")
        if path.is_file():
            if file_hash(path) == item["sha256"]:
                removals.append(path)
            else:
                preserved.append(str(path))
    allowed = {str(path.absolute()).casefold() for path in known_shortcut_paths(True)}
    shortcut_removals = []
    for item in shortcuts:
        if not isinstance(item, dict) or not isinstance(item.get("path"), str) or not isinstance(item.get("sha256"), str) or len(item["sha256"]) != 64:
            raise InstallError("Invalid shortcut entry. Nothing was removed.")
        path = Path(item["path"])
        if not path.is_absolute() or str(path.absolute()).casefold() not in allowed:
            raise InstallError("Unsafe shortcut path. Nothing was removed.")
        reject_links(path)
        if path.is_file() and file_hash(path) == item["sha256"]:
            shortcut_removals.append(path)
    for path in removals + shortcut_removals:
        path.unlink()
    if os.name == "nt":
        import winreg
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
                location = winreg.QueryValueEx(key, "InstallLocation")[0]
            if Path(location).resolve() == target:
                winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
        except FileNotFoundError:
            pass
    marker.unlink()
    for path in sorted(target.rglob("*"), key=lambda p: len(p.parts), reverse=True):
        if path.is_dir():
            try:
                path.rmdir()
            except OSError:
                pass
    try:
        target.rmdir()
    except OSError:
        pass
    return {"removed": len(removals), "preserved_modified": preserved, "remaining_folder": target.exists()}
