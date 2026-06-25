"""Quiet PostToolUse hook entrypoint."""

from __future__ import annotations

from dataclasses import dataclass
import hashlib
import importlib
import os
from pathlib import Path
import re
import sys
import time
from typing import Any, Iterable, Mapping, TextIO

from code_hygiene.hook.io import read_json_stdin
from code_hygiene.state.paths import find_git_root
from code_hygiene.state.writer import JsonlStateWriter, base_context

SOURCE_EXTENSIONS = {
    ".c",
    ".cc",
    ".cpp",
    ".cs",
    ".css",
    ".go",
    ".h",
    ".hpp",
    ".java",
    ".js",
    ".jsx",
    ".kt",
    ".m",
    ".mm",
    ".php",
    ".py",
    ".rb",
    ".rs",
    ".swift",
    ".ts",
    ".tsx",
}


@dataclass(frozen=True)
class HookResult:
    observations: int
    pending: int
    files_considered: int
    elapsed_ms: float
    status: str


def main(
    argv: list[str] | None = None,
    *,
    stdin: TextIO | None = None,
    stdout: TextIO | None = None,
    stderr: TextIO | None = None,
    env: Mapping[str, str] | None = None,
) -> int:
    """Run the hook quietly and return a process exit code."""

    del argv, stdout, stderr
    values = env if env is not None else os.environ
    payload = read_json_stdin(stdin or sys.stdin)
    run_hook(payload, env=values)
    return 0


def run_hook(payload: Mapping[str, Any], *, env: Mapping[str, str] | None = None) -> HookResult:
    started = time.perf_counter()
    values = env if env is not None else os.environ
    cwd = _hook_cwd(payload, values)
    repo_root = find_git_root(cwd)
    event = _event_name(payload)
    tool = _tool_name(payload)
    context = base_context(
        host=_host(values),
        event=event,
        tool=tool,
        repo_root=repo_root,
        session_id=_string(payload.get("session_id") or payload.get("sessionId")),
    )
    writer = JsonlStateWriter.from_environment(repo_root=repo_root, env=values)

    observations = _observations_from_payload(payload)
    files = _changed_source_files(payload, repo_root)
    written_observations = 0
    pending = 0
    status = "ok"

    try:
        if observations:
            for observation in observations:
                writer.write_observation({**context, **observation})
                written_observations += 1
        elif files:
            scanner = _load_scanner()
            if scanner is None:
                for file_path in files:
                    writer.write_pending(
                        {
                            **context,
                            "file": file_path,
                            "severity": "info",
                            "confidence": 0.0,
                            "message": "scanner unavailable; queued for explicit scan",
                            "reason": "scanner_unavailable",
                            "content_hash": _file_hash(repo_root / file_path),
                        }
                    )
                    pending += 1
                status = "pending"
            else:
                for file_path in files:
                    for observation in scanner(repo_root / file_path):
                        writer.write_observation(
                            {**context, **_observation_mapping(observation, repo_root=repo_root)}
                        )
                        written_observations += 1
                if written_observations == 0:
                    status = "no_findings"
        else:
            status = "no_files"
    except Exception as exc:  # pragma: no cover - defensive hook boundary
        status = "error"
        writer.write_metric(
            {
                **context,
                "severity": "warning",
                "confidence": 1.0,
                "message": "hook error suppressed",
                "error_type": type(exc).__name__,
            }
        )

    elapsed_ms = (time.perf_counter() - started) * 1000
    writer.write_metric(
        {
            **context,
            "severity": "info",
            "confidence": 1.0,
            "message": "hook completed",
            "elapsed_ms": round(elapsed_ms, 3),
            "files_considered": len(files),
            "observations": written_observations,
            "pending": pending,
            "status": status,
        }
    )
    return HookResult(
        observations=written_observations,
        pending=pending,
        files_considered=len(files),
        elapsed_ms=elapsed_ms,
        status=status,
    )


def _host(env: Mapping[str, str]) -> str:
    if env.get("PLUGIN_DATA"):
        return "codex"
    if env.get("CLAUDE_PLUGIN_DATA"):
        return "claude"
    return "codex"


