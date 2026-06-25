"""Compatibility namespace for workflow-scale helpers."""

from code_hygiene.worker.fanout import FanoutSummary, fan_out, resolve_concurrency
from code_hygiene.worker.isolation import IsolationProvider, attach_host_isolation

__all__ = [
    "FanoutSummary",
    "IsolationProvider",
    "attach_host_isolation",
    "fan_out",
    "resolve_concurrency",
]

