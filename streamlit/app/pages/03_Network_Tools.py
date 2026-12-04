import json
import os

import requests
import streamlit as st
from components.branding import PAGE_ICON, render_sidebar_branding
from components.styles import apply_professional_styles

st.set_page_config(page_title="Network Tools - network-ai-lab", page_icon=PAGE_ICON, layout="wide")
apply_professional_styles()
st.title("Network Tools")
st.markdown(
    '<div class="nal-card"><span class="nal-muted">'
    "Operational toolkit for day-to-day networking tasks. "
    "This view is intentionally streamlined for production use."
    "</span></div>",
    unsafe_allow_html=True,
)

OLLAMA_URL = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
DEFAULT_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")


@st.cache_data(ttl=30)
def _ollama_models() -> list[str]:
    try:
        r = requests.get(f"{OLLAMA_URL}/api/tags", timeout=5)
        if r.status_code == 200:
            return [m["name"].removesuffix(":latest") for m in r.json().get("models", [])]
    except Exception:
        pass
    return []


models = _ollama_models()
if models:
    default_idx = models.index(DEFAULT_MODEL) if DEFAULT_MODEL in models else 0
    SELECTED_MODEL = st.selectbox("Model for AI actions", models, index=default_idx)
else:
    st.warning("No Ollama models found in local server; using default from env.")
    SELECTED_MODEL = DEFAULT_MODEL

tool_tab = st.tabs([
    "Config Analyzer",
    "Config Generator",
    "Show Commands",
    "Config Diff",
    "Subnet Calculator",
    "ACL Builder",
    "Automation Scripts",
])


