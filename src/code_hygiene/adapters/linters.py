"""Optional linter, typechecker, formatter, and test adapters."""

from __future__ import annotations

from dataclasses import dataclass
from collections.abc import Sequence
import shutil
import subprocess


@dataclass(frozen=True)
class ToolResult:
    name: str
    status: str
    returncode: int | None
    stdout: str = ""
    stderr: str = ""


def run_optional_tool(name: str, args: Sequence[str], *, cwd: str | None = None) -> ToolResult:
    """Run an explicit-skill tool only when available.

    Hook code must not import this module; these adapters are for visible skill
    runs where slow external tools are acceptable.
    """

    executable = shutil.which(name)
    if executable is None:
        return ToolResult(name=name, status="skipped", returncode=None)
    completed = subprocess.run(
        [executable, *args],
        cwd=cwd,
        check=False,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
    )
    return ToolResult(
        name=name,
        status="passed" if completed.returncode == 0 else "failed",
        returncode=completed.returncode,
        stdout=completed.stdout,
        stderr=completed.stderr,
    )