def _hook_cwd(payload: Mapping[str, Any], env: Mapping[str, str]) -> Path:
    for key in ("cwd", "project_dir", "projectDir"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return Path(value)
    return Path(env.get("CLAUDE_PROJECT_DIR") or env.get("PWD") or os.getcwd())


def _event_name(payload: Mapping[str, Any]) -> str:
    return _string(
        payload.get("event")
        or payload.get("hook_event_name")
        or payload.get("hookEventName")
        or "PostToolUse"
    )


def _tool_name(payload: Mapping[str, Any]) -> str | None:
    direct = payload.get("tool") or payload.get("tool_name") or payload.get("toolName")
    if isinstance(direct, str):
        return direct
    if isinstance(direct, Mapping):
        return _string(direct.get("name"))
    return None


def _observations_from_payload(payload: Mapping[str, Any]) -> list[dict[str, Any]]:
    value = payload.get("observations") or payload.get("findings")
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _changed_source_files(payload: Mapping[str, Any], repo_root: Path) -> list[str]:
    paths: list[str] = []
    tool_input = payload.get("tool_input") or payload.get("toolInput") or {}
    if not isinstance(tool_input, Mapping):
        tool_input = {}

    for source in (payload, tool_input):
        paths.extend(_paths_from_mapping(source))

    patch = tool_input.get("patch") or payload.get("patch")
    if isinstance(patch, str):
        paths.extend(_paths_from_patch(patch))

    return _dedupe(_normalize_source_path(path, repo_root) for path in paths)


def _paths_from_mapping(value: Mapping[str, Any]) -> list[str]:
    paths: list[str] = []
    for key in ("file", "file_path", "filePath", "path", "notebook_path"):
        item = value.get(key)
        if isinstance(item, str):
            paths.append(item)
    for key in ("files", "paths", "changed_files", "changedFiles"):
        item = value.get(key)
        if isinstance(item, list):
            paths.extend(path for path in item if isinstance(path, str))
    return paths


def _paths_from_patch(patch: str) -> list[str]:
    paths: list[str] = []
    for line in patch.splitlines():
        match = re.match(r"^\*\*\* (?:Add|Update|Delete) File: (.+)$", line)
        if match:
            paths.append(match.group(1).strip())
    return paths


def _normalize_source_path(path: str, repo_root: Path) -> str | None:
    candidate = Path(path)
    try:
        root = repo_root.resolve()
        candidate = (candidate if candidate.is_absolute() else root / candidate).resolve().relative_to(root)
    except ValueError:
        return None
    if any(part in {".git", "node_modules", ".venv", "__pycache__"} for part in candidate.parts):
        return None
    if candidate.suffix.lower() not in SOURCE_EXTENSIONS:
        return None
    return candidate.as_posix()


def _dedupe(paths: Iterable[str | None]) -> list[str]:
    seen: set[str] = set()
    ordered: list[str] = []
    for path in paths:
        if not path or path in seen:
            continue
        seen.add(path)
        ordered.append(path)
    return ordered


def _load_scanner() -> Any | None:
    try:
        module = importlib.import_module("code_hygiene.scanner")
    except ModuleNotFoundError:
        return None
    scanner = getattr(module, "scan_file", None)
    return scanner if callable(scanner) else None


def _observation_mapping(observation: Any, *, repo_root: Path) -> dict[str, object]:
    if hasattr(observation, "to_mapping"):
        data = dict(observation.to_mapping())
    elif isinstance(observation, Mapping):
        data = dict(observation)
    else:
        data = dict(observation)

    file_value = data.get("file")
    if isinstance(file_value, str):
        normalized = _normalize_source_path(file_value, repo_root)
        if normalized is not None:
            data["file"] = normalized
    return data


def _file_hash(path: Path) -> str | None:
    try:
        data = path.read_bytes()
    except OSError:
        return None
    return hashlib.sha256(data).hexdigest()


def _string(value: Any) -> str | None:
    if value is None:
        return None
    return str(value)


if __name__ == "__main__":
    raise SystemExit(main())
