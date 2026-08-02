import asyncio
import logging
import shutil
from pathlib import Path


logger = logging.getLogger(__name__)


class ProcessError(RuntimeError):
    def __init__(self, command: list[str], returncode: int, stdout: str, stderr: str):
        self.command = command
        self.returncode = returncode
        self.stdout = stdout
        self.stderr = stderr
        super().__init__(f"{command[0]} exited with status {returncode}")


async def run_command(command: list[str], cwd: Path, timeout: int = 120) -> str:
    logger.info("running command", extra={"command": command, "cwd": str(cwd)})
    executable = shutil.which(command[0])
    if executable is None:
        raise ProcessError(command, -1, "", f"Command was not found: {command[0]}")
    try:
        process = await asyncio.create_subprocess_exec(
            executable,
            *command[1:],
            cwd=str(cwd),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
    except OSError as exc:
        raise ProcessError(command, -1, "", str(exc)) from exc
    try:
        stdout_bytes, stderr_bytes = await asyncio.wait_for(process.communicate(), timeout=timeout)
    except asyncio.TimeoutError as exc:
        process.kill()
        await process.wait()
        raise ProcessError(command, -1, "", f"Timed out after {timeout}s") from exc
    stdout = stdout_bytes.decode("utf-8", errors="replace")
    stderr = stderr_bytes.decode("utf-8", errors="replace")
    if process.returncode != 0:
        logger.error(
            "command failed",
            extra={"command": command, "cwd": str(cwd), "returncode": process.returncode},
        )
        raise ProcessError(command, process.returncode or 1, stdout, stderr)
    return stdout
