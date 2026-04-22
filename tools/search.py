"""
Search tools: glob (find files by name pattern) and grep (search file contents).

Both tools cap their results to avoid flooding the LLM context window —
a key concern when building agentic tools.
"""

import re
import glob as glob_module
from pathlib import Path
from typing import Optional


def glob_search(pattern: str, cwd: Path, directory: Optional[str] = None, **_) -> str:
    """Find files matching a glob pattern."""
    if directory:
        base = Path(directory) if Path(directory).is_absolute() else cwd / directory
    else:
        base = cwd

    search_path = str(base / pattern)
    matches = sorted(glob_module.glob(search_path, recursive=True))

    if not matches:
        return f"No files found matching: {pattern}"

    # Show relative paths where possible
    result_lines = []
    for m in matches[:100]:
        try:
            result_lines.append(str(Path(m).relative_to(cwd)))
        except ValueError:
            result_lines.append(m)

    extra = f"\n... and {len(matches) - 100} more" if len(matches) > 100 else ""
    return f"Found {len(matches)} file(s):\n" + "\n".join(result_lines) + extra


def grep_search(
    pattern: str,
    cwd: Path,
    file_pattern: Optional[str] = None,
    directory: Optional[str] = None,
    **_,
) -> str:
    """Search file contents with a regex, returning matching lines."""
    base = (Path(directory) if Path(directory).is_absolute() else cwd / directory) if directory else cwd

    # Collect candidate files
    if file_pattern:
        files = glob_module.glob(str(base / "**" / file_pattern), recursive=True)
    else:
        files = glob_module.glob(str(base / "**" / "*"), recursive=True)

    files = [f for f in files if Path(f).is_file()]

    try:
        regex = re.compile(pattern, re.IGNORECASE)
    except re.error as e:
        return f"Invalid regex pattern '{pattern}': {e}"

    results = []
    total = 0
    MATCH_LIMIT = 200
    FILE_SIZE_LIMIT = 5_000_000  # 5 MB

    for filepath in sorted(files):
        fp = Path(filepath)
        if fp.stat().st_size > FILE_SIZE_LIMIT:
            continue

        try:
            lines = fp.read_text(encoding="utf-8", errors="replace").splitlines()
        except Exception:
            continue

        for i, line in enumerate(lines, 1):
            if regex.search(line):
                try:
                    rel = fp.relative_to(cwd)
                except ValueError:
                    rel = fp
                results.append(f"{rel}:{i}: {line.strip()}")
                total += 1
                if total >= MATCH_LIMIT:
                    break

        if total >= MATCH_LIMIT:
            break

    if not results:
        return f"No matches found for: {pattern}"

    extra = f"\n... (limited to {MATCH_LIMIT} matches)" if total >= MATCH_LIMIT else ""
    return f"Found {total} match(es):\n" + "\n".join(results) + extra
