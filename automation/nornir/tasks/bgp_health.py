"""
Check BGP neighbor health across all routers using Nornir + NAPALM.

Usage:
    python tasks/bgp_health.py
"""

from nornir import InitNornir
from nornir_napalm.plugins.tasks import napalm_get
from rich.console import Console
from rich.table import Table


console = Console()


def check_bgp(task):
    result = task.run(task=napalm_get, getters=["bgp_neighbors"])
    return result.result["bgp_neighbors"]


def main():
    nr = InitNornir(config_file="config.yml")
    # Filter only devices in groups that support NAPALM BGP
    routers = nr.filter(lambda h: h.platform in ["ios", "eos", "nxos_ssh"])

    table = Table(title="BGP Neighbor Status")
    table.add_column("Device", style="cyan")
    table.add_column("Peer", style="white")
    table.add_column("Remote AS", style="yellow")
    table.add_column("State", style="green")
    table.add_column("Prefixes Rx", style="blue")

    results = routers.run(task=check_bgp)

    for host, result in results.items():
        if result.failed:
            table.add_row(host, "ERROR", "", str(result.exception), "")
            continue

        bgp_data = result[0].result
        for vrf, peers in bgp_data.items():
            for peer_ip, peer_info in peers["peers"].items():
                table.add_row(
                    host,
                    peer_ip,
                    str(peer_info.get("remote_as", "N/A")),
                    "UP" if peer_info.get("is_up") else "DOWN",
                    str(peer_info.get("address_family", {}).get("ipv4", {}).get("received_prefixes", "N/A")),
                )

    console.print(table)


if __name__ == "__main__":
    main()
