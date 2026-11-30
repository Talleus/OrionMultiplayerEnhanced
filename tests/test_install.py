from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch
import hashlib

from modkit.install import install_game, uninstall_game
from modkit.patcher import InstallError
from modkit.bundle import build_game_bundle
import test_patcher as fixtures


class InstallationTests(unittest.TestCase):
    tearDown = fixtures.PatcherTests.tearDown

    def setUp(self):
        fixtures.PatcherTests.setUp(self)
        build_game_bundle(self.source, self.root / "bundle", self.payload)

    def test_uninstall_preserves_added_and_modified_files(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        (target / "personal.txt").write_text("keep")
        (target / "Adobe AIR/runtime.dll").write_bytes(b"user-modified")
        report = uninstall_game(target)
        self.assertTrue((target / "personal.txt").exists())
        self.assertTrue((target / "Adobe AIR/runtime.dll").exists())
        self.assertFalse((target / "Orion.swf").exists())
        self.assertEqual(len(report["preserved_modified"]), 1)
        self.assertTrue((self.source / "Orion.swf").exists())

    def test_clean_uninstall_removes_only_installation(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        report = uninstall_game(target)
        self.assertFalse(report["remaining_folder"])
        self.assertTrue(self.source.exists())

    def test_tampered_ownership_record_fails_closed(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        marker = target / "mod-install.json"
        record = json.loads(marker.read_text(encoding="utf-8"))
        record["owned_files"].append({"path": "../original/Orion.swf", "sha256": "x"})
        marker.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InstallError):
            uninstall_game(target)
        self.assertTrue((target / "Orion.swf").exists())
        self.assertTrue((self.source / "Orion.swf").exists())


    def test_external_shortcut_rejected_before_owned_files_are_removed(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        outside = self.root / "unrelated" / "OrionMultiplayerEnhanced.lnk"
        outside.parent.mkdir()
        outside.write_bytes(b"unrelated shortcut")
        marker = target / "mod-install.json"
        record = json.loads(marker.read_text(encoding="utf-8"))
        record["shortcuts"] = [{"path": str(outside), "sha256": hashlib.sha256(outside.read_bytes()).hexdigest()}]
        marker.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InstallError):
            uninstall_game(target)
        self.assertTrue(outside.is_file())
        self.assertTrue((target / "Orion.swf").is_file())
        self.assertTrue(marker.is_file())

    def test_expected_shortcut_is_removed_but_changed_shortcut_is_preserved(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        shortcut = self.root / "Start menu" / "OrionMultiplayerEnhanced.lnk"
        shortcut.parent.mkdir()
        shortcut.write_bytes(b"original")
        marker = target / "mod-install.json"
        record = json.loads(marker.read_text(encoding="utf-8"))
        record["shortcuts"] = [{"path": str(shortcut), "sha256": hashlib.sha256(shortcut.read_bytes()).hexdigest()}]
        marker.write_text(json.dumps(record), encoding="utf-8")
        shortcut.write_bytes(b"changed by user")
        with patch("modkit.install.known_shortcut_paths", return_value=[shortcut]):
            uninstall_game(target)
        self.assertEqual(shortcut.read_bytes(), b"changed by user")

    def test_partial_shortcut_creation_restores_existing_shortcut(self):
        target = self.root / "installed"
        shortcut = self.root / "OrionMultiplayerEnhanced.lnk"
        shortcut.write_bytes(b"previous installation")
        def fail(folder, desktop):
            shortcut.write_bytes(b"incomplete new shortcut")
            raise OSError("shortcut creation failed")
        with patch("modkit.install.known_shortcut_paths", return_value=[shortcut]), patch("modkit.install.registration_snapshot", return_value=[("old", "value", 1)]), patch("modkit.install.restore_registration") as restore, patch("modkit.install.create_shortcuts", side_effect=fail):
            with self.assertRaises(OSError):
                install_game(target, self.root)
        self.assertEqual(shortcut.read_bytes(), b"previous installation")
        restore.assert_called_once_with([("old", "value", 1)])
        self.assertFalse(target.exists())

    def test_registration_failure_removes_new_shortcuts(self):
        target = self.root / "installed"
        shortcut = self.root / "OrionMultiplayerEnhanced.lnk"
        def create(folder, desktop):
            shortcut.write_bytes(b"new")
            return []
        with patch("modkit.install.known_shortcut_paths", return_value=[shortcut]), patch("modkit.install.registration_snapshot", return_value=None), patch("modkit.install.restore_registration") as restore, patch("modkit.install.create_shortcuts", side_effect=create), patch("modkit.install.register_install", side_effect=OSError("registration failed")):
            with self.assertRaises(OSError):
                install_game(target, self.root)
        self.assertFalse(shortcut.exists())
        self.assertFalse(target.exists())
        restore.assert_called_once_with(None)

    def test_final_failure_restores_registration_and_shortcut(self):
        target = self.root / "installed"
        shortcut = self.root / "OrionMultiplayerEnhanced.lnk"
        shortcut.write_bytes(b"previous")
        def create(folder, desktop):
            shortcut.write_bytes(b"new")
            return []
        def progress(percent, message):
            if percent == 100:
                raise OSError("notification failure")
        with patch("modkit.install.known_shortcut_paths", return_value=[shortcut]), patch("modkit.install.registration_snapshot", return_value=[("old", "v", 1)]), patch("modkit.install.restore_registration") as restore, patch("modkit.install.create_shortcuts", side_effect=create), patch("modkit.install.register_install"):
            with self.assertRaises(OSError):
                install_game(target, self.root, progress=progress)
        self.assertEqual(shortcut.read_bytes(), b"previous")
        restore.assert_called_once_with([("old", "v", 1)])
        self.assertFalse(target.exists())

    def test_windows_separator_in_owned_path_is_rejected(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        marker = target / "mod-install.json"
        record = json.loads(marker.read_text(encoding="utf-8"))
        record["owned_files"].append({"path": "..\\outside.txt", "sha256": "0" * 64})
        marker.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InstallError):
            uninstall_game(target)
        self.assertTrue((target / "Orion.swf").is_file())

    def test_existing_mod_is_updated_and_user_file_survives(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        expected_swf = (target / "Orion.swf").read_bytes()
        (target / "Orion.swf").write_bytes(b"old release swf")
        (target / "my-notes.txt").write_text("keep this", encoding="utf-8")
        marker = target / "mod-install.json"
        record = json.loads(marker.read_text(encoding="utf-8"))
        # Simulate a file that belonged to the previous release but was removed
        # from the new bundle. The updater must remove it as stale owned content.
        stale = target / "old-release.dat"
        stale.write_bytes(b"old")
        record["owned_files"].append({"path": "old-release.dat", "sha256": hashlib.sha256(b"old").hexdigest()})
        marker.write_text(json.dumps(record), encoding="utf-8")

        updated = install_game(target, self.root, shortcuts=False)

        self.assertTrue((target / "my-notes.txt").is_file())
        self.assertEqual((target / "my-notes.txt").read_text(encoding="utf-8"), "keep this")
        self.assertFalse(stale.exists())
        self.assertEqual((target / "Orion.swf").read_bytes(), expected_swf)
        self.assertEqual(updated["project"], "OrionMultiplayerEnhanced")
        self.assertEqual(updated["installation_type"], "standalone")

    def test_invalid_existing_marker_refuses_without_mutation(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        before = (target / "Orion.swf").read_bytes()
        marker = target / "mod-install.json"
        record = json.loads(marker.read_text(encoding="utf-8"))
        record["project"] = "SomeOtherProject"
        marker.write_text(json.dumps(record), encoding="utf-8")
        with self.assertRaises(InstallError):
            install_game(target, self.root, shortcuts=False)
        self.assertEqual((target / "Orion.swf").read_bytes(), before)
        self.assertEqual(json.loads(marker.read_text(encoding="utf-8"))["project"], "SomeOtherProject")

    def test_update_failure_restores_previous_files_and_marker(self):
        target = self.root / "installed"
        install_game(target, self.root, shortcuts=False)
        marker = target / "mod-install.json"
        old_marker = marker.read_bytes()
        old_swf = b"user-modified previous SWF"
        (target / "Orion.swf").write_bytes(old_swf)
        application_xml = target / "META-INF/AIR/application.xml"
        old_application_xml = application_xml.read_bytes()
        (target / "notes.txt").write_text("keep", encoding="utf-8")

        original_copy2 = __import__("shutil").copy2

        def fail_when_installing_swf(source, destination, *args, **kwargs):
            if Path(source).parent.name == "game" and Path(source).name == "Orion.swf":
                raise OSError("simulated disk write failure")
            return original_copy2(source, destination, *args, **kwargs)

        with patch("modkit.install.shutil.copy2", side_effect=fail_when_installing_swf):
            with self.assertRaisesRegex(OSError, "simulated disk write failure"):
                install_game(target, self.root, shortcuts=False)

        self.assertEqual((target / "Orion.swf").read_bytes(), old_swf)
        self.assertEqual(application_xml.read_bytes(), old_application_xml)
        self.assertEqual(marker.read_bytes(), old_marker)
        self.assertEqual((target / "notes.txt").read_text(encoding="utf-8"), "keep")


if __name__ == "__main__":
    unittest.main()
