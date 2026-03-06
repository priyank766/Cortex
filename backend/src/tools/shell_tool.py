"""Shell command execution tool — routes through Docker sandbox when available."""
from __future__ import annotations

import asyncio
import logging
import platform
from typing import Any

from .base import Tool, ToolContext, ToolResult
from ..sandbox import is_docker_available, ensure_container, exec_in_container

logger = logging.getLogger(__name__)


class ShellExecuteTool(Tool):
    name = "shell_exec"
    description = (
        "Execute a shell command in the working directory. "
        "When Docker is available, commands run in an isolated sandbox container "
        "with the working directory mounted. Otherwise runs on the host system. "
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
        timeout = int(arguments.get("timeout", 30))

        logger.info(f"Executing shell command: {command!r}")

        # Try Docker sandbox first
        if is_docker_available():
            # Emit status so user sees sandbox lifecycle in chat
            if context.event_callback:
                await context.event_callback("sandbox_status", {
                    "message": "🐳 Checking sandbox container...",
                    "state": "checking",
                })
            return await self._exec_docker(command, timeout, context)

        # Fallback: host execution
        logger.info("Docker unavailable — executing on host")
        if context.event_callback:
            await context.event_callback("sandbox_status", {
                "message": " Docker unavailable — running on host",
                "state": "host",
            })
        return await self._exec_host(command, timeout, context)

    async def _exec_docker(self, command: str, timeout: int, context: ToolContext) -> ToolResult:
        """Execute command inside Docker sandbox container."""
        container = await ensure_container(context.working_directory)
        if container is None:
            logger.warning("Could not start Docker container — falling back to host")
            if context.event_callback:
                await context.event_callback("sandbox_status", {
                    "message": " Sandbox start failed — running on host",
                    "state": "host",
                })
            return await self._exec_host(command, timeout, context)

        if context.event_callback:
            await context.event_callback("sandbox_status", {
                "message": f" Sandbox ready — {container}",
                "state": "ready",
                "container": container,
            })

        returncode, stdout, stderr = await exec_in_container(container, command, timeout)

        parts = []
        parts.append("🐳 Running in Docker sandbox")
        if stdout.strip():
            parts.append(stdout.strip())
        if stderr.strip():
            parts.append(f"[STDERR]\n{stderr.strip()}")
        parts.append(f"\n[Exit code: {returncode}]")
        output = "\n".join(parts)

        if len(output) > 30_000:
            output = output[:30_000] + "\n\n... [Output truncated at 30000 chars]"

        return ToolResult(
            output=output,
            is_error=returncode != 0,
            metadata={"exit_code": returncode, "command": command, "sandboxed": True},
        )

    async def _exec_host(self, command: str, timeout: int, context: ToolContext) -> ToolResult:
        """Execute command on host system (fallback)."""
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
                stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=timeout)
            except asyncio.TimeoutError:
                process.kill()
                return ToolResult(output=f"Command timed out after {timeout}s", is_error=True)

            stdout_str = stdout.decode("utf-8", errors="replace").strip()
            stderr_str = stderr.decode("utf-8", errors="replace").strip()
            exit_code = process.returncode

            parts = []
            parts.append("Running on host (Docker unavailable)")
            if stdout_str:
                parts.append(stdout_str)
            if stderr_str:
                parts.append(f"[STDERR]\n{stderr_str}")
            parts.append(f"\n[Exit code: {exit_code}]")
            output = "\n".join(parts)

            if len(output) > 30_000:
                output = output[:30_000] + "\n\n... [Output truncated at 30000 chars]"

            return ToolResult(
                output=output,
                is_error=exit_code != 0,
                metadata={"exit_code": exit_code, "command": command, "sandboxed": False},
            )

        except Exception as e:
            logger.exception("shell_exec failed")
            return ToolResult(output=f"Error executing command: {e}", is_error=True)
