"""
Bash execution tool.

Runs commands by invoking the shell explicitly (cmd on Windows, bash on Unix)
rather than using shell=True, avoiding shell-injection risks at the process level.

The real security layer is the permission prompt in agent/loop.py — every
command is shown to the user and requires explicit approval before running.
"""

import os
import sys
import subprocess
from pathlib import Path


def _build_shell_cmd(command: str) -> list:
    """Return the platform-appropriate shell invocation for a command string."""
    if sys.platform == "win32":
        return ["cmd", "/c", command]
    return ["/bin/bash", "-c", command]


def bash_exec(command: str, cwd: Path, timeout: int = 30, **_) -> str:
    """Execute a shell command and return combined stdout + stderr output."""
    try:
        result = subprocess.run(
            _build_shell_cmd(command),
            cwd=str(cwd),
            capture_output=True,
            text=True,
            timeout=timeout,
            env={**os.environ},
        )

        parts = []
        if result.stdout.strip():
            parts.append(result.stdout.strip())
        if result.stderr.strip():
            parts.append(f"[stderr]\n{result.stderr.strip()}")
        if result.returncode != 0:
            parts.append(f"[Exit code: {result.returncode}]")

        return "\n".join(parts) if parts else "(no output)"

    except subprocess.TimeoutExpired:
        return f"Command timed out after {timeout}s: {command}"
    except FileNotFoundError:
        return "Shell not found. Ensure bash (Unix) or cmd (Windows) is available."
    except Exception as e:
        return f"Execution error: {type(e).__name__}: {e}"
