# Lab Network Diagram

## Spine-Leaf Topology

```
          AS 65001              AS 65002
        ┌──────────┐          ┌──────────┐
        │  spine1   │──eth3────│  spine2   │
        │ 10.255.0.1│          │ 10.255.0.2│
        └──┬────┬───┘          └───┬────┬──┘
      eth1 │    │ eth2        eth1 │    │ eth2
           │    │                  │    │
     10.0.1│    │10.0.2      10.0.3│    │10.0.4
      .0/.1│    │.0/.1        .0/.1│    │.0/.1
           │    │                  │    │
      eth1 │    │ eth1        eth2 │    │ eth2
        ┌──┴────┴───┐          ┌───┴────┴──┐
        │   leaf1   │──eth3────│   leaf2   │
        │ 10.255.1.1│          │ 10.255.1.2│
        │  AS 65011 │          │  AS 65012 │
        └───────────┘          └───────────┘
```

## Management (Containerlab)

| Device | Mgmt IP | Role |
|--------|---------|------|
| spine1 | 172.20.30.11 | Spine |
| spine2 | 172.20.30.12 | Spine |
| leaf1 | 172.20.30.21 | Leaf |
| leaf2 | 172.20.30.22 | Leaf |

See [docs/lab.md](../../docs/lab.md) for deploy steps. Chat preset questions (Is it up?, Uptime, BGP neighbors, Latest logs, Interfaces down) query these four devices.
