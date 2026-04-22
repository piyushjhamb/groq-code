"""
Terminal UI — all display logic lives here, keeping it separate from
the agent loop. Uses Rich for formatted, colorful terminal output.
"""

from contextlib import contextmanager
from typing import Dict

from rich.console import Console
from rich.live import Live
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.rule import Rule
from rich.spinner import Spinner

# Maps tool names to display icons
_TOOL_ICONS = {
    "read_file":      "📖",
    "write_file":     "📝",
    "edit_file":      "✏️ ",
    "list_directory": "📁",
    "glob_search":    "🔍",
    "grep_search":    "🔎",
    "bash":           "⚡",
    "web_fetch":      "🌐",
}

# Tools that need user permission before running
PERMISSION_REQUIRED = {"bash", "write_file", "edit_file"}


class TerminalUI:
    def __init__(self, console: Console):
        self.console = console

    # ── Welcome & Help ────────────────────────────────────────────────────────

    def show_welcome(self) -> None:
        self.console.print(
            Panel(
                "[bold cyan]GroqCode[/bold cyan]  –  AI Coding Assistant\n"
                "[dim]Powered by Groq + Llama 3.3 70B · Open-source Claude Code alternative[/dim]\n\n"
                "Type your task below.  Commands: "
                "[cyan]/help[/cyan]  [cyan]/clear[/cyan]  [cyan]/exit[/cyan]\n"
                "Create [yellow]GROQCODE.md[/yellow] in your project for persistent context.",
                border_style="cyan",
                expand=False,
            )
        )

    def show_help(self) -> None:
        self.console.print(
            Panel(
                "[bold]Commands:[/bold]\n\n"
                "  [cyan]/help[/cyan]   Show this message\n"
                "  [cyan]/clear[/cyan]  Clear conversation history (keeps system prompt)\n"
                "  [cyan]/exit[/cyan]   Quit GroqCode\n\n"
                "[bold]How it works:[/bold]\n"
                "  GroqCode reads your files, runs shell commands, and edits code.\n"
                "  It will always ask permission before running commands or writing files.\n\n"
                "[bold]Project memory:[/bold]\n"
                "  Create [yellow]GROQCODE.md[/yellow] in your project root to give GroqCode\n"
                "  persistent context: conventions, architecture notes, team standards.",
                title="[bold]Help[/bold]",
                border_style="dim",
            )
        )

    # ── Input / Output ────────────────────────────────────────────────────────

    def get_input(self) -> str:
        self.console.print()
        return Prompt.ask("[bold green]You[/bold green]")

    def print_assistant(self, content: str) -> None:
        self.console.print()
        self.console.print(Rule("[bold blue]GroqCode[/bold blue]", style="blue"))
        self.console.print(Markdown(content))

    def print_info(self, message: str) -> None:
        self.console.print(f"[dim]{message}[/dim]")

    # ── Tool Display ──────────────────────────────────────────────────────────

    def print_tool_use(self, tool_name: str, args: Dict) -> None:
        """Show which tool is being invoked and its key argument."""
        icon = _TOOL_ICONS.get(tool_name, "🔧")

        detail_map = {
            "bash":           args.get("command", ""),
            "read_file":      args.get("path", ""),
            "write_file":     args.get("path", ""),
            "edit_file":      args.get("path", ""),
            "list_directory": args.get("path", "."),
            "glob_search":    args.get("pattern", ""),
            "grep_search":    args.get("pattern", ""),
            "web_fetch":      args.get("url", ""),
        }
        detail = detail_map.get(tool_name, "")
        self.console.print(f"\n{icon} [dim]{tool_name}[/dim]  [yellow]{detail}[/yellow]")

    def print_tool_result(self, tool_name: str, result: str, success: bool) -> None:
        """Show a preview of the tool result."""
        if not success:
            self.console.print(f"   [red]✗[/red] {result[:400]}")
            return

        # Truncate long results — the full content is in the LLM's context
        preview = result if len(result) <= 600 else result[:600] + f"\n   [dim]... ({len(result):,} chars)[/dim]"
        self.console.print(f"   [dim]{preview}[/dim]")

    # ── Permissions ───────────────────────────────────────────────────────────

    def ask_permission(self, tool_name: str, args: Dict) -> bool:
        """Prompt the user to approve a potentially risky tool call."""
        if tool_name == "bash":
            self.console.print(
                f"\n   [yellow]⚠  Run command?[/yellow]  [bold]{args.get('command', '')}[/bold]"
            )
        elif tool_name == "write_file":
            self.console.print(
                f"\n   [yellow]⚠  Create/overwrite file?[/yellow]  [bold]{args.get('path', '')}[/bold]"
            )
        elif tool_name == "edit_file":
            self.console.print(
                f"\n   [yellow]⚠  Edit file?[/yellow]  [bold]{args.get('path', '')}[/bold]"
            )

        return Confirm.ask("   [yellow]Allow?[/yellow]", default=True)

    # ── Spinner ───────────────────────────────────────────────────────────────

    @contextmanager
    def thinking_spinner(self):
        """Context manager that shows a spinner while the LLM is thinking."""
        with Live(
            Spinner("dots", text="[dim]Thinking...[/dim]", style="cyan"),
            console=self.console,
            refresh_per_second=12,
        ) as live:
            yield live