# =============================================================================
# TAB 1: Show Commands
# =============================================================================
with tool_tab[2]:
    st.header("Show Command Reference")
    st.markdown("Quick reference for common show commands across vendors.")

    vendor = st.selectbox("Vendor", ["Cisco IOS/IOS-XE", "Cisco NX-OS", "Arista EOS", "Palo Alto PAN-OS", "Checkpoint Gaia"])

    SHOW_COMMANDS = {
        "Cisco IOS/IOS-XE": {
            "General": [
                ("show version", "OS version, uptime, hardware"),
                ("show running-config", "Full running configuration"),
                ("show startup-config", "Saved configuration"),
                ("show inventory", "Hardware inventory (SN, PID)"),
                ("show processes cpu sorted", "CPU utilization"),
                ("show memory statistics", "Memory usage"),
            ],
            "Interfaces": [
                ("show ip interface brief", "Interface IP and status summary"),
                ("show interfaces", "Detailed interface stats"),
                ("show interfaces counters errors", "Interface error counters"),
                ("show cdp neighbors", "Connected Cisco neighbors"),
                ("show lldp neighbors", "Connected LLDP neighbors"),
            ],
            "Routing - BGP": [
                ("show ip bgp summary", "BGP neighbor summary"),
                ("show ip bgp", "Full BGP table"),
                ("show ip bgp neighbors {IP}", "Detailed BGP neighbor info"),
                ("show ip bgp neighbors {IP} advertised-routes", "Routes advertised to peer"),
                ("show ip bgp neighbors {IP} received-routes", "Routes received from peer"),
            ],
            "Routing - OSPF": [
                ("show ip ospf neighbor", "OSPF neighbor table"),
                ("show ip ospf interface brief", "OSPF-enabled interfaces"),
                ("show ip ospf database", "OSPF LSDB summary"),
                ("show ip route ospf", "OSPF routes in routing table"),
            ],
            "Routing - EIGRP": [
                ("show ip eigrp neighbors", "EIGRP neighbor table"),
                ("show ip eigrp topology", "EIGRP topology table"),
                ("show ip eigrp interfaces", "EIGRP-enabled interfaces"),
                ("show ip route eigrp", "EIGRP routes in routing table"),
                ("show ip eigrp traffic", "EIGRP packet counters"),
            ],
            "MPLS": [
                ("show mpls interfaces", "MPLS-enabled interfaces"),
                ("show mpls ldp neighbor", "LDP neighbor table"),
                ("show mpls forwarding-table", "MPLS label forwarding table"),
                ("show ip vrf", "VRF list"),
                ("show ip bgp vpnv4 all summary", "VPNv4 BGP summary"),
            ],
            "Security": [
                ("show ip access-lists", "All ACLs"),
                ("show ip ssh", "SSH version and status"),
                ("show users", "Logged-in users"),
                ("show logging", "Syslog buffer"),
                ("show aaa sessions", "AAA active sessions"),
            ],
        },
        "Cisco NX-OS": {
            "General": [
                ("show version", "OS version, uptime, hardware"),
                ("show running-config", "Full running configuration"),
                ("show inventory", "Hardware inventory"),
                ("show system resources", "CPU and memory usage"),
                ("show module", "Module/linecard status"),
            ],
            "Interfaces": [
                ("show interface brief", "Interface status summary"),
                ("show interface", "Detailed interface stats"),
                ("show interface counters errors", "Error counters"),
                ("show cdp neighbors", "CDP neighbors"),
                ("show vpc brief", "vPC status"),
            ],
            "Routing - BGP": [
                ("show ip bgp summary", "BGP neighbor summary"),
                ("show ip bgp", "Full BGP table"),
                ("show ip bgp neighbors {IP}", "BGP neighbor detail"),
            ],
            "VxLAN / EVPN": [
                ("show nve peers", "NVE/VxLAN peers"),
                ("show nve vni", "VNI table"),
                ("show bgp l2vpn evpn summary", "EVPN BGP summary"),
                ("show vxlan interface", "VxLAN interface status"),
            ],
        },
        "Arista EOS": {
            "General": [
                ("show version", "OS version, uptime, hardware"),
                ("show running-config", "Full running configuration"),
                ("show inventory", "Hardware inventory"),
            ],
            "Interfaces": [
                ("show interfaces status", "Interface status summary"),
                ("show interfaces counters errors", "Error counters"),
                ("show lldp neighbors", "LLDP neighbors"),
            ],
            "Routing - BGP": [
                ("show ip bgp summary", "BGP neighbor summary"),
                ("show ip bgp", "Full BGP table"),
                ("show ip route bgp", "BGP routes"),
            ],
            "Routing - OSPF": [
                ("show ip ospf neighbor", "OSPF neighbors"),
                ("show ip ospf database", "OSPF LSDB"),
            ],
        },
        "Palo Alto PAN-OS": {
            "System": [
                ("show system info", "Hostname, model, PAN-OS version, uptime"),
                ("show system resources", "CPU and memory"),
                ("show high-availability state", "HA status"),
                ("show system disk-space", "Disk usage"),
            ],
            "Network": [
                ("show interface all", "All interfaces status"),
                ("show interface ethernet1/1", "Specific interface detail"),
                ("show routing route", "Routing table"),
                ("show routing protocol bgp summary", "BGP summary"),
                ("show arp all", "ARP table"),
            ],
            "Security": [
                ("show session all", "All active sessions"),
                ("show session all filter destination {IP}", "Sessions to specific IP"),
                ("show running security-policy", "Security policy rules"),
                ("show running nat-policy", "NAT rules"),
                ("show threat-log", "Threat log entries"),
                ("show url-log", "URL filtering log"),
            ],
            "VPN": [
                ("show vpn ipsec-sa", "IPSec SA status"),
                ("show vpn ike-sa", "IKE SA status"),
                ("show global-protect-gateway current-user", "GP connected users"),
            ],
        },
        "Checkpoint Gaia": {
            "System": [
                ("cpstat os -f multi_cpu", "CPU usage per core"),
                ("cpstat os -f memory", "Memory usage"),
                ("fw stat", "Firewall module status"),
                ("cphaprob stat", "ClusterXL HA status"),
            ],
            "Network": [
                ("show interfaces all", "All interface status"),
                ("show route", "Routing table"),
                ("show arp dynamic all", "ARP table"),
                ("show bgp summary", "BGP summary (if configured)"),
            ],
            "Security": [
                ("fw tab -t connections -s", "Active connections count"),
                ("fw tab -t connections", "Connection table"),
                ("show access-rulebase", "Security policy rules"),
                ("cpstat fw -f all", "Firewall statistics"),
                ("show logs", "Recent log entries"),
            ],
            "VPN": [
                ("vpn tu", "VPN tunnel utility"),
                ("cpstat vpn", "VPN statistics"),
                ("show vpn tunnels", "Active VPN tunnels"),
            ],
        },
    }

    commands = SHOW_COMMANDS.get(vendor, {})

    search = st.text_input("Search commands", placeholder="e.g., bgp, interface, neighbor...")

    for category, cmds in commands.items():
        filtered = cmds
        if search:
            filtered = [(cmd, desc) for cmd, desc in cmds if search.lower() in cmd.lower() or search.lower() in desc.lower()]

        if filtered:
            st.subheader(category)
            for cmd, desc in filtered:
                col1, col2 = st.columns([3, 2])
                col1.code(cmd, language="text")
                col2.markdown(f"*{desc}*")


