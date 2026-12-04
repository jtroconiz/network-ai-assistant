"""
Auto-discovery and registration of MCP tools.

Scans for .py files (excluding _prefixed) and calls each module's register(mcp).
"""

import importlib
import sys
from pathlib import Path


def register_all_tools(mcp):
    """Auto-discover and register all tools with the MCP server."""
    tools_dir = Path(__file__).parent
    registered = []

    parent_dir = str(tools_dir.parent)
    if parent_dir not in sys.path:
        sys.path.insert(0, parent_dir)

    for tool_file in sorted(tools_dir.glob("*.py")):
        module_name = tool_file.stem
        if module_name.startswith("_") or module_name == "__init__":
            continue
        try:
            module = importlib.import_module(f"tools.{module_name}")
            if hasattr(module, "register"):
                module.register(mcp)
                registered.append(module_name)
                print(f"  [OK] Registered tool: {module_name}")
            else:
                print(f"  [SKIP] {module_name}: no register() function")
        except Exception as e:
            print(f"  [ERROR] {module_name}: {e}")

    return registered
