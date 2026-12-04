"""
Ansible runner helper for MCP tools.

Wraps subprocess calls to ansible-playbook for executing existing playbooks
from the automation/ansible directory.
"""

import os
import json
import subprocess
import shutil
import sys
from pathlib import Path
from typing import Dict, Any, Optional, Tuple


ANSIBLE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(__file__)))),
    "automation",
    "ansible",
)


def _get_ansible_playbook_path() -> str:
    """Locate ansible-playbook in the current environment."""
    python_bin_dir = Path(sys.executable).parent
    venv_path = f"{python_bin_dir}{os.pathsep}{os.environ.get('PATH', '')}"
    ansible_path = shutil.which("ansible-playbook", path=venv_path)
    if ansible_path:
        return ansible_path
    return shutil.which("ansible-playbook") or "ansible-playbook"


def _extract_device_json(output: str) -> Tuple[Optional[Any], Optional[str]]:
    """Extract JSON data from Ansible JSON callback output."""
    json_start = output.find("{")
    if json_start == -1:
        return None, "No JSON object found in Ansible output"

    json_text = output[json_start:]
    try:
        data = json.loads(json_text)
    except json.JSONDecodeError as e:
        return None, f"JSON decode error: {e.msg}"

    plays = data.get("plays", [])
    if not plays:
        return None, "No plays found in Ansible output"

    tasks = plays[0].get("tasks", [])
    if not tasks:
        return None, "No tasks found in Ansible play"

    for task in tasks:
        hosts = task.get("hosts", {})
        for hostname, host_data in hosts.items():
            if host_data.get("unreachable"):
                return None, f"Host {hostname} unreachable: {host_data.get('msg', '')}"
            if host_data.get("failed"):
                return None, f"Host {hostname} failed: {host_data.get('msg', '')}"

    for task in reversed(tasks):
        hosts = task.get("hosts", {})
        for hostname, host_data in hosts.items():
            if "msg" in host_data:
                msg = host_data["msg"]
                if isinstance(msg, str):
                    try:
                        return json.loads(msg), None
                    except json.JSONDecodeError:
                        return msg, None
                return msg, None

    return None, "No debug output found in Ansible response"


def run_ansible_playbook(
    playbook: str,
    extra_vars: Optional[Dict[str, Any]] = None,
    parse_json: bool = False,
    timeout: int = 120,
) -> Dict[str, Any]:
    """
    Run an Ansible playbook with optional extra variables.

    Args:
        playbook: Playbook filename relative to playbooks/ (e.g. 'backup_configs.yml')
        extra_vars: Optional extra variables to pass via --extra-vars
        parse_json: If True, use JSON callback plugin and parse output
        timeout: Max seconds to wait for playbook completion

    Returns:
        Dictionary with success, return_code, stdout, stderr, and optionally data
    """
    cmd = [
        _get_ansible_playbook_path(),
        f"playbooks/{playbook}",
        "-v",
    ]

    if extra_vars:
        extra_vars_str = " ".join(f"{k}={v}" for k, v in extra_vars.items())
        cmd.extend(["--extra-vars", extra_vars_str])

    env = os.environ.copy()
    ansible_cfg = os.path.join(ANSIBLE_DIR, "ansible.cfg")
    if os.path.isfile(ansible_cfg):
        env["ANSIBLE_CONFIG"] = ansible_cfg
    if parse_json:
        env["ANSIBLE_STDOUT_CALLBACK"] = "json"

    try:
        result = subprocess.run(
            cmd,
            cwd=ANSIBLE_DIR,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=env,
        )

        response = {
            "success": result.returncode == 0,
            "return_code": result.returncode,
            "stdout": result.stdout,
            "stderr": result.stderr,
        }

        if parse_json and result.returncode == 0:
            data, parse_error = _extract_device_json(result.stdout)
            if data is not None:
                response["data"] = data
            elif parse_error:
                response["parse_error"] = parse_error

        return response

    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "return_code": -1,
            "error": f"Playbook timed out after {timeout}s",
        }
    except FileNotFoundError:
        return {
            "success": False,
            "return_code": -1,
            "error": "ansible-playbook not found. Is Ansible installed?",
        }
    except Exception as e:
        return {
            "success": False,
            "return_code": -1,
            "error": str(e),
        }
