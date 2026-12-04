# Getting Started


## Prerequisites

| Requirement | Notes |
|-------------|-------|
| Windows 11 + WSL2 (Ubuntu) | For Containerlab |
| Native Docker inside WSL | **Only** Docker daemon — Docker Desktop **closed** |
| Containerlab | Installed in WSL |
| Arista cEOS image | `ceos:4.35.1F` imported into the native WSL Docker. Advisory 0135 includes this version; 4.35.3F is the first fix on that train. |
| NVIDIA GPU (optional) | Recommended for Ollama inference |
| 16+ GB RAM | 32 GB recommended |

> Run everything from **WSL**. Containerlab can only wire the cEOS fabric links on the native WSL
> Docker daemon; if Docker Desktop is running it hijacks the socket and the lab nodes never boot.

### One-time: make WSL use native Docker

Close Docker Desktop, then in WSL:

```bash
sudo systemctl enable --now docker.socket docker.service
docker info --format '{{.OperatingSystem}}'   # must show: Ubuntu 24.04 ...  (NOT "Docker Desktop")
```

If it still shows `Docker Desktop`, disable its WSL integration (Settings → Resources → WSL
Integration) or fully quit it, then restart `docker.socket docker.service`.

## Quick start (first time — all in WSL)

Full start/stop reference: [operations.md](operations.md#start-everything).

### 1. Start the AI stack + specialist models

```bash
cd /path/to/network-ai-lab  # replace with your project directory
cp .env.example .env          # first setup only, see lab.md for local credentials and configs
docker compose up -d --build

docker exec nal-ollama ollama pull qwen3:0.6b
docker exec nal-ollama ollama pull qwen3.5:4b
docker exec nal-ollama ollama pull gemma3:4b
cp ollama/Modelfile.arista ollama/data/Modelfile.arista
docker exec nal-ollama ollama create arista-specialist -f /root/.ollama/Modelfile.arista
docker exec nal-ollama ollama list
```

Chat → **Local** lists `qwen3:0.6b`, `qwen3.5:4b`, `gemma3:4b`, and `arista-specialist`. The MCP agent uses `OLLAMA_MODEL` in `.env`. Set it to `arista-specialist` for the cEOS lab. Chat → **OpenAI** uses a browser-session API key and a selected model, for example `gpt-4o-mini`.

### 2. Deploy the lab

```bash
cd lab/containerlab
sudo containerlab deploy -t topology-ceos.yml
```

### 3. Connect MCP to the lab network

```bash
docker network connect clab-network-ai-lab-mgmt nal-mcp
```

Repeat step 3 after every `docker compose up` that recreates `nal-mcp`.

### 4. Drawbridge (optional)

Download `drawbridge-1.8.0-image-amd64.tar.gz` from https://drawbridge.fortiknight.com/download/ into the project root. The image is not on Docker Hub.

```bash
docker load -i ./drawbridge-1.8.0-image-amd64.tar.gz
docker compose --profile drawbridge up -d drawbridge
```

Open http://127.0.0.1:8571, or in Streamlit use **Drawbridge → Draw → Open in the editor**.

## Daily start (WSL)

```bash
cd /path/to/network-ai-lab  # replace with your project directory
docker compose up -d
docker compose --profile drawbridge up -d drawbridge   # only if the image was loaded
docker network connect clab-network-ai-lab-mgmt nal-mcp
```

No need to rebuild the specialist models unless you changed `ollama/Modelfile*`.

## Stop everything (WSL)

```bash
cd /path/to/network-ai-lab  # replace with your project directory
docker compose down

# optional, frees cEOS resources
cd lab/containerlab
sudo containerlab destroy -t topology-ceos.yml --cleanup
```

Ollama model files in `ollama/data/` survive `docker compose down`.

## Access URLs

| Service | URL |
|---------|-----|
| Streamlit | http://localhost:8501 |
| Open WebUI | http://localhost:8081 |
| API (FastAPI) | http://localhost:9000/docs |
| MCP health | http://localhost:5000/health |
| Drawbridge (optional) | http://127.0.0.1:8571 |

## Verify (WSL)

```bash
docker ps --format "table {{.Names}}\t{{.Status}}"
docker exec nal-mcp ping -c 2 172.20.30.11
curl -s http://localhost:5000/health
```

## Next steps

- [lab.md](lab.md) — lab details and SSH
- [demo.md](demo.md) — guided demo script
- [troubleshooting.md](troubleshooting.md) — common issues
