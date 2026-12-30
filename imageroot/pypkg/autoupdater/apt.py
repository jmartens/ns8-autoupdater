import os
import subprocess
from .base import OsUpdateBackend


class AptUnattendedBackend(OsUpdateBackend):
    name = "apt"
    timer_unit = "apt-daily-upgrade.timer"

    def is_installed(self) -> bool:
        return (
            subprocess.run(
                ["dpkg", "-s", "unattended-upgrades"], capture_output=True
            ).returncode
            == 0
        )

    def ensure_installed(self) -> None:
        # Implemented in Issue #10
        if not self.is_installed():
            raise RuntimeError("unattended-upgrades package is not installed")

    def apply_config(
        self, update_mode: str, notify_email: str, sendmail_bin: str
    ) -> None:
        # Implemented in Issue #10
        raise NotImplementedError("unattended-upgrades configuration pending Issue #10")

    def check_reboot_required(self) -> bool:
        return os.path.exists("/var/run/reboot-required")
