#!/usr/bin/env python3
"""
GroqCode — An open-source CLI coding assistant.

Built with Groq (fast LPU inference) + Llama 3.3 70B + tool calling.
Architecturally similar to Claude Code but using open-source models.

Usage:
    python main.py                  # Run in current directory
    python main.py --dir /path/to/project
    python main.py --model llama-3.1-70b-versatile
"""

import argparse
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel

# Load .env from the script's directory first, then cwd
load_dotenv(Path(__file__).parent / ".env")
load_dotenv()  # also check cwd


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="GroqCode — AI coding assistant powered by Groq + Llama 3"
    )
    parser.add_argument(
        "--dir",
        type=Path,
        default=Path.cwd(),
        help="Project directory to work in (default: current directory)",
    )
    parser.add_argument(
        "--model",
        type=str,
        default=None,
        help="Groq model to use (overrides GROQ_MODEL env var)",
    )
    return parser.parse_args()


def main() -> None:
    console = Console()
    args = parse_args()

    # Resolve API key
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        console.print(
            Panel(
                "[bold yellow]GROQ_API_KEY is not set.[/bold yellow]\n\n"
                "1. Get a free API key at: [link]https://console.groq.com[/link]\n"
                "2. Add it to the [cyan].env[/cyan] file in this directory:\n\n"
                "   [green]GROQ_API_KEY=gsk_your_key_here[/green]",
                title="[red]Missing API Key[/red]",
                border_style="red",
                expand=False,
            )
        )
        sys.exit(1)

    # Resolve model
    model = args.model or os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")

    # Resolve working directory
    cwd = args.dir.resolve()
    if not cwd.exists():
        console.print(f"[red]Directory not found:[/red] {cwd}")
        sys.exit(1)

    # Import after env is loaded
    from agent.loop import AgentLoop
    from ui.terminal import TerminalUI

    ui = TerminalUI(console)
    ui.show_welcome()
    console.print(f"[dim]Working directory: {cwd}[/dim]")
    console.print(f"[dim]Model: {model}[/dim]")

    loop = AgentLoop(api_key=api_key, model=model, cwd=cwd, ui=ui)

    try:
        loop.run()
    except SystemExit:
        pass
    except KeyboardInterrupt:
        console.print("\n[dim]Interrupted. Goodbye![/dim]")


if __name__ == "__main__":
    main()
