"""
Tools available to the agent.

Each tool has:
  1. A JSON schema (so the model knows how to call it) - kept provider-agnostic
  2. A Python function that actually does the work

To add a new tool:
  - Write the function
  - Add its declaration to TOOL_DECLARATIONS
  - Add it to TOOL_FUNCTIONS
"""

import os
import subprocess
import requests


# ---------------------------------------------------------------------------
# Tool implementations
# ---------------------------------------------------------------------------

def read_file(path: str) -> str:
    """Read and return the contents of a text file."""
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception as e:
        return f"ERROR reading {path}: {e}"


def write_file(path: str, content: str) -> str:
    """Write content to a file, creating directories if needed."""
    try:
        os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(content)
        return f"Wrote {len(content)} characters to {path}"
    except Exception as e:
        return f"ERROR writing {path}: {e}"


def list_dir(path: str = ".") -> str:
    """List files and folders in a directory."""
    try:
        entries = os.listdir(path)
        if not entries:
            return f"{path} is empty"
        return "\n".join(sorted(entries))
    except Exception as e:
        return f"ERROR listing {path}: {e}"


def http_request(url: str, method: str = "GET", body: str = "") -> str:
    """Make an HTTP request and return the response text (truncated)."""
    try:
        resp = requests.request(method.upper(), url, data=body or None, timeout=15)
        text = resp.text
        if len(text) > 3000:
            text = text[:3000] + "\n... [truncated]"
        return f"Status: {resp.status_code}\n{text}"
    except Exception as e:
        return f"ERROR requesting {url}: {e}"


def run_shell(command: str) -> str:
    """Run a shell command and return its output. Use with caution."""
    try:
        result = subprocess.run(
            command, shell=True, capture_output=True, text=True, timeout=30
        )
        output = result.stdout + result.stderr
        if len(output) > 3000:
            output = output[:3000] + "\n... [truncated]"
        return output or "(no output)"
    except Exception as e:
        return f"ERROR running command: {e}"


# ---------------------------------------------------------------------------
# Provider-agnostic tool declarations: plain name / description / JSON-schema
# parameters. Each agent backend (Gemini, Grok, Claude, etc.) converts these
# into whatever shape its API expects.
# ---------------------------------------------------------------------------

TOOL_DECLARATIONS = [
    {
        "name": "read_file",
        "description": "Read and return the full contents of a text file at the given path.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to the file to read"}
            },
            "required": ["path"],
        },
    },
    {
        "name": "write_file",
        "description": "Write text content to a file, overwriting it if it exists. Creates parent directories automatically.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Path to write to"},
                "content": {"type": "string", "description": "Text content to write"},
            },
            "required": ["path", "content"],
        },
    },
    {
        "name": "list_dir",
        "description": "List files and subdirectories inside a given directory.",
        "parameters": {
            "type": "object",
            "properties": {
                "path": {"type": "string", "description": "Directory to list, defaults to current directory"}
            },
            "required": [],
        },
    },
    {
        "name": "http_request",
        "description": "Make an HTTP request to a URL (e.g. call an API) and return the response body.",
        "parameters": {
            "type": "object",
            "properties": {
                "url": {"type": "string", "description": "Full URL to request"},
                "method": {"type": "string", "description": "HTTP method, e.g. GET, POST"},
                "body": {"type": "string", "description": "Request body, if any (e.g. JSON string)"},
            },
            "required": ["url"],
        },
    },
    {
        "name": "run_shell",
        "description": "Run a shell command on the local machine and return stdout/stderr. Use for tasks like moving files, running scripts, checking system info.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {"type": "string", "description": "The shell command to execute"}
            },
            "required": ["command"],
        },
    },
]

TOOL_FUNCTIONS = {
    "read_file": lambda i: read_file(i["path"]),
    "write_file": lambda i: write_file(i["path"], i["content"]),
    "list_dir": lambda i: list_dir(i.get("path", ".")),
    "http_request": lambda i: http_request(i["url"], i.get("method", "GET"), i.get("body", "")),
    "run_shell": lambda i: run_shell(i["command"]),
}
