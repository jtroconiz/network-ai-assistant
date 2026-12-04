# network-ai-lab

Local, air-gapped **network AI toolkit** for engineers: Ollama LLM + LangChain agents + MCP tools + Containerlab cEOS lab + Streamlit UI.

Built as a practical synthesis of automation and AI training — see [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md).

## Features

- **Chat** with a local model (`qwen3:0.6b`, `qwen3.5:4b`, or `gemma3:4b`), or OpenAI with an API key and a chosen model
- Optional **MCP tools** so the agent can query the live cEOS lab (BGP, uptime, logs, interfaces)
- Ready-made lab questions in Chat, plus an **Enterprise demo** that analyzes sample inventory
- **Drawbridge** for drawing a topology (current diagram tool). **Topology D2** stays as the older view, for comparison
- Network tools for show commands, config generate/review/diff, subnets, and ACLs
- Arista cEOS spine-leaf lab (Containerlab)
- Optional Open WebUI for direct Ollama chat

## Architecture

```mermaid
flowchart LR
  Streamlit[Streamlit:8501] --> API[FastAPI_api:9000]
  API --> Agent[Agent:8100]
  Agent --> Ollama[Ollama:11434]
  Agent --> MCP[MCP:5000]
  MCP --> Lab[cEOS_Lab]
  Streamlit --> Drawbridge[Drawbridge:8571]
```

Full diagram: [docs/architecture.md](docs/architecture.md)

## Start / stop

**Prerequisites:** WSL2 (Ubuntu), **native Docker inside WSL**, Containerlab, cEOS image.  
Run everything from **WSL** with **Docker Desktop closed** — Containerlab can only wire the cEOS
links on the native WSL daemon. See [docs/troubleshooting.md](docs/troubleshooting.md).

### First time — start everything (all in WSL)

```bash
cd /path/to/network-ai-lab  # replace with your project directory
cp .env.example .env          # first setup only, see docs/lab.md for local credentials and configs
docker compose up -d --build

docker exec nal-ollama ollama pull qwen3:0.6b
docker exec nal-ollama ollama pull qwen3.5:4b
docker exec nal-ollama ollama pull gemma3:4b
cp ollama/Modelfile.arista ollama/data/Modelfile.arista
docker exec nal-ollama ollama create arista-specialist -f /root/.ollama/Modelfile.arista

cd lab/containerlab && sudo containerlab deploy -t topology-ceos.yml && cd ../..
docker network connect clab-network-ai-lab-mgmt nal-mcp

# optional diagram editor (image is not on Docker Hub)
docker load -i ./drawbridge-1.8.0-image-amd64.tar.gz
docker compose --profile drawbridge up -d drawbridge
```

Open **http://localhost:8501**

### Daily start (WSL)

```bash
docker compose up -d
docker compose --profile drawbridge up -d drawbridge   # only if the image was loaded
docker network connect clab-network-ai-lab-mgmt nal-mcp
```

### Stop everything (WSL)

```bash
docker compose down
# optional — tear down cEOS lab
cd lab/containerlab && sudo containerlab destroy -t topology-ceos.yml --cleanup
```

See [docs/operations.md](docs/operations.md) · [docs/getting-started.md](docs/getting-started.md)

## Which doc to read

| Goal | Document |
|------|----------|
| First-time setup (WSL + Docker) | [docs/getting-started.md](docs/getting-started.md) |
| Day-2 operations and MCP tools | [docs/operations.md](docs/operations.md) |
| Lab topology and SSH | [docs/lab.md](docs/lab.md) · [lab/docs/lab_diagram.md](lab/docs/lab_diagram.md) |

## Documentation

| Doc | Description |
|-----|-------------|
| [getting-started.md](docs/getting-started.md) | Full setup (WSL vs PowerShell) |
| [lab.md](docs/lab.md) | Containerlab deploy and SSH |
| [lab_diagram.md](lab/docs/lab_diagram.md) | Spine-leaf lab diagram |
| [operations.md](docs/operations.md) | Start/stop stack, services, MCP tools |
| [troubleshooting.md](docs/troubleshooting.md) | Dual Docker, missing pages, SSH |
| [demo.md](docs/demo.md) | Demo script and Chat presets |
| [architecture.md](docs/architecture.md) | System design and data profiles |

## Streamlit pages

Menu order:

| Page | What it does |
|------|----------------|
| Main | What each page is for. Drawbridge is current; Topology D2 is kept to compare |
| Network Status | Inventory and routing from the selected profile. Metrics, syslog, and firewall sessions are simulated |
| Network Tools | Show commands, config generate / review / diff, subnet calculator, ACL builder, automation scripts |
| Cloud | Azure-style mock inventory (VMs, NICs, NSGs) |
| Incidents | Mock service-desk tickets |
| Chat | Local model or OpenAI. MCP tools on or off. Enterprise demo. Preset lab questions |
| Drawbridge | Draw a topology. Describe it, or load the live lab, then open the editor |
| Topology D2 (older) | Inventory map rendered with D2. Kept so you can compare it with Drawbridge |
| Solution Diagram | How this app fits together: services, data flow, and ports |

## Hardware

| | Minimum | Recommended |
|---|---------|-------------|
| RAM | 16 GB | 32 GB |
| GPU | — | NVIDIA 6+ GB VRAM |
| Disk | 20 GB | 50+ GB |

## Acknowledgments

This project would not be possible without **Eric Chou**, **William Collins**, **John Capobianco**, and **Scott**.  
Full credits: [ACKNOWLEDGMENTS.md](ACKNOWLEDGMENTS.md)
