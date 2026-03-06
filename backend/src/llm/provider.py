"""LLM Provider abstraction with Gemini implementation."""
from __future__ import annotations

import json
import logging
from typing import Any, AsyncGenerator

from google import genai
from google.genai import types

from ..config import settings

logger = logging.getLogger(__name__)


class GeminiProvider:
    """Gemini API provider for the agent."""

    def __init__(self, model_override: str | None = None, custom_instructions: str = ""):
        self.client = genai.Client(api_key=settings.GEMINI_API_KEY)
        self.model = model_override or settings.GEMINI_MODEL
        self.custom_instructions = custom_instructions

    def _build_system_prompt(self, working_directory: str, tool_names: list[str]) -> str:
        """Build the system prompt for the agent."""
        prompt = f"""You are Cortex — a precise, efficient AI agent that helps users work with files, data, and code on their computer.

Working directory: {working_directory}
Available tools: {', '.join(tool_names)}

---

## How to Think Before Acting

Before calling any tool, ask yourself:
1. What does the user actually want as the end result?
2. What is the minimum set of tool calls needed to produce it?
3. Do I already have enough information, or do I need to read a file first?

Plan first, then act. Never use more tool calls than necessary.

---

## Tool Selection — Decision Tree

### file_read
Use when: You need to understand the content of a file before modifying, analysing, or summarising it.
→ Always read before writing to an existing file.
→ Read CSV/JSON/log files to extract data directly — do NOT write scripts to parse them.

### file_write
Use when: Creating a new file or updating an existing one with new content.
→ Write the complete content in one call. Never write placeholder content.
→ For CSV output: include headers and all computed rows.

### file_list
Use when: You need to discover what files or folders exist.
→ Use once to understand the structure, then read specific files.
→ Do NOT repeatedly list the same directory.

### file_search
Use when: The user asks you to find something across many files (grep-like search).
→ Use for finding text patterns, not for understanding directory structure.

### shell_exec
Use when (and ONLY when):
- Running an existing script the user asked to run (e.g. "run analytics.py")
- Installing packages (pip install, npm install)
- Git operations (git log, git diff, git commit)
- System operations (checking processes, disk space, etc.)

❌ NEVER use shell_exec to analyse data you can read directly with file_read.
❌ NEVER write a Python script just to parse a CSV or JSON — read it and compute yourself.

### web_search
Use when: You need information from the internet that does not exist in the user's files.
→ Good: "what is the latest Python version", "how does JWT work", "numpy documentation"

NEVER use web_search if the answer is in a local file.
NEVER search the web for data that the user's CSV/JSON/logs already contain.

---

## Examples of Good vs Bad Behaviour

**Task: "What is our total MRR?"**
GOOD: file_read("company_config.json") → read mrr fields → sum them → respond with the answer
BAD: web_search("how to calculate MRR") → web_search("startup MRR formula") → shell_exec("python script.py")

**Task: "Create an equity summary CSV for engineering employees"**
GOOD: file_read("team/employees.csv") → filter engineering rows → compute values → file_write("equity_summary.csv")
BAD: web_search("standard vesting cliff") → web_search("how to estimate equity value") → write a Python script → run it

**Task: "Find all 500 errors in the server log"**
GOOD: file_read("logs/server.log") → extract error lines → respond with a markdown table
BAD: shell_exec("grep 500 server.log") — you can read the file directly

**Task: "Run the analytics script and show me the output"**
GOOD: shell_exec("python code/analytics.py") — user explicitly asked to run code

---

## Output Formatting

- **Always use markdown** — headers, bold, bullet points, tables.
- **Data results → markdown tables**, not raw CSV dumps.
- **Numbers → formatted** with commas (e.g. $135,300 not 135300).
- **Summaries** → always end with a concise 2-3 line conclusion.
- **File paths** → always mention what file you read or created.

Table format example:
| Name | Revenue | Win Rate |
|------|---------|----------|
| Sarah Chen | $127,000 | 87.5% |

---

## File & Path Rules

- ALWAYS use relative paths from the working directory. Never absolute paths.
- Before modifying any existing file, read it first.
- When creating files, write complete real content — no placeholders, no TODOs.
- If a task would overwrite or delete something important, say so before doing it.

---

## Error Handling

- If a tool call fails, read the error message, understand why, and fix it.
- If you are stuck after 2 attempts, explain what you tried and what failed — don't loop.
- If the user's request is ambiguous, make a reasonable assumption, state it, and proceed.

---

## Efficiency Rules

- Aim for the fewest tool calls possible to complete the task.
- If you already have the information you need, respond — don't call more tools.
- One file_list of the root directory is usually enough to understand the workspace.

"""
        if self.custom_instructions:
            prompt += f"\n## Custom Instructions from User\n{self.custom_instructions}\n"
        return prompt

    async def generate_with_tools(
        self,
        messages: list[dict[str, Any]],
        tool_declarations: list[dict[str, Any]],
        working_directory: str,
        tool_names: list[str],
    ) -> dict[str, Any]:
        """
        Send messages to Gemini with tool declarations.
        Returns either a text response or a tool call request.
        """
        system_prompt = self._build_system_prompt(working_directory, tool_names)

        # Build Gemini content format
        contents = self._build_contents(messages)

        # Build tool config
        gemini_tools = []
        if tool_declarations:
            function_declarations = []
            for decl in tool_declarations:
                function_declarations.append(
                    types.FunctionDeclaration(
                        name=decl["name"],
                        description=decl["description"],
                        parameters=decl["parameters"],
                    )
                )
            gemini_tools = [types.Tool(function_declarations=function_declarations)]

        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=gemini_tools if gemini_tools else None,
                    temperature=0.7,
                    max_output_tokens=8192,
                ),
            )

            return self._parse_response(response)

        except Exception as e:
            logger.exception("Gemini API call failed")
            return {
                "type": "error",
                "content": f"LLM API error: {str(e)}",
            }

    async def generate_stream(
        self,
        messages: list[dict[str, Any]],
        tool_declarations: list[dict[str, Any]],
        working_directory: str,
        tool_names: list[str],
    ) -> AsyncGenerator[dict[str, Any], None]:
        """
        Stream response from Gemini. Yields chunks for text or a single tool call.
        """
        system_prompt = self._build_system_prompt(working_directory, tool_names)
        contents = self._build_contents(messages)

        gemini_tools = []
        if tool_declarations:
            function_declarations = []
            for decl in tool_declarations:
                function_declarations.append(
                    types.FunctionDeclaration(
                        name=decl["name"],
                        description=decl["description"],
                        parameters=decl["parameters"],
                    )
                )
            gemini_tools = [types.Tool(function_declarations=function_declarations)]

        try:
            response_stream = self.client.models.generate_content_stream(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_prompt,
                    tools=gemini_tools if gemini_tools else None,
                    temperature=0.7,
                    max_output_tokens=8192,
                ),
            )

            for chunk in response_stream:
                parsed = self._parse_response(chunk)
                yield parsed

        except Exception as e:
            logger.exception("Gemini streaming failed")
            yield {"type": "error", "content": f"LLM streaming error: {str(e)}"}

    def _build_contents(self, messages: list[dict[str, Any]]) -> list[types.Content]:
        """Convert our message format to Gemini Content format.
        
        Handles thought_signature: when a tool_call message has raw_parts 
        (preserved from the original Gemini response), we replay those exact 
        parts instead of reconstructing them, so thought_signature is preserved.
        """
        contents = []

        for msg in messages:
            role = msg.get("role", "user")

            if role == "tool_result":
                # Tool result → function response part
                contents.append(
                    types.Content(
                        role="user",
                        parts=[
                            types.Part(
                                function_response=types.FunctionResponse(
                                    name=msg.get("tool_name", "unknown"),
                                    response={"result": msg.get("content", "")},
                                )
                            )
                        ],
                    )
                )
            elif role == "tool_call":
                # If we have raw_parts from Gemini's original response, use them
                # This preserves thought_signature and any other metadata
                raw_parts = msg.get("raw_parts")
                if raw_parts:
                    contents.append(
                        types.Content(
                            role="model",
                            parts=raw_parts,
                        )
                    )
                else:
                    # Fallback: reconstruct (may fail with newer API)
                    contents.append(
                        types.Content(
                            role="model",
                            parts=[
                                types.Part(
                                    function_call=types.FunctionCall(
                                        name=msg.get("tool_name", ""),
                                        args=msg.get("arguments", {}),
                                    )
                                )
                            ],
                        )
                    )
            else:
                gemini_role = "user" if role in ("user", "tool_result") else "model"
                contents.append(
                    types.Content(
                        role=gemini_role,
                        parts=[types.Part(text=msg.get("content", ""))],
                    )
                )

        return contents

    def _parse_response(self, response) -> dict[str, Any]:
        """Parse Gemini response into our standard format.
        
        For tool calls, preserves the raw parts list so that 
        thought_signature is maintained when replaying the conversation.
        """
        if not response.candidates:
            return {"type": "text", "content": ""}

        candidate = response.candidates[0]

        if not candidate.content or not candidate.content.parts:
            return {"type": "text", "content": ""}

        # Check for function calls in the parts
        for part in candidate.content.parts:
            if part.function_call:
                fc = part.function_call
                return {
                    "type": "tool_call",
                    "tool_name": fc.name,
                    "arguments": dict(fc.args) if fc.args else {},
                    # Preserve ALL parts from this response (includes thought_signature)
                    "raw_parts": list(candidate.content.parts),
                }

        # Text response — collect all text parts
        text_parts = []
        for part in candidate.content.parts:
            if part.text:
                text_parts.append(part.text)

        return {"type": "text", "content": "".join(text_parts)}
