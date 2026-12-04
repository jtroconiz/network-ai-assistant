"""
PCI-DSS compliance checks across network devices using Nornir + Netmiko.

Usage:
    python tasks/compliance_check.py
"""

from nornir import InitNornir
from nornir_netmiko.tasks import netmiko_send_command
from rich.console import Console
from rich.table import Table


console = Console()

COMPLIANCE_CHECKS = {
    "plaintext_passwords": {
        "description": "No plaintext passwords in config",
        "severity": "CRITICAL",
        "check": lambda config: "password " not in config or "service password-encryption" in config,
    },
    "ssh_enabled": {
        "description": "SSH v2 enabled",
        "severity": "HIGH",
        "check": lambda config: "ip ssh version 2" in config,
    },
    "ntp_configured": {
        "description": "NTP configured",
        "severity": "MEDIUM",
        "check": lambda config: "ntp server" in config,
    },
    "logging_configured": {
        "description": "Syslog configured",
        "severity": "HIGH",
        "check": lambda config: "logging host" in config or "logging server" in config,
    },
    "banner_configured": {
        "description": "Login banner configured",
        "severity": "LOW",
        "check": lambda config: "banner" in config,
    },
    "aaa_configured": {
        "description": "AAA authentication configured",
        "severity": "HIGH",
        "check": lambda config: "aaa authentication" in config,
    },
}


def run_compliance(task):
    result = task.run(
        task=netmiko_send_command,
        command_string="show running-config",
    )
    return result.result


def main():
    nr = InitNornir(config_file="config.yml")

    table = Table(title="PCI-DSS Compliance Report")
    table.add_column("Device", style="cyan")
    table.add_column("Check", style="white")
    table.add_column("Severity", style="yellow")
    table.add_column("Status", style="green")

    results = nr.run(task=run_compliance)

    for host, result in results.items():
        if result.failed:
            table.add_row(host, "ERROR", "", f"[red]{result.exception}[/red]")
            continue

        config = result[0].result
        for check_name, check_info in COMPLIANCE_CHECKS.items():
            passed = check_info["check"](config)
            status = "[green]PASS[/green]" if passed else "[red]FAIL[/red]"
            table.add_row(
                host,
                check_info["description"],
                check_info["severity"],
                status,
            )

    console.print(table)


if __name__ == "__main__":
    main()
