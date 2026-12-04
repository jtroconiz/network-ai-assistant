# Demo Script

Use **Streamlit → Chat** with **Use MCP tools** checked, or the preset buttons (they turn MCP on). Cursor can use MCP SSE at `http://127.0.0.1:5000/sse`.

Prerequisites: lab deployed, MCP connected to `clab-network-ai-lab-mgmt`.

Preset buttons, with **Device** set to All or one node:

- Is it up?
- Uptime
- BGP neighbors
- Latest logs
- Interfaces down

1. "Run a health check on all devices"
2. "Show me BGP neighbors on spine1"
3. "Run 'show ip route' on leaf1"
4. "Shutdown Ethernet1 on spine1"
5. "Check BGP on leaf1 - what changed?"
6. "Run a health check - any issues?"
7. "Bring up Ethernet1 on spine1"
8. "Verify BGP on leaf1 is back to normal"
9. "Generate a BGP config for Cisco with ASN 65100 and neighbor 10.0.0.1"
10. "Explain this config: router bgp 65001, neighbor 10.0.1.1 remote-as 65011"

## Streamlit pages to explore

| Page | Purpose |
|------|---------|
| Chat | Local model or OpenAI. MCP tools on or off. Enterprise demo. Preset lab questions |
| Network Tools | Show commands, config helpers, subnet and ACL builders |
| Network Status | Inventory plus simulated telemetry |
| Drawbridge | Current topology drawing. Open the editor in its own tab |
| Topology D2 (older) | Inventory → D2 SVG, kept to compare with Drawbridge |
| Solution Diagram | Mermaid view of this app |
