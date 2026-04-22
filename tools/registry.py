"""
Tool registry — maps tool names to their Python implementations.

Adding a new tool: implement the function in the appropriate module,
import it here, and add it to TOOL_MAP. The LLM definition goes in agent/llm.py.
"""

from pathlib import Path
from typing import Tuple

from tools.file_ops import read_file, write_file, edit_file, list_directory
from tools.search import glob_search, grep_search
from tools.bash import bash_exec
from tools.web import web_fetch

TOOL_MAP = {
    "read_file": read_file,
    "write_file": write_file,
    "edit_file": edit_file,
    "list_directory": list_directory,
    "glob_search": glob_search,
    "grep_search": grep_search,
    "bash": bash_exec,
    "web_fetch": web_fetch,
}


def execute_tool(name: str, args: dict, cwd: Path) -> Tuple[str, bool]:
    """
    Execute a tool by name. Returns (result_string, success_bool).
    Errors are caught and returned as strings so the LLM can see them
    and decide how to recover.
    """
    fn = TOOL_MAP.get(name)
    if fn is None:
        return f"Unknown tool: '{name}'", False

    try:
        result = fn(cwd=cwd, **args)
        return str(result), True
    except Exception as e:
        return f"{type(e).__name__}: {e}", False
