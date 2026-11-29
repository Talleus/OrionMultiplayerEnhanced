import unittest
from unittest.mock import patch

from installer import wizard


class UninstallerEntryTests(unittest.TestCase):
    def test_installed_uninstaller_opens_removal_confirmation(self):
        with (patch.object(wizard.sys, "frozen", True, create=True),
              patch.object(wizard.sys, "executable", r"C:\Game\Uninstall.exe"),
              patch.object(wizard.sys, "argv", ["Uninstall.exe"]),
              patch.object(wizard.tk, "Tk") as root,
              patch.object(wizard.messagebox, "askyesno", return_value=False) as confirm,
              patch.object(wizard, "Wizard") as setup,
              patch.object(wizard.subprocess, "Popen") as child):
            self.assertEqual(wizard.main(), 0)
            confirm.assert_called_once()
            setup.assert_not_called()
            child.assert_not_called()
            root.return_value.destroy.assert_called_once()
