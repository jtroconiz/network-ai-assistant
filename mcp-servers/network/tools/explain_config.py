"""
MCP Tool: Explain Config

Sends a network configuration to Ollama for explanation and review.
"""

import os
import json
from typing import Dict, Any

import requests


OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://ollama:11434")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3.5:4b")


async def explain_config(config_text: str, vendor: str = "generic") -> Dict[str, Any]:
    """
    Send a network configuration to the LLM for explanation and review.

    Args:
        config_text: The configuration text to explain
        vendor: Vendor context (cisco, arista, paloalto, checkpoint, frr, generic)

    Returns:
        Dictionary with the LLM's explanation of the configuration
    """
    if not config_text.strip():
        return {"error": "config_text cannot be empty"}

    system_prompt = (
        f"You are a senior network engineer reviewing a {vendor} configuration. "
        "Explain what this configuration does, highlight any potential issues or "
        "best-practice violations, and suggest improvements. Be concise."
    )

    try:
        resp = requests.post(
            f"{OLLAMA_BASE_URL}/api/chat",
            json={
                "model": OLLAMA_MODEL,
                "messages": [
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Review this configuration:\n\n```\n{config_text}\n```"},
                ],
                "stream": False,
            },
            timeout=120,
        )
        resp.raise_for_status()
        data = resp.json()
        explanation = data.get("message", {}).get("content", "No response from LLM")
        return {
            "vendor": vendor,
            "model_used": OLLAMA_MODEL,
            "explanation": explanation,
            "config_lines": len(config_text.strip().splitlines()),
        }
    except requests.exceptions.ConnectionError:
        return {"error": f"Cannot connect to Ollama at {OLLAMA_BASE_URL}. Is it running?"}
    except Exception as e:
        return {"error": f"LLM explanation failed: {str(e)}"}


def register(mcp):
    """Register explain_config tool with the MCP server."""
    mcp.tool()(explain_config)