# =============================================================================
# TAB 2: Config Generator
# =============================================================================
with tool_tab[1]:
    st.header("Config Generator")
    st.markdown("Generate device configurations using AI. Describe what you need.")

    config_vendor = st.selectbox("Target platform", [
        "Cisco IOS/IOS-XE", "Cisco NX-OS", "Arista EOS",
        "Palo Alto PAN-OS (set commands)", "Checkpoint Gaia",
    ], key="config_vendor")

    config_type = st.selectbox("Configuration type", [
        "BGP Peering", "OSPF Area", "EIGRP Configuration",
        "MPLS LDP + VRF", "VxLAN EVPN", "ACL / Firewall Rule",
        "Interface Configuration", "NAT Rule", "IPSec VPN",
        "NTP + Syslog + SNMP", "AAA + TACACS/RADIUS",
        "Custom (describe below)",
    ], key="config_type")

    config_description = st.text_area(
        "Describe the configuration you need:",
        height=120,
        placeholder="e.g., Configure eBGP peering with ISP on interface Gi0/0/0.\n"
                    "Local AS: 65100, Remote AS: 65001, Neighbor IP: 203.0.113.1\n"
                    "Advertise 10.0.0.0/8 with route-map.",
    )

    col1, col2 = st.columns(2)
    include_comments = col1.checkbox("Include comments", value=True)
    include_verification = col2.checkbox("Include verification commands", value=True)

    if st.button("Generate Config", type="primary", key="gen_config"):
        if not config_description.strip():
            st.warning("Describe what you need.")
        else:
            prompt = f"""Generate a {config_vendor} configuration for: {config_type}

Requirements:
{config_description}

{"Include inline comments explaining each section." if include_comments else "No comments needed."}
{"After the configuration, provide a list of verification commands to confirm it works." if include_verification else ""}

Output ONLY the configuration (and verification commands if requested). No explanations before or after.
Use proper indentation for the platform.
"""
            st.subheader("Generated Configuration")
            placeholder = st.empty()
            full_response = ""

            try:
                resp = requests.post(
                    f"{OLLAMA_URL}/api/generate",
                    json={"model": SELECTED_MODEL, "prompt": prompt, "stream": True, "options": {"temperature": 0.1, "num_predict": 2000}},
                    stream=True, timeout=300,
                )
                for line in resp.iter_lines():
                    if line:
                        chunk = json.loads(line)
                        token = chunk.get("response", "")
                        full_response += token
                        placeholder.markdown(full_response + "▌")
                        if chunk.get("done", False):
                            break
                placeholder.markdown(full_response)
            except Exception as e:
                st.error(f"Error: {e}")


