import configparser
import os
import sys
import tempfile
import unittest
from unittest.mock import MagicMock, patch

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "imageroot", "pypkg")))

from autoupdater import (
    AptUnattendedBackend,
    DnfAutomaticBackend,
    configure_systemd_timer,
    get_os_update_backend,
    get_timer_status,
)


class TestOsDetection(unittest.TestCase):
    @patch("shutil.which")
    def test_detects_dnf_backend(self, mock_which):
        mock_which.side_effect = lambda cmd: "/usr/bin/dnf" if cmd == "dnf" else None
        backend = get_os_update_backend()
        self.assertIsInstance(backend, DnfAutomaticBackend)
        self.assertEqual(backend.timer_unit, "dnf-automatic.timer")

    @patch("shutil.which")
    def test_detects_apt_backend(self, mock_which):
        mock_which.side_effect = lambda cmd: "/usr/bin/apt-get" if cmd == "apt-get" else None
        backend = get_os_update_backend()
        self.assertIsInstance(backend, AptUnattendedBackend)
        self.assertEqual(backend.timer_unit, "apt-daily-upgrade.timer")

    @patch("shutil.which", return_value=None)
    def test_unsupported_os_raises(self, _mock_which):
        with self.assertRaises(RuntimeError):
            get_os_update_backend()


class TestDnfAutomaticBackend(unittest.TestCase):
    def setUp(self):
        self.backend = DnfAutomaticBackend()

    @patch("subprocess.run")
    def test_ensure_installed_skips_when_present(self, mock_run):
        mock_run.return_value = MagicMock(returncode=0)
        self.backend.ensure_installed()
        mock_run.assert_called_once_with(["rpm", "-q", "dnf-automatic"], capture_output=True)

    @patch("subprocess.run")
    def test_ensure_installed_installs_when_missing(self, mock_run):
        mock_run.side_effect = [
            MagicMock(returncode=1),
            MagicMock(returncode=0),
        ]
        self.backend.ensure_installed()
        self.assertEqual(mock_run.call_count, 2)
        self.assertEqual(
            mock_run.call_args_list[1][0][0],
            ["dnf", "install", "-y", "dnf-automatic"],
        )

    def test_apply_config_modes_and_email(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            conf_path = os.path.join(tmpdir, "automatic.conf")
            with open(conf_path, "w", encoding="utf-8") as f:
                f.write("[commands]\nupgrade_type = security\n")

            orig_open = open

            def redirected_open(path, *args, **kwargs):
                if path == "/etc/dnf/automatic.conf":
                    path = conf_path
                return orig_open(path, *args, **kwargs)

            with patch("builtins.open", side_effect=redirected_open):
                self.backend.apply_config("reboot", "admin@example.com", "/opt/sendmail")

            cfg = configparser.ConfigParser()
            cfg.read(conf_path)
            self.assertEqual(cfg["commands"]["upgrade_type"], "security")
            self.assertEqual(cfg["commands"]["download_updates"], "yes")
            self.assertEqual(cfg["commands"]["apply_updates"], "yes")
            self.assertEqual(cfg["commands"]["reboot"], "when-needed")
            self.assertEqual(cfg["emitters"]["emit_via"], "stdio,command_email")
            self.assertEqual(cfg["command_email"]["email_to"], "admin@example.com")
            self.assertIn("/opt/sendmail", cfg["command_email"]["command_format"])

    @patch("subprocess.run")
    def test_check_reboot_required(self, mock_run):
        mock_run.return_value = MagicMock(returncode=1)
        self.assertTrue(self.backend.check_reboot_required())
        mock_run.return_value = MagicMock(returncode=0)
        self.assertFalse(self.backend.check_reboot_required())


class TestAptUnattendedBackend(unittest.TestCase):
    def setUp(self):
        self.backend = AptUnattendedBackend()

    @patch("subprocess.run")
    def test_ensure_installed_installs_noninteractively(self, mock_run):
        mock_run.side_effect = [
            MagicMock(returncode=1),
            MagicMock(returncode=0),
            MagicMock(returncode=0),
        ]
        self.backend.ensure_installed()
        self.assertEqual(mock_run.call_count, 3)
        self.assertEqual(mock_run.call_args_list[1][0][0], ["apt-get", "update", "-qq"])
        self.assertEqual(
            mock_run.call_args_list[2][0][0],
            ["apt-get", "install", "-y", "-qq", "unattended-upgrades"],
        )
        self.assertEqual(
            mock_run.call_args_list[2][1]["env"]["DEBIAN_FRONTEND"],
            "noninteractive",
        )

    def test_apply_config_writes_dropin_files(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            auto_path = os.path.join(tmpdir, "20auto-upgrades")
            local_path = os.path.join(tmpdir, "52unattended-upgrades-local")
            orig_open = open

            def redirected_open(path, *args, **kwargs):
                if path == "/etc/apt/apt.conf.d/20auto-upgrades":
                    path = auto_path
                elif path == "/etc/apt/apt.conf.d/52unattended-upgrades-local":
                    path = local_path
                return orig_open(path, *args, **kwargs)

            with patch("os.makedirs"), patch("builtins.open", side_effect=redirected_open):
                self.backend.apply_config("apply", "ops@example.com", "/opt/sendmail")

            with orig_open(auto_path, "r", encoding="utf-8") as f:
                auto_content = f.read()
            self.assertIn('APT::Periodic::Unattended-Upgrade "1";', auto_content)

            with orig_open(local_path, "r", encoding="utf-8") as f:
                local_content = f.read()
            self.assertIn('Unattended-Upgrade::Automatic-Reboot "false";', local_content)
            self.assertIn('Unattended-Upgrade::Mail "ops@example.com";', local_content)


class TestSystemdTimerHelpers(unittest.TestCase):
    def test_get_timer_status_not_installed(self):
        status = get_timer_status("dnf-automatic.timer", installed=False)
        self.assertEqual(
            status,
            {
                "installed": False,
                "active": False,
                "enabled": False,
                "next_run": "n/a",
                "last_run": "n/a",
            },
        )

    @patch("subprocess.run")
    def test_get_timer_status_parses_systemctl_show(self, mock_run):
        mock_run.return_value = MagicMock(
            returncode=0,
            stdout=(
                "ActiveState=active\n"
                "UnitFileState=enabled\n"
                "NextElapseUSecRealtime=Wed 2026-12-30 01:05:00 CET\n"
                "LastTriggerUSec=Tue 2026-12-29 01:02:00 CET\n"
            ),
        )
        status = get_timer_status("dnf-automatic.timer", installed=True)
        self.assertTrue(status["installed"])
        self.assertTrue(status["active"])
        self.assertTrue(status["enabled"])
        self.assertEqual(status["next_run"], "Wed 2026-12-30 01:05:00 CET")
        self.assertEqual(status["last_run"], "Tue 2026-12-29 01:02:00 CET")


if __name__ == "__main__":
    unittest.main()
