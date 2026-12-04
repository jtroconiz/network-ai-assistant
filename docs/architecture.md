# Architecture

## Overview

`network-ai-lab` is a local, air-gapped network engineering toolkit:

- **Ollama** for on-prem LLM inference
- **LangChain** ReAct agent for tool orchestration
- **MCP** server exposing network operations as tools
- **Streamlit** UI for chat, status, tools, and diagrams
- **Drawbridge** local topology editor (optional container)
- **Containerlab** Arista cEOS spine-leaf lab for hands-on automation

## Component diagram

See [diagrams/l1_context.mmd](diagrams/l1_context.mmd) (paste into [Mermaid Live](https://mermaid.live)).

Additional views:

- [diagrams/l1_dataflow.mmd](diagrams/l1_dataflow.mmd) — what data moves where
- [diagrams/l1_runtime_ports.mmd](diagrams/l1_runtime_ports.mmd) — host ports and endpoints

## Layers

| Service (container) | Port | Responsibility |
|---------------------|------|----------------|
| `nal-streamlit` | 8501 | UI (Streamlit) |
| `nal-api` | 9000 | FastAPI — D2 diagrams, agent proxy, Q&A history |
| `nal-agent` | 8100 | ReAct agent (LangChain) |
| `nal-ollama` | 11434 | LLM inference |
| `nal-mcp` | 5000 | Network tools (SSH to lab) |
| `nal-webui` | 8081 | Optional Ollama chat UI |
| `nal-drawbridge` | 8571 | Optional topology editor |
| Containerlab | — | cEOS spine-leaf lab |

## Inventory profiles (design-time data)

Static topology is stored in JSON under `topology/profiles/`:

| Profile | File | Devices |
|---------|------|---------|
| `enterprise` | `enterprise.json` | 12-device enterprise demo |
| `lab` | `lab.json` | cEOS spine-leaf (`spine1`–`leaf2`) |

Set `TOPOLOGY_PROFILE=enterprise|lab` in `.env`. Network Status, Enterprise demo, and Topology D2 read that profile. MCP SSH tools always target the **lab** devices; MCP metadata is loaded from `lab.json`.

Loader: [topology/inventory_loader.py](../topology/inventory_loader.py).

## Data sources by page

| Page | Profile | Live MCP | Notes |
|------|---------|----------|-------|
| Chat, MCP tools on | — | Yes | Preset questions and free text. SSH to lab devices |
| Chat, MCP tools off | — | No | Local model (`qwen3:0.6b`, `qwen3.5:4b`, `gemma3:4b`) or OpenAI |
| Chat, Enterprise demo | enterprise or lab | No | Sample inventory sent to the selected model |
| Network Status | enterprise or lab | No | Device tables from inventory; metrics/syslog simulated |
| Network Tools | — | No | Reference, config helpers, and local-model reviews. Not live SSH |
| Cloud / Incidents | — | No | Mock inventories |
| Drawbridge | lab, when drawing the live lab | Yes, for live status | Editor opens in its own tab |
| Topology D2 (older) | enterprise or lab | No | Inventory → D2 SVG. Kept to compare with Drawbridge |
| Solution Diagram | — | No | Mermaid diagrams of this app |

SQLite (`questions.db`) stores chat Q&A history only — not topology.

## Roadmap

**Phase 2 (out of scope v1):**

- SQLite/Postgres inventory DB
- Live dashboard polling from MCP
- D2 live overlay (BGP state on links)
- NetBox / logs MCP servers
- RAG over documentation
- Production auth and secrets management