# =============================================================================
# TAB 3: Config Diff
# =============================================================================
with tool_tab[3]:
    st.header("Config Diff")
    st.markdown("Compare two configurations side by side and highlight differences.")

    col1, col2 = st.columns(2)
    with col1:
        config_a = st.text_area("Config A (before)", height=300, placeholder="Paste first config here...", key="diff_a")
    with col2:
        config_b = st.text_area("Config B (after)", height=300, placeholder="Paste second config here...", key="diff_b")

    if st.button("Compare", type="primary", key="diff_btn"):
        if not config_a.strip() or not config_b.strip():
            st.warning("Paste both configurations.")
        else:
            lines_a = config_a.splitlines()
            lines_b = config_b.splitlines()

            removed = [l for l in lines_a if l not in lines_b]
            added = [l for l in lines_b if l not in lines_a]
            unchanged = [l for l in lines_a if l in lines_b]

            col1, col2, col3 = st.columns(3)
            col1.metric("Lines removed", len(removed))
            col2.metric("Lines added", len(added))
            col3.metric("Lines unchanged", len(unchanged))

            if removed:
                st.subheader("Removed (in A, not in B)")
                st.code("\n".join(f"- {l}" for l in removed), language="diff")

            if added:
                st.subheader("Added (in B, not in A)")
                st.code("\n".join(f"+ {l}" for l in added), language="diff")

            if st.checkbox("Ask AI to explain the differences"):
                prompt = f"""Compare these two network device configurations and explain:
1. What changed
2. Impact of the changes
3. Any potential risks

Config A (before):
```
{config_a}
```

Config B (after):
```
{config_b}
```
"""
                placeholder = st.empty()
                full_response = ""
                try:
                    resp = requests.post(
                        f"{OLLAMA_URL}/api/generate",
                        json={"model": SELECTED_MODEL, "prompt": prompt, "stream": True, "options": {"temperature": 0.2, "num_predict": 2000}},
                        stream=True, timeout=300,
                    )
                    for line in resp.iter_lines():
                        if line:
                            chunk = json.loads(line)
                            token = chunk.get("response", "")
                            full_response += token
                            placeholder.markdown(full_response + "▌")
                            if chunk.get("done", False):
                                break
                    placeholder.markdown(full_response)
                except Exception as e:
                    st.error(f"Error: {e}")


# =============================================================================
# TAB 4: Config Analyzer
# =============================================================================
with tool_tab[0]:
    st.header("Config Analyzer")
    st.markdown("Paste a device configuration for an AI-powered compliance and security review.")

    ca_device_type = st.selectbox(
        "Device type",
        ["cisco_ios", "cisco_nxos", "arista_eos", "juniper_junos", "paloalto_panos"],
        key="ca_device_type",
    )
    ca_config_text = st.text_area("Paste device configuration here", height=240, key="ca_config_text")
    ca_review_type = st.multiselect(
        "Review focus",
        ["Security vulnerabilities", "PCI-DSS compliance", "Best practices", "Performance"],
        default=["Security vulnerabilities", "PCI-DSS compliance"],
        key="ca_review_type",
    )

    if st.button("Analyze Configuration", type="primary", key="ca_analyze"):
        if not ca_config_text.strip():
            st.warning("Please paste a configuration first.")
        else:
            ca_prompt = f"""You are a network security auditor specializing in PCI-DSS compliance.

Review the following {ca_device_type} configuration and identify issues related to: {', '.join(ca_review_type)}.

For each finding, provide:
- Severity (CRITICAL / HIGH / MEDIUM / LOW)
- Description
- Recommended fix with specific commands

Configuration:
```
{ca_config_text}
```
"""
            st.subheader("Analysis Results")
            ca_placeholder = st.empty()
            ca_full = ""
            try:
                resp = requests.post(
                    f"{OLLAMA_URL}/api/generate",
                    json={
                        "model": SELECTED_MODEL,
                        "prompt": ca_prompt,
                        "stream": True,
                        "options": {"temperature": 0.1, "num_predict": 3072},
                    },
                    stream=True,
                    timeout=(10, 1800),
                )
                resp.raise_for_status()
                for line in resp.iter_lines(chunk_size=1):
                    if not line:
                        continue
                    try:
                        chunk = json.loads(line.decode("utf-8"))
                    except Exception:
                        continue
                    if chunk.get("error"):
                        raise RuntimeError(f"Ollama error: {chunk['error']}")
                    token = chunk.get("response", "")
                    if token:
                        ca_full += token
                        ca_placeholder.markdown(ca_full + "▌")
                    if chunk.get("done", False):
                        break
                ca_placeholder.markdown(ca_full if ca_full else "No response from model.")
            except requests.exceptions.ConnectionError:
                st.error("Could not reach Ollama. Is the `nal-ollama` container running?")
            except Exception as e:
                st.error(f"Error: {e}")


