"""
MPLS audit - check LDP neighbors, VRFs, and label distribution
across all MPLS-enabled routers.

Usage:
    python tasks/mpls_audit.py
"""

from nornir import InitNornir
from nornir_netmiko.tasks import netmiko_send_command
from rich.console import Console
from rich.table import Table


console = Console()

MPLS_COMMANDS = {
    "cisco_ios": {
        "ldp_neighbors": "show mpls ldp neighbor",
        "vrf": "show ip vrf",
        "interfaces": "show mpls interfaces",
        "forwarding": "show mpls forwarding-table",
    },
    "cisco_xe": {
        "ldp_neighbors": "show mpls ldp neighbor",
        "vrf": "show ip vrf",
        "interfaces": "show mpls interfaces",
        "forwarding": "show mpls forwarding-table",
    },
    "cisco_nxos": {
        "ldp_neighbors": "show mpls ldp neighbor",
        "vrf": "show vrf",
        "interfaces": "show mpls interfaces",
        "forwarding": "show mpls forwarding-table",
    },
}


def mpls_audit(task):
    device_type = task.host.connection_options.get("netmiko", {}).extras.get("device_type", "cisco_ios")
    commands = MPLS_COMMANDS.get(device_type, MPLS_COMMANDS["cisco_ios"])

    results = {}
    for check_name, command in commands.items():
        result = task.run(
            task=netmiko_send_command,
            command_string=command,
        )
        results[check_name] = result.result

    return results


def main():
    nr = InitNornir(config_file="config.yml")
    routers = nr.filter(lambda h: h.platform in ["ios", "nxos_ssh"])

    results = routers.run(task=mpls_audit)

    for host, result in results.items():
        console.print(f"\n[cyan bold]{'='*60}[/cyan bold]")
        console.print(f"[cyan bold]Device: {host}[/cyan bold]")
        console.print(f"[cyan bold]{'='*60}[/cyan bold]")

        if result.failed:
            console.print(f"[red]ERROR: {result.exception}[/red]")
            continue

        data = result[0].result
        for check, output in data.items():
            console.print(f"\n[yellow]--- {check} ---[/yellow]")
            console.print(output if output.strip() else "[dim]No output[/dim]")


if __name__ == "__main__":
    main()
