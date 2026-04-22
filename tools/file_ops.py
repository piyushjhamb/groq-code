"""
File operation tools: read, write, edit, list directory.

Design notes:
- read_file adds line numbers to help the LLM reference specific lines
- edit_file uses exact string replacement (requires uniqueness) — same
  approach as Claude Code's Edit tool, which avoids full-file rewrites
- All paths resolve relative to the working directory (cwd)
"""

from pathlib import Path
from typing import Optional


def _resolve(cwd: Path, path: str) -> Path:
    """Resolve a path relative to cwd, or return it as-is if absolute."""
    p = Path(path)
    return p if p.is_absolute() else cwd / p


def read_file(path: str, cwd: Path, **_) -> str:
    p = _resolve(cwd, path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")
    if p.is_dir():
        raise IsADirectoryError(f"Path is a directory, not a file: {p}")

    content = p.read_text(encoding="utf-8", errors="replace")
    lines = content.splitlines()

    # Line numbers help the LLM make precise edits
    numbered = "\n".join(f"{i + 1:4d} | {line}" for i, line in enumerate(lines))
    return f"File: {p}\n{'─' * 60}\n{numbered}\n{'─' * 60}\n({len(lines)} lines)"


def write_file(path: str, content: str, cwd: Path, **_) -> str:
    p = _resolve(cwd, path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    line_count = content.count("\n") + 1
    return f"Written {line_count} lines to: {p}"


def edit_file(path: str, old_string: str, new_string: str, cwd: Path, **_) -> str:
    p = _resolve(cwd, path)
    if not p.exists():
        raise FileNotFoundError(f"File not found: {p}")

    content = p.read_text(encoding="utf-8")
    count = content.count(old_string)

    if count == 0:
        raise ValueError(
            f"Text not found in {p}.\n"
            f"Looking for:\n{old_string[:300]}"
        )
    if count > 1:
        raise ValueError(
            f"Text appears {count} times in {p}. "
            f"Provide more surrounding context to make old_string unique."
        )

    new_content = content.replace(old_string, new_string, 1)
    p.write_text(new_content, encoding="utf-8")
    return f"Successfully edited: {p}"


def list_directory(cwd: Path, path: Optional[str] = None, **_) -> str:
    p = _resolve(cwd, path) if path else cwd
    if not p.exists():
        raise FileNotFoundError(f"Directory not found: {p}")
    if not p.is_dir():
        raise NotADirectoryError(f"Not a directory: {p}")

    items = []
    for item in sorted(p.iterdir()):
        if item.is_dir():
            items.append(f"[DIR]  {item.name}/")
        else:
            size = item.stat().st_size
            items.append(f"[FILE] {item.name}  ({size:,} bytes)")

    body = "\n".join(items) if items else "(empty)"
    return f"Directory: {p}\n{body}"
