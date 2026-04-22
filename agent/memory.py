"""
Project memory loader.

Reads GROQCODE.md from the project root and injects it into the system prompt.
This is the equivalent of CLAUDE.md in Claude Code — a place to store
project-specific conventions, architecture notes, and context.

Create a GROQCODE.md in any project directory to give GroqCode persistent
context about that project across sessions.
"""

from pathlib import Path

MEMORY_FILENAME = "GROQCODE.md"


def load_project_memory(cwd: Path) -> str:
    """
    Load project-specific context from GROQCODE.md if it exists.
    Returns a formatted string to inject into the system prompt.
    """
    memory_file = cwd / MEMORY_FILENAME

    if memory_file.exists():
        content = memory_file.read_text(encoding="utf-8").strip()
        if content:
            return (
                f"\n\n## Project Memory (from {MEMORY_FILENAME}):\n"
                f"{content}\n"
            )

    return (
        f"\n\n## Project Memory:\n"
        f"No {MEMORY_FILENAME} found in {cwd}. "
        f"The user can create one to give you persistent project context."
    )


def save_project_memory(cwd: Path, content: str) -> None:
    """Write or update the project memory file."""
    memory_file = cwd / MEMORY_FILENAME
    memory_file.write_text(content, encoding="utf-8")
