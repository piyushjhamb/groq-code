"""
Web fetch tool.

Fetches a URL and returns its content as plain text.
For HTML pages, strips tags to extract readable content.
Results are truncated to avoid overloading the LLM context window.
"""

import re
import requests

MAX_CHARS = 12_000


def web_fetch(url: str, cwd=None, **_) -> str:
    """Fetch a URL and return its text content."""
    headers = {"User-Agent": "Mozilla/5.0 (compatible; GroqCode/1.0; +https://github.com)"}

    try:
        response = requests.get(url, headers=headers, timeout=15)
        response.raise_for_status()
    except requests.RequestException as e:
        return f"Failed to fetch {url}: {e}"

    content_type = response.headers.get("content-type", "")

    if "text/html" in content_type:
        text = response.text
        # Strip scripts, styles, then all HTML tags
        text = re.sub(r"<script[^>]*>.*?</script>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<style[^>]*>.*?</style>", "", text, flags=re.DOTALL | re.IGNORECASE)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"[ \t]+", " ", text)
        text = re.sub(r"\n{3,}", "\n\n", text).strip()
    else:
        text = response.text.strip()

    if len(text) > MAX_CHARS:
        text = text[:MAX_CHARS] + f"\n\n... (truncated at {MAX_CHARS} chars)"

    return text or "(empty response)"
