"""
The agentic loop — the brain of GroqCode.

Flow for each user message:
  1. Append user message to conversation history
  2. Call Groq LLM with the full history + tool definitions
  3. If the response contains tool_calls → execute them, append results, go to 2
  4. If the response is a plain text message → display it, wait for next input

This loop repeats up to ITERATION_LIMIT times per user turn to prevent
runaway tool chains. The user can interrupt at any point with Ctrl+C.
"""

import json
import os
from pathlib import Path
from typing import List, Dict

from agent.llm import LLMClient
from agent.memory import load_project_memory
from tools.registry import execute_tool
from ui.terminal import TerminalUI, PERMISSION_REQUIRED

ITERATION_LIMIT = 25  # max LLM calls per user turn

SYSTEM_PROMPT = """\
You are GroqCode, an expert AI coding assistant running in the terminal.
You help developers with software engineering tasks: writing, reading, editing,
debugging, and understanding code across entire codebases.

You have access to tools that let you:
- Read, write, and edit files
- Run shell commands (bash)
- Search for files by name (glob) and content (grep)
- List directory contents
- Fetch web pages (documentation, error solutions)

## Working style:
1. Always READ a file before modifying it — understand before changing.
2. Prefer edit_file for targeted changes; use write_file for new files or full rewrites.
3. Run tests after making changes to verify correctness.
4. Keep responses concise. Explain what you did, not what you're about to do.
5. If something is unclear, ask before acting.

## Tool use:
- Chain tools naturally: read → understand → edit → verify
- When bash commands fail, read the error carefully before retrying
- Limit output to what's relevant — don't dump entire files unnecessarily
{memory}
"""


class AgentLoop:
    def __init__(self, api_key: str, model: str, cwd: Path, ui: TerminalUI):
        self.llm = LLMClient(api_key=api_key, model=model)
        self.cwd = cwd
        self.ui = ui
        self.history: List[Dict] = []

        # Inject project memory into system prompt
        memory = load_project_memory(cwd)
        self.history.append({
            "role": "system",
            "content": SYSTEM_PROMPT.format(memory=memory),
        })

    # ── Public interface ──────────────────────────────────────────────────────

    def run(self) -> None:
        """Main REPL — reads user input and runs the agent loop."""
        while True:
            try:
                user_input = self.ui.get_input().strip()
            except (KeyboardInterrupt, EOFError):
                self.ui.print_info("\nGoodbye!")
                break

            if not user_input:
                continue

            if self._handle_command(user_input):
                continue

            self.history.append({"role": "user", "content": user_input})
            self._agent_step()

    # ── Slash commands ────────────────────────────────────────────────────────

    def _handle_command(self, text: str) -> bool:
        """Handle built-in slash commands. Returns True if handled."""
        cmd = text.lower()

        if cmd in ("/exit", "/quit", "exit", "quit"):
            self.ui.print_info("Goodbye!")
            raise SystemExit(0)

        if cmd == "/clear":
            system_msg = self.history[0]
            self.history = [system_msg]
            self.ui.print_info("Conversation cleared.")
            return True

        if cmd == "/help":
            self.ui.show_help()
            return True

        return False

    # ── Agentic loop ──────────────────────────────────────────────────────────

    def _agent_step(self) -> None:
        """
        Run the LLM → tool execution loop for one user turn.
        Continues until the model produces a plain text response (no tool calls).
        """
        for iteration in range(ITERATION_LIMIT):
            # Call the LLM
            with self.ui.thinking_spinner():
                response = self.llm.chat(self.history)

            message = response.choices[0].message

            # Serialize the assistant message for history
            assistant_entry: Dict = {
                "role": "assistant",
                "content": message.content or "",
            }
            if message.tool_calls:
                assistant_entry["tool_calls"] = [
                    {
                        "id": tc.id,
                        "type": "function",
                        "function": {
                            "name": tc.function.name,
                            "arguments": tc.function.arguments,
                        },
                    }
                    for tc in message.tool_calls
                ]
            self.history.append(assistant_entry)

            # No tool calls → final text response, we're done
            if not message.tool_calls:
                if message.content:
                    self.ui.print_assistant(message.content)
                return

            # Execute each tool call
            for tool_call in message.tool_calls:
                tool_name = tool_call.function.name

                try:
                    args = json.loads(tool_call.function.arguments)
                except json.JSONDecodeError:
                    args = {}

                # Show the tool invocation
                self.ui.print_tool_use(tool_name, args)

                # Ask permission for risky tools
                if tool_name in PERMISSION_REQUIRED:
                    if not self.ui.ask_permission(tool_name, args):
                        result = "User denied this action. Try a different approach."
                        self.ui.print_tool_result(tool_name, result, success=False)
                        self.history.append({
                            "role": "tool",
                            "tool_call_id": tool_call.id,
                            "content": result,
                        })
                        continue

                # Run the tool
                result, success = execute_tool(tool_name, args, self.cwd)
                self.ui.print_tool_result(tool_name, result, success=success)

                self.history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": result,
                })

        # Reached iteration limit
        self.ui.print_info(
            f"[Reached {ITERATION_LIMIT}-step limit. "
            "Try breaking the task into smaller steps.]"
        )
