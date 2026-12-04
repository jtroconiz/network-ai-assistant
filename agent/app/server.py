"""
network-ai-lab - LangChain Agent Service

FastAPI server that exposes the ReAct network analyst agent
and config reviewer as HTTP endpoints.

The agent uses Ollama for reasoning and MCP tools for real device interaction.

Run:
    python -m app.server
    uvicorn app.server:app --host 0.0.0.0 --port 8100
"""

import logging
from fastapi import FastAPI
from pydantic import BaseModel
from typing import Optional

from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="network-ai-lab LangChain Agent", version="1.0.0")

_agent = None


def _get_agent():
    global _agent
    if _agent is None:
        logger.info("Initializing network analyst agent...")
        from app.agents.network_analyst import create_network_analyst
        _agent = create_network_analyst()
        logger.info("Agent ready.")
    return _agent


class AgentRequest(BaseModel):
    question: str
    max_iterations: int = 10


class ConfigReviewRequest(BaseModel):
    config: str
    device_type: str = "cisco_ios"


@app.post("/agent/run")
def run_agent(req: AgentRequest):
    """
    Execute the network analyst ReAct agent.

    The agent reasons with Ollama and calls MCP tools (get_device_info,
    get_bgp_neighbors, etc.) to query real lab devices.
    """
    logger.info(f"Agent request: {req.question[:100]}")
    try:
        agent = _get_agent()
        result = agent.invoke(
            {"input": req.question},
            config={"max_iterations": req.max_iterations},
        )
        return {
            "answer": result.get("output", ""),
            "input": req.question,
        }
    except Exception as e:
        logger.error(f"Agent error: {e}")
        return {"error": str(e), "input": req.question}


@app.post("/review-config")
def review_config_endpoint(req: ConfigReviewRequest):
    """
    Review a network configuration for security and best practices.

    Uses Ollama to analyze the config for PCI-DSS compliance,
    security vulnerabilities, and best practice violations.
    """
    logger.info(f"Config review request: {req.device_type}, {len(req.config)} chars")
    try:
        from app.agents.config_reviewer import review_config
        result = review_config(req.config, req.device_type)
        return {
            "review": result,
            "device_type": req.device_type,
        }
    except Exception as e:
        logger.error(f"Config review error: {e}")
        return {"error": str(e)}


@app.get("/tools")
def list_tools():
    """List the tools available to the agent."""
    from app.tools.mcp_tools import MCP_TOOLS
    return {
        "tools": [
            {"name": t.name, "description": (t.description or "")[:200]}
            for t in MCP_TOOLS
        ]
    }


@app.get("/health")
def health():
    return {
        "status": "ok",
        "ollama_url": OLLAMA_BASE_URL,
        "model": OLLAMA_MODEL,
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8100)
