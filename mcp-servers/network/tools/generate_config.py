"""
MCP Tool: Generate Config

Renders network device configuration from existing Jinja2 templates.
Does NOT apply the config - only generates the text.
"""

import os
from typing import Dict, Any
from jinja2 import Environment, FileSystemLoader, TemplateNotFound


TEMPLATES_BASE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "automation",
    "templates",
)

VENDOR_TEMPLATE_MAP = {
    "cisco_bgp":            ("cisco", "bgp.j2"),
    "cisco_acl":            ("cisco", "acl.j2"),
    "cisco_eigrp":          ("cisco", "eigrp.j2"),
    "cisco_mpls":           ("cisco", "mpls.j2"),
    "cisco_nxos_bgp":       ("cisco_nxos", "bgp.j2"),
    "cisco_nxos_vxlan":     ("cisco_nxos", "vxlan.j2"),
    "paloalto_security":    ("paloalto", "security_policy.j2"),
    "checkpoint_policy":    ("checkpoint", "policy.j2"),
}


async def generate_config(config_type: str, parameters: dict) -> Dict[str, Any]:
    """
    Generate device configuration from Jinja2 templates.

    Does NOT apply the config. Returns the rendered text for review.

    Args:
        config_type: Template to use. One of:
            cisco_bgp, cisco_acl, cisco_eigrp, cisco_mpls,
            cisco_nxos_bgp, cisco_nxos_vxlan,
            paloalto_security, checkpoint_policy
        parameters: Dictionary of template variables.
            See template source for required keys per config_type.

            Examples:
              cisco_bgp: {"bgp": {"asn": 65001, "router_id": "1.1.1.1",
                          "neighbors": [{"ip": "10.0.0.2", "remote_as": 65002}]}}
              cisco_acl: {"acls": [{"name": "BLOCK_TELNET",
                          "rules": [{"action": "deny", "protocol": "tcp",
                                     "source": "any", "destination": "any",
                                     "port": 23}]}]}

    Returns:
        Dictionary with the rendered config text and metadata
    """
    if config_type not in VENDOR_TEMPLATE_MAP:
        return {
            "error": f"Unknown config_type '{config_type}'. "
                     f"Available: {list(VENDOR_TEMPLATE_MAP.keys())}"
        }

    vendor_dir, template_file = VENDOR_TEMPLATE_MAP[config_type]
    template_path = os.path.join(TEMPLATES_BASE, vendor_dir)

    if not os.path.isdir(template_path):
        return {"error": f"Template directory not found: {template_path}"}

    try:
        env = Environment(
            loader=FileSystemLoader(template_path),
            trim_blocks=True,
            lstrip_blocks=True,
        )
        template = env.get_template(template_file)
        rendered = template.render(**parameters)
        return {
            "config_type": config_type,
            "vendor": vendor_dir,
            "template": template_file,
            "rendered_config": rendered,
            "line_count": len(rendered.strip().splitlines()),
            "note": "This config has NOT been applied. Review it and use apply_config() to push.",
        }
    except TemplateNotFound:
        return {"error": f"Template file not found: {vendor_dir}/{template_file}"}
    except Exception as e:
        return {"error": f"Template rendering failed: {str(e)}"}


async def list_templates() -> Dict[str, Any]:
    """
    List all available configuration templates.

    Returns:
        Dictionary of available config_types and their descriptions
    """
    templates = {}
    for key, (vendor, tpl) in VENDOR_TEMPLATE_MAP.items():
        full_path = os.path.join(TEMPLATES_BASE, vendor, tpl)
        templates[key] = {
            "vendor": vendor,
            "template_file": tpl,
            "exists": os.path.isfile(full_path),
        }
    return {"available_templates": templates}


def register(mcp):
    """Register config generation tools with the MCP server."""
    mcp.tool()(generate_config)
    mcp.tool()(list_templates)
