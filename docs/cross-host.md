# Cross-Host Notes

Code Hygiene is Codex-first, with Claude compatibility treated as an adapter
path. The prototype keeps the contracts small so hosts can differ without
changing the core scanner, state, and worker schemas.

## Manifests

Codex uses `.codex-plugin/plugin.json` with `skills` pointing at the local
skills directory. Claude plugin distribution uses its own marketplace and plugin
metadata. The Codex manifest in this repo is the source of truth for v1.

## Hooks

Codex hook discovery is smoke-tested through `hooks/hooks.json`. The root object
must contain only `hooks`; extra top-level metadata is intentionally rejected by
the local validator because Codex hook parsing is strict.

Claude Code exposes different hook events and settings. Claude support should
translate the same quiet observation contract rather than sharing the Codex
hook file directly.

## Skills

Codex skills live under `skills/<name>/SKILL.md` and hot-load references only
when a user invokes the skill. Claude skills have similar user-facing semantics
but different packaging and marketplace behavior.

## Workers And Subagents

Code Hygiene workers are packet-driven: all scope, constraints, rule packs, and
output schema requirements are supplied in the packet. Workers must not depend
on parent conversation history or launch nested agent CLI processes.

Codex v1 workflow scale uses host-provided subagent workflows. Claude dynamic
workflows can adapt the same packet/result schema later, but the worker contract
is host-neutral by design.

