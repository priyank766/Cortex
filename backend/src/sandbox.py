"""Docker sandbox for safe shell command execution.

Provides an isolated Docker container per working directory.
Falls back gracefully to host execution if Docker is unavailable.
"""
from __future__ import annotations

import asyncio
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

# The base image to use for the sandbox
SANDBOX_IMAGE = "python:3.12-slim"

# Container name prefix
CONTAINER_PREFIX = "cortex-sandbox-"


def _container_name(working_dir: str) -> str:
    """Generate a stable container name from the working directory."""
    safe = working_dir.replace("\\", "-").replace("/", "-").replace(":", "").strip("-")
    return f"{CONTAINER_PREFIX}{safe[-40:]}"


def is_docker_available() -> bool:
    """Quick check if Docker daemon is reachable."""
    try:
        result = subprocess.run(
            ["docker", "info"],
            capture_output=True,
            timeout=3,
        )
        return result.returncode == 0
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return False


async def ensure_container(working_dir: str) -> str | None:
    """
    Ensure a sandbox container exists for the given working directory.
    Returns the container name, or None if Docker is unavailable.
    """
    if not is_docker_available():
        logger.warning("Docker not available — falling back to host execution")
        return None

    name = _container_name(working_dir)

    # Check if already running
    check = await asyncio.create_subprocess_exec(
        "docker", "inspect", "--format", "{{.State.Running}}", name,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    stdout, _ = await check.communicate()
    if check.returncode == 0 and stdout.strip() == b"true":
        logger.debug(f"Reusing existing container: {name}")
        return name

    # Pull image if needed and start container
    logger.info(f"Starting sandbox container: {name}")
    try:
        # Convert Windows path to Docker-compatible format
        workdir_path = Path(working_dir)
        mount_src = str(workdir_path).replace("\\", "/")
        # For Windows Docker Desktop, drive letters need /c/ format
        if len(mount_src) > 1 and mount_src[1] == ":":
            drive = mount_src[0].lower()
            mount_src = f"/{drive}{mount_src[2:]}"

        proc = await asyncio.create_subprocess_exec(
            "docker", "run", "-d",
            "--name", name,
            "--rm",  # auto-cleanup on stop
            "-v", f"{mount_src}:/workspace",
            "-w", "/workspace",
            "--memory", "512m",         # memory limit
            "--cpus", "1",              # cpu limit
            "--network", "none",        # no network access (security)
            SANDBOX_IMAGE,
            "tail", "-f", "/dev/null",  # keep alive
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        stdout, stderr = await proc.communicate()
        if proc.returncode != 0:
            logger.error(f"Failed to start container: {stderr.decode()}")
            return None

        logger.info(f"Container started: {name}")
        return name

    except Exception as e:
        logger.error(f"Error starting container: {e}")
        return None


async def exec_in_container(
    container_name: str,
    command: str,
    timeout: int = 30,
) -> tuple[int, str, str]:
    """
    Execute a command inside the sandbox container.
    Returns (returncode, stdout, stderr).
    """
    proc = await asyncio.create_subprocess_exec(
        "docker", "exec", container_name,
        "bash", "-c", command,
        stdout=asyncio.subprocess.PIPE,
        stderr=asyncio.subprocess.PIPE,
    )
    try:
        stdout, stderr = await asyncio.wait_for(proc.communicate(), timeout=timeout)
        return proc.returncode, stdout.decode("utf-8", errors="replace"), stderr.decode("utf-8", errors="replace")
    except asyncio.TimeoutError:
        proc.kill()
        return -1, "", f"Command timed out after {timeout}s"


async def stop_container(working_dir: str) -> None:
    """Stop and remove the sandbox container for a working directory."""
    name = _container_name(working_dir)
    try:
        proc = await asyncio.create_subprocess_exec(
            "docker", "stop", name,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await proc.communicate()
        logger.info(f"Stopped container: {name}")
    except Exception as e:
        logger.warning(f"Failed to stop container {name}: {e}")