# =============================================================================
# TAB 6: Subnet Calculator
# =============================================================================
with tool_tab[4]:
    st.header("Subnet Calculator")

    import ipaddress

    subnet_input = st.text_input("Enter IP/CIDR", value="10.0.0.0/24", placeholder="e.g., 192.168.1.0/24")

    if subnet_input:
        try:
            net = ipaddress.ip_network(subnet_input, strict=False)

            col1, col2 = st.columns(2)
            with col1:
                st.markdown("**Network Details**")
                st.write(f"**Network:** {net.network_address}")
                st.write(f"**Broadcast:** {net.broadcast_address}")
                st.write(f"**Netmask:** {net.netmask}")
                st.write(f"**Wildcard:** {net.hostmask}")
                st.write(f"**CIDR:** /{net.prefixlen}")
                st.write(f"**Total hosts:** {net.num_addresses}")
                st.write(f"**Usable hosts:** {max(net.num_addresses - 2, 0)}")

            with col2:
                st.markdown("**Address Range**")
                hosts = list(net.hosts())
                if hosts:
                    st.write(f"**First usable:** {hosts[0]}")
                    st.write(f"**Last usable:** {hosts[-1]}")
                st.write(f"**Is private:** {net.is_private}")
                st.write(f"**Is loopback:** {net.is_loopback}")

                if net.prefixlen <= 30:
                    st.markdown("**Subnet split (/30s for P2P links):**")
                    p2p_subnets = list(net.subnets(new_prefix=30))[:8]
                    for s in p2p_subnets:
                        h = list(s.hosts())
                        if len(h) >= 2:
                            st.write(f"`{s}` → {h[0]} ↔ {h[1]}")
                    if len(list(net.subnets(new_prefix=30))) > 8:
                        st.write(f"*...and {len(list(net.subnets(new_prefix=30))) - 8} more*")

            st.subheader("VLSM Breakdown")
            new_prefix = st.slider("Split into subnets with prefix", net.prefixlen + 1, 32, min(net.prefixlen + 2, 30))
            subnets = list(net.subnets(new_prefix=new_prefix))

            import pandas as pd
            subnet_data = []
            for s in subnets[:50]:
                h = list(s.hosts())
                subnet_data.append({
                    "Subnet": str(s),
                    "First Host": str(h[0]) if h else "-",
                    "Last Host": str(h[-1]) if h else "-",
                    "Usable Hosts": max(s.num_addresses - 2, 0),
                    "Broadcast": str(s.broadcast_address),
                })
            st.dataframe(pd.DataFrame(subnet_data), use_container_width=True, hide_index=True)
            if len(subnets) > 50:
                st.info(f"Showing first 50 of {len(subnets)} subnets.")

        except ValueError as e:
            st.error(f"Invalid input: {e}")


