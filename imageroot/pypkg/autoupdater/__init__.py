import shutil
from .apt import AptUnattendedBackend
from .base import (
    OsUpdateBackend,
    SystemUpgradeType,
    configure_service_syslog,
    configure_systemd_timer,
    get_timer_status,
)
from .dnf import DnfAutomaticBackend

def get_os_update_backend() -> OsUpdateBackend:
    if shutil.which("dnf"):
        return DnfAutomaticBackend()
    if shutil.which("apt-get"):
        return AptUnattendedBackend()
    raise RuntimeError("Unsupported OS: neither dnf nor apt-get found")

__all__ = [
    "AptUnattendedBackend",
    "DnfAutomaticBackend",
    "OsUpdateBackend",
    "SystemUpgradeType",
    "configure_service_syslog",
    "configure_systemd_timer",
    "get_os_update_backend",
    "get_timer_status",
]
