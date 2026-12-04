"""
Network Analyst Agent

Specialized agent for analyzing network configurations, troubleshooting
connectivity issues, and reviewing compliance with standards like PCI-DSS.

Uses MCP-backed tools to interact with real lab devices via the MCP server.
"""

from langchain_ollama import ChatOllama
from langchain.prompts import PromptTemplate

try:
    from langchain.agents import AgentExecutor, create_react_agent
except ImportError:
    from langchain.agents.agent import AgentExecutor
    from langchain.agents.react.agent import create_react_agent

from app.config import OLLAMA_BASE_URL, OLLAMA_MODEL
from app.tools.mcp_tools import MCP_TOOLS


NETWORK_ANALYST_PROMPT = PromptTemplate.from_template("""You are a senior network engineer with access to a live spine-leaf lab.
You can query real devices (spine1, spine2, leaf1, leaf2) running BGP.

Available tools:

{tools}

Tool names: {tool_names}

IMPORTANT - Action Input rules:
- For tools that take a single device name (get_device_info, get_interfaces, get_bgp_neighbors): Action Input is just the device name, e.g.: spine1
- For run_show_command: Action Input is "<device> <show command>", e.g.: spine1 show version
- For health_check_all: Action Input is an empty string
- NEVER wrap Action Input in quotes or JSON unless the tool description says to

Use this EXACT format for every response, no exceptions:

Question: the input question you must answer
Thought: reason about what to do next
Action: the tool name to use (must be one of [{tool_names}])
Action Input: the input to the tool
Observation: the result of the tool
... (repeat Thought/Action/Action Input/Observation as needed)
Thought: I now know the final answer
Final Answer: the complete answer to the original question

Begin!

Question: {input}
Thought:{agent_scratchpad}""")


def create_network_analyst(tools: list = None):
    llm = ChatOllama(
        model=OLLAMA_MODEL,
        base_url=OLLAMA_BASE_URL,
        temperature=0,
    )

    if tools is None:
        tools = list(MCP_TOOLS)

    agent = create_react_agent(llm, tools, NETWORK_ANALYST_PROMPT)
    return AgentExecutor(
        agent=agent,
        tools=tools,
        verbose=True,
        handle_parsing_errors=True,
        max_iterations=10,
        max_execution_time=300,
    )
