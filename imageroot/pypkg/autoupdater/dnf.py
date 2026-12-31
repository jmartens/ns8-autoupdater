import configparser
import platform
import subprocess
import sys
from .base import OsUpdateBackend, SystemUpgradeType

class DnfAutomaticBackend(OsUpdateBackend):
    name = "dnf"
    timer_unit = "dnf-automatic.timer"

    def is_installed(self) -> bool:
        return (
            subprocess.run(["rpm", "-q", "dnf-automatic"], capture_output=True).returncode
            == 0
        )

    def ensure_installed(self) -> None:
        if not self.is_installed():
            subprocess.run(
                ["dnf", "install", "-y", "dnf-automatic"],
                stdout=sys.stderr,
                check=True,
            )

    def apply_config(
        self,
        update_mode: str,
        notify_email: str,
        sendmail_bin: str,
        upgrade_type: SystemUpgradeType = SystemUpgradeType.SECURITY,
    ) -> None:
        config = configparser.ConfigParser()
        config.read("/etc/dnf/automatic.conf")
        for section in ("commands", "emitters", "command_email"):
            if not config.has_section(section):
                config.add_section(section)

        config["commands"]["upgrade_type"] = (
            "security"
            if SystemUpgradeType(upgrade_type) == SystemUpgradeType.SECURITY
            else "default"
        )
        config["commands"]["download_updates"] = "yes"
        config["commands"]["apply_updates"] = (
            "yes" if update_mode in ("apply", "reboot") else "no"
        )
        config["commands"]["reboot"] = (
            "when-needed" if update_mode == "reboot" else "never"
        )

        config["emitters"]["emit_via"] = (
            "stdio,command_email" if notify_email else "stdio"
        )
        config["command_email"]["email_from"] = f"root@{platform.node()}"
        config["command_email"]["email_to"] = notify_email
        config["command_email"]["command_format"] = (
            f"{sendmail_bin} {{subject}} {{email_from}} {{email_to}}"
        )

        with open("/etc/dnf/automatic.conf", "w", encoding="utf-8") as f:
            config.write(f)

    def check_reboot_required(self) -> bool:
        try:
            rc = subprocess.run(
                ["/usr/bin/dnf", "needs-restarting", "-r"],
                capture_output=True,
                check=False,
            ).returncode
            return rc != 0
        except FileNotFoundError:
            return False
