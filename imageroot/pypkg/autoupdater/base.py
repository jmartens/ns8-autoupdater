import os
import subprocess
from abc import ABC, abstractmethod
from enum import Enum

class SystemUpgradeType(str, Enum):
    SECURITY = "security"
    ALL = "all"

def configure_systemd_timer(
    unit: str, schedule_time: str, random_delay: str, enabled: bool
) -> None:
    override_dir = f"/etc/systemd/system/{unit}.d"
    os.makedirs(override_dir, exist_ok=True)
    with open(os.path.join(override_dir, "override.conf"), "w", encoding="utf-8") as f:
        f.write(
            f"[Timer]\n"
            f"OnCalendar=\n"
            f"OnCalendar=*-*-* {schedule_time}\n"
            f"RandomizedDelaySec={random_delay}\n"
        )

    subprocess.run(["systemctl", "daemon-reload"], check=True)
    timer_action = "enable" if enabled else "disable"
    subprocess.run(["systemctl", timer_action, "--now", unit], check=True)

def configure_service_syslog(service_unit: str, module_id: str) -> None:
    override_dir = f"/etc/systemd/system/{service_unit}.d"
    os.makedirs(override_dir, exist_ok=True)
    with open(os.path.join(override_dir, "override.conf"), "w", encoding="utf-8") as f:
        f.write(f"[Service]\nSyslogIdentifier={module_id}\n")

def get_timer_status(unit: str, installed: bool = True) -> dict:
    if not installed:
        return {
            "installed": False,
            "active": False,
            "enabled": False,
            "next_run": "n/a",
            "last_run": "n/a",
        }

    res = subprocess.run(
        [
            "systemctl",
            "show",
            unit,
            "--property=ActiveState,UnitFileState,NextElapseUSecRealtime,LastTriggerUSec",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    props = {}
    for line in res.stdout.splitlines():
        if "=" in line:
            k, v = line.split("=", 1)
            props[k] = v.strip()

    return {
        "installed": True,
        "active": props.get("ActiveState") == "active",
        "enabled": props.get("UnitFileState") == "enabled",
        "next_run": props.get("NextElapseUSecRealtime") or "n/a",
        "last_run": props.get("LastTriggerUSec") or "n/a",
    }

class OsUpdateBackend(ABC):
    name: str
    timer_unit: str

    @property
    def service_unit(self) -> str:
        return self.timer_unit.removesuffix(".timer") + ".service"

    @abstractmethod
    def is_installed(self) -> bool:
        pass

    @abstractmethod
    def ensure_installed(self) -> None:
        pass

    @abstractmethod
    def apply_config(
        self,
        update_mode: str,
        notify_email: str,
        sendmail_bin: str,
        upgrade_type: SystemUpgradeType = SystemUpgradeType.SECURITY,
    ) -> None:
        pass

    @abstractmethod
    def check_reboot_required(self) -> bool:
        pass

    def configure_timer(
        self,
        schedule_time: str,
        random_delay: str,
        enabled: bool,
        module_id: str | None = None,
    ) -> None:
        if not enabled and not self.is_installed():
            return
        if module_id:
            configure_service_syslog(self.service_unit, module_id)
        configure_systemd_timer(self.timer_unit, schedule_time, random_delay, enabled)

    def get_status(self) -> dict:
        return get_timer_status(self.timer_unit, installed=self.is_installed())
