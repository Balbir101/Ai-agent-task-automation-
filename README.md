# Task-Automation Agent

A minimal, real tool-calling agent built on Google's Gemini API (free tier).
You give it a task in plain English, and it decides which tools to use
(reading/writing files, running shell commands, hitting APIs) to get it done.

## Setup

```bash
python3 -m pip install -r requirements.txt
cp .env.example .env
# then edit .env and add your real GEMINI_API_KEY
```

Get a free API key at https://aistudio.google.com/apikey — no credit card
required. The free tier gives you a generous daily request quota on
`gemini-2.5-flash`, the default model here.

## Run

```bash
python agent.py
```

Then type a task, e.g.:

```
Task: List the files in the current directory and write their names to a file called manifest.txt
```

You'll see the agent's reasoning, each tool call it makes, and the result of
each tool call, followed by a final summary.

## How it works

- `agent.py` — the core loop: send messages to Claude, run any tools it
  requests, feed results back, repeat until done.
- `tools.py` — the actual tool implementations plus the JSON schemas that
  tell Claude what tools exist and what arguments they take.

## Adding a new tool

1. Write a plain Python function in `tools.py`.
2. Add a schema for it to `TOOL_SCHEMAS` (name, description, input_schema).
3. Register it in `TOOL_FUNCTIONS`.

That's it — the agent loop doesn't need to change.

## Safety notes

- `run_shell` executes arbitrary shell commands. Only use this agent in
  environments where that's acceptable (e.g. a sandbox or your own machine),
  and review what it's about to do for sensitive tasks.
- `MAX_TURNS` in `agent.py` caps how many back-and-forth tool cycles can
  happen, so a confused agent can't loop forever and burn API credits.

## Ideas for extending this

- Add a `search_web` tool (e.g. wrapping a search API)
- Add memory: save conversation history to disk and reload it on startup
- Add a `confirm_before_running` flag so destructive tools (like `run_shell`
  or `write_file`) ask for a yes/no before executing
- Swap in a different model provider by changing how `run_agent` calls out —
  the tool-calling structure works similarly across most providers