# =============================================================================
# TAB 7: ACL Builder
# =============================================================================
with tool_tab[5]:
    st.header("ACL Builder")
    st.markdown("Build access control lists visually, then export as device config.")

    acl_name = st.text_input("ACL Name", value="ACL-PCI-SEGMENT")
    acl_vendor = st.selectbox("Vendor", ["Cisco IOS/IOS-XE", "Cisco NX-OS", "Arista EOS"], key="acl_vendor")

    if "acl_rules" not in st.session_state:
        st.session_state.acl_rules = []

    st.subheader("Rules")

    with st.form("add_rule", clear_on_submit=True):
        col1, col2, col3, col4, col5 = st.columns(5)
        action = col1.selectbox("Action", ["permit", "deny"])
        protocol = col2.selectbox("Protocol", ["ip", "tcp", "udp", "icmp"])
        source = col3.text_input("Source", value="10.0.0.0 0.0.0.255")
        destination = col4.text_input("Destination", value="any")
        port = col5.text_input("Port (tcp/udp)", placeholder="eq 443")

        col_log, col_submit = st.columns([1, 1])
        log_enabled = col_log.checkbox("Log matches")
        submitted = col_submit.form_submit_button("Add Rule", type="primary")

        if submitted:
            rule = {
                "seq": (len(st.session_state.acl_rules) + 1) * 10,
                "action": action,
                "protocol": protocol,
                "source": source,
                "destination": destination,
                "port": port if port and protocol in ("tcp", "udp") else "",
                "log": log_enabled,
            }
            st.session_state.acl_rules.append(rule)

    if st.session_state.acl_rules:
        import pandas as pd
        df_rules = pd.DataFrame(st.session_state.acl_rules)
        st.dataframe(df_rules, use_container_width=True, hide_index=True)

        if st.button("Clear all rules"):
            st.session_state.acl_rules = []
            st.rerun()

        st.subheader("Generated ACL")
        acl_lines = [f"ip access-list extended {acl_name}"]
        for rule in st.session_state.acl_rules:
            line = f" {rule['seq']} {rule['action']} {rule['protocol']} {rule['source']} {rule['destination']}"
            if rule["port"]:
                line += f" {rule['port']}"
            if rule["log"]:
                line += " log"
            acl_lines.append(line)
        acl_lines.append(f" {(len(st.session_state.acl_rules) + 1) * 10} deny ip any any log")

        acl_output = "\n".join(acl_lines)
        st.code(acl_output, language="text")

        st.download_button(
            "Download ACL config",
            acl_output,
            file_name=f"{acl_name}.cfg",
            mime="text/plain",
        )
    else:
        st.info("Add rules using the form above.")


