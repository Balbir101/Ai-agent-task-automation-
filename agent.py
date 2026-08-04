"""
A minimal but real tool-calling agent using Google's Gemini API (free tier).

How it works:
  1. You give the agent a task in plain English.
  2. It sends that to Gemini along with a list of tools it's allowed to use.
  3. If Gemini wants to use a tool, we run that tool locally and send the
     result back to Gemini.
  4. This repeats until Gemini gives a final answer with no more tool calls.

Run it:
    export GEMINI_API_KEY=AIza...
    python3 agent.py
"""

import os
from dotenv import load_dotenv
from google import genai
from google.genai import types

from tools import TOOL_DECLARATIONS, TOOL_FUNCTIONS

load_dotenv()

MODEL = os.environ.get("AGENT_MODEL", "gemini-flash-latest")
MAX_TURNS = 15  # safety limit so the agent can't loop forever

SYSTEM_PROMPT = """You are a task-automation agent. You have access to tools for
reading/writing files, listing directories, making HTTP requests, and running
shell commands. Use them as needed to complete the user's task. Be efficient:
don't call tools you don't need. When you're done, give a clear, concise
summary of what you did."""


def build_gemini_tool() -> types.Tool:
    """Convert our provider-agnostic tool declarations into a Gemini Tool."""
    function_declarations = [
        types.FunctionDeclaration(
            name=decl["name"],
            description=decl["description"],
            parameters_json_schema=decl["parameters"],
        )
        for decl in TOOL_DECLARATIONS
    ]
    return types.Tool(function_declarations=function_declarations)


def get_client() -> genai.Client:
    return genai.Client(api_key=os.environ.get("GEMINI_API_KEY"))


def run_agent(task: str, verbose: bool = True) -> str:
    client = get_client()
    tool = build_gemini_tool()

    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[tool],
        # We handle tool execution ourselves so we can log each step.
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
    )

    contents = [types.Content(role="user", parts=[types.Part(text=task)])]

    for turn in range(MAX_TURNS):
        response = client.models.generate_content(
            model=MODEL,
            contents=contents,
            config=config,
        )

        function_calls = response.function_calls or []

        if response.text and verbose:
            print(f"\n[Gemini]: {response.text}")

        # If Gemini didn't ask for any tools, we're done
        if not function_calls:
            return response.text or ""

        # Add the model's turn (including its function call parts) to history
        contents.append(response.candidates[0].content)

        # Run every requested tool and feed results back as function_response parts
        response_parts = []
        for call in function_calls:
            tool_name = call.name
            tool_input = dict(call.args) if call.args else {}

            if verbose:
                print(f"[tool call]: {tool_name}({tool_input})")

            func = TOOL_FUNCTIONS.get(tool_name)
            result = func(tool_input) if func else f"Unknown tool: {tool_name}"

            if verbose:
                preview = result if len(result) < 300 else result[:300] + "..."
                print(f"[tool result]: {preview}")

            response_parts.append(
                types.Part.from_function_response(
                    name=tool_name,
                    response={"result": result},
                )
            )

        contents.append(types.Content(role="user", parts=response_parts))

    return "Reached max turns without finishing. Consider raising MAX_TURNS."


if __name__ == "__main__":
    print("Simple task-automation agent (powered by Gemini). Type 'exit' to quit.\n")
    while True:
        task = input("Task: ").strip()
        if task.lower() in ("exit", "quit"):
            break
        result = run_agent(task)
        print(f"\n=== Final result ===\n{result}\n")
