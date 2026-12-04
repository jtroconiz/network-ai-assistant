# Troubleshooting

## Lab nodes won't boot / MCP can't SSH (most common)

**Symptom:** `containerlab deploy` logs `failed to Statfs "/proc/<pid>/ns/net": no such file or directory`;
nodes reply to ping but SSH (port 22) is refused; inside a node only `eth0`/`lo` exist (no `eth1/2/3`).

**Cause:** **Docker Desktop is running** and hijacks the Docker socket in WSL. Containerlab (running in
Ubuntu) can't reach the containers' network namespaces, so the fabric links are never wired. The cEOS
nodes then sit in `if-wait.sh` waiting for `eth1/2/3` and EOS never boots → no SSH.

**Fix:**

1. Close Docker Desktop completely — GUI **and** the `com.docker.backend` process — then:

```powershell
# [PowerShell]
Get-Process "Docker Desktop","com.docker.backend","com.docker.build" -ErrorAction SilentlyContinue | Stop-Process -Force
wsl --terminate docker-desktop
```

2. Make WSL use native Docker:

```bash
# [WSL]
sudo systemctl restart docker.socket docker.service
docker info --format '{{.OperatingSystem}}'   # must show: Ubuntu 24.04 ...  (NOT "Docker Desktop")
```

3. Redeploy the lab and reconnect MCP (from WSL):

```bash
cd lab/containerlab && sudo containerlab deploy -t topology-ceos.yml --reconfigure
docker network connect clab-network-ai-lab-mgmt nal-mcp
```

4. Confirm the fabric links wired:

```bash
docker exec clab-network-ai-lab-spine1 ls /sys/class/net/   # should list eth0 eth1 eth2 eth3 ...
```

> **Why:** Containerlab can only wire cEOS links on the **native** WSL Docker daemon. Keep Docker
> Desktop closed and run the whole stack from WSL.

## MCP cannot SSH to spine1

1. Lab deployed? `docker ps --filter name=clab-network-ai-lab`
2. MCP on lab network? `docker network connect clab-network-ai-lab-mgmt nal-mcp`
3. Test from MCP: `docker exec nal-mcp ping -c 2 172.20.30.11`
4. Credentials in `.env` match the lab: `DEVICE_USERNAME` and `DEVICE_PASSWORD`
5. `LAB_TYPE=ceos` in `.env`
6. If ping fails or SSH is refused, see the section above (Docker Desktop conflict)

## `clab-network-ai-lab-mgmt not found`

Deploy Containerlab first (from WSL, in `lab/containerlab/`).

## Missing Streamlit pages / `/diagrams/*` returns 404

**Cause:** two Docker daemons publishing the same ports — Docker Desktop + native WSL Docker — so the
browser hits a stale stack on `localhost`.

**Fix:** run on a single daemon (native WSL Docker, Docker Desktop closed). Bring the stack fully down
and up again from WSL, then hard-refresh the browser (Ctrl+F5) on http://localhost:8501.

```powershell
# [PowerShell] detect duplicate publishers
netstat -ano | findstr ":8501"
```

## Ollama model not found

```bash
docker exec nal-ollama ollama pull qwen3:0.6b
docker exec nal-ollama ollama pull qwen3.5:4b
docker exec nal-ollama ollama pull gemma3:4b
cp ollama/Modelfile.arista ollama/data/Modelfile.arista
docker exec nal-ollama ollama create arista-specialist -f /root/.ollama/Modelfile.arista
docker exec nal-ollama ollama list
```

Ensure `OLLAMA_MODEL` in `.env` matches a name from `ollama list`. Chat's local list is `qwen3:0.6b`, `qwen3.5:4b`, and `gemma3:4b`.

If `/api/generate` returns 500 and the Ollama log says `unknown model architecture: 'qwen35'`, the `ollama/ollama` image is too old for `qwen3.5:4b`:

```bash
docker compose pull ollama
docker compose up -d --force-recreate ollama
```

Until that image can load `qwen35`, use `qwen3:0.6b` or `gemma3:4b` in Chat.

## Drawbridge will not start

`docker compose --profile drawbridge up` tries to pull `drawbridge:1.8.0-amd64` when the image is not loaded locally. That repository is not public.

```bash
docker load -i ./drawbridge-1.8.0-image-amd64.tar.gz
docker image ls | grep drawbridge
docker compose --profile drawbridge up -d drawbridge
```

The loaded tag must be `drawbridge:1.8.0-amd64` (or match `DRAWBRIDGE_IMAGE` in `.env`).

Streamlit does not embed the editor. Use **Open in the editor**, or open http://127.0.0.1:8571 directly.

## GPU / thermal shutdown

Ollama is configured with reduced keep-alive and single parallel request. For more aggressive limits, see `docker-compose.yml` `ollama` environment block.
