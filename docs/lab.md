# Containerlab Network

## Topology

Four Arista cEOS devices in a spine-leaf BGP lab. Management network `172.20.30.0/24`.

| Device | Mgmt IP | ASN |
|--------|---------|-----|
| spine1 | 172.20.30.11 | 65001 |
| spine2 | 172.20.30.12 | 65002 |
| leaf1 | 172.20.30.21 | 65011 |
| leaf2 | 172.20.30.22 | 65012 |

Diagram: [lab/docs/lab_diagram.md](../lab/docs/lab_diagram.md)

## Private setup before first deployment

1. Copy each of the four files in `lab/containerlab/configs-ceos/` ending in `.cfg.example` to its matching `.cfg` file. Keep existing local files if present.
2. In each local config, replace the account comment with a cEOS username command using a locally generated password hash. Choose a unique lab password. Check any existing configs for old defaults.
3. Set the matching `DEVICE_USERNAME` and `DEVICE_PASSWORD` in the local `.env`. Changing this file alone does not update device accounts.
4. For standalone Ansible, export those two variables in the shell and verify the device SSH host keys before trusting them. For Nornir, copy `automation/nornir/inventory/defaults.yml.example` to `defaults.yml` in the same folder and enter the lab credentials there.

Restrict access to these local files. Keep actual inventories, tickets and backups separate from the demo files. Git ignores new paths until explicitly allowed in `.gitignore`. Check changes to allowed files before staging. Compose binds host ports to loopback when containers are created.

## Deploy / destroy

Part of the full stack lifecycle — see [operations.md](operations.md#start-everything).
Run from **WSL** on the native Docker daemon (Docker Desktop closed).

```bash
cd lab/containerlab
sudo containerlab deploy -t topology-ceos.yml
sudo containerlab destroy -t topology-ceos.yml --cleanup
```

After deploy, connect MCP: `docker network connect clab-network-ai-lab-mgmt nal-mcp`

Chat preset questions (Is it up?, Uptime, BGP neighbors, Latest logs, Interfaces down) SSH to these four devices through that connection.

## Bridge MCP to lab

Required for SSH from MCP tools (WSL):

```bash
docker network connect clab-network-ai-lab-mgmt nal-mcp
```

## Important: ping from the host vs from MCP

- `ping 172.20.30.11` from the **WSL host** usually **fails** — the host is not on the Docker lab network.
- `docker exec nal-mcp ping 172.20.30.11` **works** when the bridge is connected.

## Device CLI (WSL)

```bash
docker exec -it clab-network-ai-lab-spine1 Cli
```

Use the credentials configured locally on the devices.

## Import cEOS image (one time)

```bash
docker import cEOS-lab-4.35.1F.tar ceos:4.35.1F
```

The topology uses `ceos:4.35.1F`. Arista advisory 0135 includes that version. The first fixed release on the same train is 4.35.3F. Keep 4.35.1F until a newer image is imported locally. A maintained image should also be checked against the other advisories that apply to this lab. Do not download the image from Docker Hub.