# =============================================================================
# TAB 8: Automation Scripts
# =============================================================================
with tool_tab[6]:
    st.header("Automation Scripts & Templates")
    st.markdown("Browse and view all automation resources available in the project.")

    from pathlib import Path

    AUTOMATION_BASE = Path("/app/../automation") if os.path.exists("/app") else Path("automation")

    SCRIPT_CATEGORIES = {
        "Nornir Tasks (Python)": {
            "path": "automation/nornir/tasks",
            "description": "Python scripts using Nornir for parallel network automation",
            "files": {
                "backup_configs.py": "Backup running configurations from all devices",
                "bgp_health.py": "Check BGP neighbor health across all routers (NAPALM)",
                "compliance_check.py": "PCI-DSS compliance checks across devices",
                "mpls_audit.py": "MPLS LDP neighbor, VRF, and label audit",
            },
        },
        "Nornir Inventory": {
            "path": "automation/nornir/inventory",
            "description": "Device inventory for Nornir (hosts, groups, defaults)",
            "files": {
                "hosts.yml": "Device list with IPs and group assignments",
                "groups.yml": "Platform groups (ios, nxos, eos, panos, checkpoint)",
                "defaults.yml": "Default credentials",
            },
        },
        "Ansible Playbooks": {
            "path": "automation/ansible/playbooks",
            "description": "Declarative automation playbooks for bulk operations",
            "files": {
                "backup_configs.yml": "Backup configs from all devices",
                "compliance_check.yml": "PCI-DSS compliance audit",
            },
        },
        "Ansible Inventory": {
            "path": "automation/ansible/inventory",
            "description": "Ansible device inventory and group variables",
            "files": {
                "hosts.yml": "Device inventory with groups (routers, switches, firewalls)",
                "group_vars/all.yml": "Global variables (NTP, DNS, SNMP, syslog)",
            },
        },
        "Ansible Config": {
            "path": "automation/ansible",
            "description": "Ansible configuration and collection requirements",
            "files": {
                "ansible.cfg": "Ansible settings (inventory path, timeouts, forks)",
                "collections/requirements.yml": "Galaxy collections (cisco.ios, nxos, paloalto, checkpoint)",
            },
        },
        "Templates - Cisco IOS/IOS-XE": {
            "path": "automation/templates/cisco",
            "description": "Jinja2 templates for Cisco IOS/IOS-XE configuration",
            "files": {
                "bgp.j2": "BGP peering configuration",
                "eigrp.j2": "EIGRP named mode configuration",
                "mpls.j2": "MPLS LDP + VRF configuration",
                "acl.j2": "Extended ACL configuration",
            },
        },
        "Templates - Cisco NX-OS": {
            "path": "automation/templates/cisco_nxos",
            "description": "Jinja2 templates for Cisco Nexus NX-OS",
            "files": {
                "bgp.j2": "NX-OS BGP configuration",
                "vxlan.j2": "VxLAN EVPN configuration",
            },
        },
        "Templates - Palo Alto": {
            "path": "automation/templates/paloalto",
            "description": "Jinja2 templates for Palo Alto PAN-OS set commands",
            "files": {
                "security_policy.j2": "Security policy rules (set commands)",
            },
        },
        "Templates - Checkpoint": {
            "path": "automation/templates/checkpoint",
            "description": "Jinja2 templates for Checkpoint Management API",
            "files": {
                "policy.j2": "Policy rules (JSON payloads for cpapi/Ansible)",
            },
        },
    }

    auto_category = st.selectbox(
        "Category",
        list(SCRIPT_CATEGORIES.keys()),
        key="auto_category",
    )

    cat_info = SCRIPT_CATEGORIES[auto_category]
    st.markdown(f"*{cat_info['description']}*")
    st.markdown(f"**Path:** `{cat_info['path']}/`")

    selected_file = st.selectbox(
        "File",
        list(cat_info["files"].keys()),
        format_func=lambda f: f"{f} — {cat_info['files'][f]}",
        key="auto_file",
    )

    if selected_file:
        file_path = os.path.join(cat_info["path"], selected_file)

        # Try reading from workspace mount or local
        content = None
        for base in ["/app/..", "."]:
            full_path = os.path.join(base, file_path)
            if os.path.exists(full_path):
                with open(full_path, "r") as f:
                    content = f.read()
                break

        if content:
            ext = selected_file.rsplit(".", 1)[-1] if "." in selected_file else "text"
            lang_map = {"py": "python", "yml": "yaml", "yaml": "yaml", "j2": "jinja2", "cfg": "text", "toml": "toml"}
            lang = lang_map.get(ext, "text")

            st.code(content, language=lang)

            col1, col2 = st.columns(2)
            col1.download_button(
                f"Download {selected_file}",
                content,
                file_name=selected_file,
                mime="text/plain",
                key="auto_download",
            )

            if col2.button("Explain with AI", key="auto_explain"):
                explain_prompt = f"""Explain this network automation script/template in detail:
- What it does
- How to use it (prerequisites, commands)
- Key parameters to customize
- Example usage

File: {file_path}
```
{content}
```
"""
                placeholder = st.empty()
                full_response = ""
                try:
                    resp = requests.post(
                        f"{OLLAMA_URL}/api/generate",
                        json={"model": SELECTED_MODEL, "prompt": explain_prompt, "stream": True, "options": {"temperature": 0.2, "num_predict": 2000}},
                        stream=True, timeout=300,
                    )
                    for line in resp.iter_lines():
                        if line:
                            chunk = json.loads(line)
                            token = chunk.get("response", "")
                            full_response += token
                            placeholder.markdown(full_response + "▌")
                            if chunk.get("done", False):
                                break
                    placeholder.markdown(full_response)
                except Exception as e:
                    st.error(f"Error: {e}")
        else:
            st.warning(f"File not found: `{file_path}`. Make sure the automation folder is mounted in the container.")

render_sidebar_branding()
