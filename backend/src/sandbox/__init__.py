"""Docker sandbox for safe shell command execution.

Provides an isolated Docker container per working directory.
Falls back gracefully to host execution if Docker is unavailable.

Container lifecycle:
- Containers are REUSED across sessions (no --rm flag)
- On disconnect: reset_container() cleans temp files, pip caches, etc.
- On shutdown: stop_container() stops running containers (auto-restart next boot)
- ensure_container() restarts a stopped container instead of recreating it

NOTE: Uses asyncio.to_thread(subprocess.run) instead of asyncio.create_subprocess_exec
because uvicorn on Windows uses SelectorEventLoop which does NOT support async subprocesses.
"""
from __future__ import annotations

import asyncio
import logging
import subprocess
from pathlib import Path

logger = logging.getLogger(__name__)

# The base image to use for the sandbox.
# Build once: docker build -f Dockerfile.sandbox -t cortex-sandbox:latest .
SANDBOX_IMAGE = "cortex-sandbox:latest"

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
    Ensure a sandbox container exists and is running for the given working directory.
    
    Logic:
    1. If container is running → reuse it (instant)
    2. If container exists but is stopped → restart it (fast, ~1s)
    3. If container doesn't exist → create a new one (~5s)
    
    No --rm flag — containers persist across sessions for fast restarts.
    """
    if not is_docker_available():
        logger.warning("Docker not available — falling back to host execution")
        return None

    name = _container_name(working_dir)

    # Check if container exists (running or stopped)
    check = await asyncio.to_thread(
        subprocess.run,
        ["docker", "inspect", "--format", "{{.State.Status}}", name],
        capture_output=True, text=True,
    )
    
    if check.returncode == 0:
        status = check.stdout.strip()
        if status == "running":
            logger.debug(f"Reusing running container: {name}")
            return name
        elif status in ("exited", "created", "paused"):
            # Restart existing container — much faster than creating new
            logger.info(f"Restarting stopped container: {name}")
            restart = await asyncio.to_thread(
                subprocess.run,
                ["docker", "start", name],
                capture_output=True, text=True,
            )
            if restart.returncode == 0:
                logger.info(f"Container restarted: {name}")
                return name
            else:
                # Failed to restart — remove and recreate
                logger.warning(f"Failed to restart, removing: {restart.stderr.strip()}")
                await asyncio.to_thread(
                    subprocess.run,
                    ["docker", "rm", "-f", name],
                    capture_output=True, text=True,
                )

    # Create new container (no --rm so it persists for reuse)
    logger.info(f"Creating sandbox container: {name}")
    try:
        workdir_path = Path(working_dir)
        mount_src = str(workdir_path).replace("\\", "/")
        # Windows Docker Desktop: drive letters need /c/ format
        if len(mount_src) > 1 and mount_src[1] == ":":
            drive = mount_src[0].lower()
            mount_src = f"/{drive}{mount_src[2:]}"

        result = await asyncio.to_thread(
            subprocess.run,
            [
                "docker", "run", "-d",
                "--name", name,
                "-v", f"{mount_src}:/workspace",
                "-w", "/workspace",
                "--memory", "512m",
                "--cpus", "1",
                "--network", "none",
                SANDBOX_IMAGE,
                "tail", "-f", "/dev/null",
            ],
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            logger.error(f"Failed to create container: {result.stderr.strip()}")
            return None

        logger.info(f"Container created: {name}")
        return name

    except Exception as e:
        logger.error(f"Error creating container: {e}")
        return None


async def reset_container(working_dir: str) -> None:
    """
    Clean up a container's state WITHOUT destroying it.
    
    Removes temp files, pip caches, __pycache__, and other session artifacts
    so the next session starts clean — but the container itself stays alive
    with all pre-installed packages intact. Much faster than stop + recreate.
    """
    name = _container_name(working_dir)
    try:
        cleanup_cmd = (
            "rm -rf /tmp/* /root/.cache/pip /root/__pycache__ "
            "/workspace/__pycache__ /workspace/*.pyc "
            "/workspace/calculate_mrr.py 2>/dev/null; "
            "echo 'sandbox_reset_ok'"
        )
        result = await asyncio.to_thread(
            subprocess.run,
            ["docker", "exec", name, "bash", "-c", cleanup_cmd],
            capture_output=True, text=True,
            timeout=5,
        )
        if result.returncode == 0:
            logger.info(f"Container reset (cleanup done): {name}")
        else:
            logger.debug(f"Container reset skipped (not running): {name}")
    except Exception as e:
        logger.debug(f"Container reset failed (ok): {e}")


async def exec_in_container(
    container_name: str,
    command: str,
    timeout: int = 30,
) -> tuple[int, str, str]:
    """
    Execute a command inside the sandbox container.

    Uses asyncio.to_thread() — works on Windows SelectorEventLoop.
    """
    try:
        result = await asyncio.to_thread(
            subprocess.run,
            ["docker", "exec", container_name, "bash", "-c", command],
            capture_output=True, text=True,
            timeout=timeout,
        )
        return result.returncode, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return -1, "", f"Command timed out after {timeout}s"
    except Exception as e:
        logger.error(f"exec_in_container failed: {e}")
        return -1, "", str(e)


async def stop_container(working_dir: str) -> None:
    """Stop the sandbox container (keeps it for fast restart later)."""
    name = _container_name(working_dir)
    try:
        await asyncio.to_thread(
            subprocess.run,
            ["docker", "stop", name],
            capture_output=True, text=True,
        )
        logger.info(f"Stopped container: {name}")
    except Exception as e:
        logger.warning(f"Failed to stop container {name}: {e}")
