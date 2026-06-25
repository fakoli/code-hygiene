"""Language idiom checks for explicit Code Hygiene runs."""

from __future__ import annotations

import ast
from pathlib import Path

from code_hygiene.models import Finding


def check_python_idioms(source: str, *, file: str = "<memory>") -> list[Finding]:
    tree = ast.parse(source)
    findings: list[Finding] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.ExceptHandler) and node.type is None:
            findings.append(
                Finding(
                    rule_id="py.broad-except",
                    message="Catch a specific exception instead of a bare except.",
                    file=file,
                    line=node.lineno,
                    severity="high",
                    confidence=0.82,
                    language="python",
                )
            )
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for default in node.args.defaults:
                if isinstance(default, (ast.List, ast.Dict, ast.Set)):
                    findings.append(
                        Finding(
                            rule_id="py.mutable-default",
                            message="Use None plus initialization instead of a mutable default.",
                            file=file,
                            line=node.lineno,
                            severity="high",
                            confidence=0.9,
                            language="python",
                        )
                    )
    return findings


def check_python_file(path: str | Path) -> list[Finding]:
    file_path = Path(path)
    return check_python_idioms(file_path.read_text(encoding="utf-8"), file=str(file_path))

