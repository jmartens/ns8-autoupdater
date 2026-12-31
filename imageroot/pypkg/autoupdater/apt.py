import os
import subprocess
import sys
from .base import OsUpdateBackend, SystemUpgradeType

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
        if not self.is_installed():
            env = {**os.environ, "DEBIAN_FRONTEND": "noninteractive"}
            subprocess.run(
                ["apt-get", "update", "-qq"],
                env=env,
                stdout=sys.stderr,
                check=True,
            )
            subprocess.run(
                ["apt-get", "install", "-y", "-qq", "unattended-upgrades"],
                env=env,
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
        os.makedirs("/etc/apt/apt.conf.d", exist_ok=True)

        unattended_enabled = "1" if update_mode in ("apply", "reboot") else "0"
        auto_upgrades = (
            'APT::Periodic::Update-Package-Lists "1";\n'
            'APT::Periodic::Download-Upgradeable-Packages "1";\n'
            f'APT::Periodic::Unattended-Upgrade "{unattended_enabled}";\n'
        )
        with open("/etc/apt/apt.conf.d/20auto-upgrades", "w", encoding="utf-8") as f:
            f.write(auto_upgrades)

        if SystemUpgradeType(upgrade_type) == SystemUpgradeType.SECURITY:
            origins = (
                'Unattended-Upgrade::Origins-Pattern {\n'
                '    "origin=Debian,codename=${distro_codename}-security,label=Debian-Security";\n'
                '};\n'
            )
        else:
            origins = (
                'Unattended-Upgrade::Origins-Pattern {\n'
                '    "origin=Debian,codename=${distro_codename},label=Debian";\n'
                '    "origin=Debian,codename=${distro_codename}-security,label=Debian-Security";\n'
                '    "origin=Debian,codename=${distro_codename}-updates";\n'
                '};\n'
            )

        auto_reboot = "true" if update_mode == "reboot" else "false"
        if notify_email:
            safe_email = notify_email.replace('"', '\\"')
            mail_lines = (
                f'Unattended-Upgrade::Mail "{safe_email}";\n'
                'Unattended-Upgrade::MailReport "on-change";\n'
            )
        else:
            mail_lines = 'Unattended-Upgrade::Mail "";\n'

        local_conf = (
            f"{origins}"
            f'Unattended-Upgrade::Automatic-Reboot "{auto_reboot}";\n'
            f"{mail_lines}"
        )
        with open(
            "/etc/apt/apt.conf.d/52unattended-upgrades-local", "w", encoding="utf-8"
        ) as f:
            f.write(local_conf)

    def check_reboot_required(self) -> bool:
        return os.path.exists("/var/run/reboot-required")
