"""Shell command execution tool with approval requirement."""
from __future__ import annotations

import asyncio
import logging
import platform
from typing import Any

from .base import Tool, ToolContext, ToolResult

logger = logging.getLogger(__name__)


class ShellExecuteTool(Tool):
    name = "shell_exec"
    description = (
        "Execute a shell command in the working directory. "
        "The command runs in the system shell (PowerShell on Windows, bash on Linux/Mac). "
        "IMPORTANT: This tool requires user approval before execution. "
        "Use this for running scripts, installing packages, compiling code, etc."
    )
    parameters = {
        "type": "object",
        "properties": {
            "command": {
                "type": "string",
                "description": "The shell command to execute",
            },
            "timeout": {
                "type": "integer",
                "description": "Timeout in seconds. Default: 30.",
            },
        },
        "required": ["command"],
    }
    requires_approval = True  # ALWAYS ask before running commands

    async def execute(self, arguments: dict[str, Any], context: ToolContext) -> ToolResult:
        command = arguments["command"]
        timeout = arguments.get("timeout", 30)

        logger.info(f"Executing shell command: {command}")

        try:
            is_windows = platform.system() == "Windows"

            if is_windows:
                process = await asyncio.create_subprocess_exec(
                    "powershell", "-Command", command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=context.working_directory,
                )
            else:
                process = await asyncio.create_subprocess_shell(
                    command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=context.working_directory,
                )

            try:
                stdout, stderr = await asyncio.wait_for(
                    process.communicate(), timeout=timeout
                )
            except asyncio.TimeoutError:
                process.kill()
                return ToolResult(
                    output=f"Command timed out after {timeout}s: {command}",
                    is_error=True,
                )

            stdout_str = stdout.decode("utf-8", errors="replace").strip()
            stderr_str = stderr.decode("utf-8", errors="replace").strip()
            exit_code = process.returncode

            # Build output
            parts = []
            if stdout_str:
                parts.append(stdout_str)
            if stderr_str:
                parts.append(f"[STDERR]\n{stderr_str}")
            parts.append(f"\n[Exit code: {exit_code}]")

            output = "\n".join(parts)

            # Truncate very long output
            if len(output) > 30_000:
                output = output[:30_000] + f"\n\n... [Output truncated at 30000 chars]"

            return ToolResult(
                output=output,
                is_error=exit_code != 0,
                metadata={"exit_code": exit_code, "command": command},
            )

        except Exception as e:
            logger.exception("shell_exec failed")
            return ToolResult(output=f"Error executing command: {e}", is_error=True)
