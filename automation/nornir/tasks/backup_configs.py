"""
Backup running configurations from all devices using Nornir + Netmiko.

Usage:
    python tasks/backup_configs.py
"""

from datetime import datetime
from pathlib import Path

from nornir import InitNornir
from nornir_netmiko.tasks import netmiko_send_command
from nornir_utils.plugins.functions import print_result


BACKUP_DIR = Path("backups")


def backup_config(task):
    BACKUP_DIR.mkdir(exist_ok=True)

    result = task.run(
        task=netmiko_send_command,
        command_string="show running-config",
    )

    timestamp = datetime.now().strftime("%Y%m%d")
    filename = BACKUP_DIR / f"{task.host.name}_{timestamp}.cfg"
    filename.write_text(result.result)


def main():
    nr = InitNornir(config_file="config.yml")
    results = nr.run(task=backup_config)
    print_result(results)


if __name__ == "__main__":
    main()
