"""Confidence and severity filtering for visible findings."""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from code_hygiene.models import HIGH_SEVERITIES, Finding, normalize_finding


DEFAULT_CONFIDENCE = 0.75
HIGH_SEVERITY_CONFIDENCE = 0.60


def should_surface(finding: Finding | Mapping[str, object], *, verbose: bool = False) -> bool:
    """Return whether a finding should appear in default skill output."""

    normalized = normalize_finding(finding)
    if verbose:
        return True
    if normalized.stale:
        return False
    if normalized.confidence >= DEFAULT_CONFIDENCE:
        return True
    return normalized.severity in HIGH_SEVERITIES and normalized.confidence >= HIGH_SEVERITY_CONFIDENCE


def surface_findings(
    findings: Iterable[Finding | Mapping[str, object]], *, verbose: bool = False
) -> list[Finding]:
    """Filter and normalize findings for user-visible output."""

    return [normalize_finding(item) for item in findings if should_surface(item, verbose=verbose)]

