"""Read-only reporting helpers for smell-report."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from code_hygiene.models import Finding
from .surface import surface_findings


def build_report(findings: Iterable[Finding | Mapping[str, object]], *, verbose: bool = False) -> str:
    visible = surface_findings(findings, verbose=verbose)
    if not visible:
        return "No current Code Hygiene findings."
    lines = ["# Code Hygiene Findings", ""]
    for finding in visible:
        lines.append(
            f"- {finding.file}:{finding.line} [{finding.severity}] "
            f"{finding.rule_id} ({finding.confidence:.2f}) - {finding.message}"
        )
    return "\n".join(lines) + "\n"

