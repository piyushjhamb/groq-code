# GroqCode Project Memory

This file is automatically loaded by GroqCode at session start.
Edit it to give GroqCode persistent context about your project.

## Project Overview
GroqCode — an open-source CLI coding assistant powered by Groq + Llama 3.

## Architecture
- `main.py` — CLI entry point, loads .env, starts the agent
- `agent/loop.py` — Core agentic loop (LLM ↔ tool calls)
- `agent/llm.py` — Groq API client + tool definitions
- `agent/memory.py` — Loads this GROQCODE.md into system prompt
- `tools/` — Tool implementations: file_ops, search, bash, web
- `ui/terminal.py` — Rich terminal UI (display, permissions, spinner)

## Conventions
- All tool functions accept `cwd: Path` as a keyword argument
- Tools return plain strings; errors are caught and returned (not raised) to the LLM
- New tools: implement in tools/, add to TOOL_MAP in tools/registry.py, add definition in agent/llm.py

## Models with tool-calling support (Groq)
- llama-3.3-70b-versatile (recommended)
- llama-3.1-70b-versatile
- mixtral-8x7b-32768
