# Workflow Scale Architecture

## Why This Matters

Code Hygiene should work both as an interactive plugin and as a unit of work inside larger orchestrations.

The scale case is a monorepo with many independently reviewable libraries or packages. A host workflow should be able to partition the repository, run one Code Hygiene worker per shard, and merge the results without flooding a single conversation context.

## Harness-Native Constraint

The primary scale path must stay inside the active agent harness.

Code Hygiene should not depend on starting a nested `codex`, `claude`, or other agent CLI process from inside a worker. Nested execution loses host guarantees such as sandbox policy, approval routing, transcript capture, cloud compatibility, and enterprise governance. It also does not map cleanly to hosted environments where spawning a second agent process is unavailable or disallowed.

External CLI execution can remain a later CI/integration adapter, but it is not the core product contract.

## Source Findings

Claude Code dynamic workflows are the cleanest reference model. A dynamic workflow is a script-orchestrated run where the script holds the loop, branching, and intermediate results. It can coordinate dozens to hundreds of subagents, while the main conversation receives the final report rather than every intermediate transcript.

Claude's workflow model implies these requirements for Code Hygiene:

- Workers must accept explicit shard input instead of discovering the whole repo by default.
- Workers must produce machine-readable output for orchestration.
- Worker instructions must be concise enough to run repeatedly at high fan-out.
- Intermediate findings should stay outside the main session context until merged.
- The orchestration layer should support cross-checking, de-duplication, and summary synthesis.

Codex maps differently. Codex automations are useful for scheduled or recurring background checks, but they are not the direct equivalent of Claude dynamic workflows. For many-shard fan-out, the primary Codex building blocks should stay inside the Codex harness:

- subagent workflows for parallel read-heavy analysis and bounded worker runs inside Codex;
- custom Codex agents for stable worker personality, model, and sandbox defaults;
- worktrees or host-provided isolation for write-capable shard runs;
- structured worker packets and result schemas so the parent harness can merge results without keeping every intermediate detail in context;
- scheduled Codex automations only when the desired behavior is recurring background checking, not immediate high-fan-out orchestration.

Noninteractive `codex exec`, the Codex GitHub Action, Codex SDK, and Codex-as-MCP are useful for external automation environments, but they should not be required for the plugin to work at scale. They can be adapters after the harness-native contract is stable.

## Required Worker Contract

Each shard run should accept a small, explicit packet:

```json
{
  "schema": 1,
  "run_id": "hygiene-run-2026-06-25",
  "shard_id": "packages/auth",
  "repo_root": "/repo",
  "target_paths": ["packages/auth"],
  "mode": "report",
  "rule_pack": ["typescript", "react", "minimality"],
  "changed_only": false,
  "max_findings": 25,
  "output_format": "hygiene-shard-result-v1"
}
```

Modes:

- `report`: read-only smell and idiom findings.
- `fix`: apply conservative scoped cleanup.
- `shrink`: reduce readable source surface area while preserving behavior.
- `verify`: inspect a prior Code Hygiene patch or finding set.

The packet must be sufficient for a worker launched inside Claude dynamic workflows, Codex subagent workflows, or cloud-hosted agent runs. The worker should not require parent-thread history beyond the packet and ordinary repository files.

## Required Result Contract

Each shard should write a structured result that can be merged without model interpretation:

```json
{
  "schema": 1,
  "run_id": "hygiene-run-2026-06-25",
  "shard_id": "packages/auth",
  "status": "completed",
  "target_paths": ["packages/auth"],
  "findings": [
    {
      "finding_id": "stable-hash",
      "file": "packages/auth/src/session.ts",
      "line": 42,
      "rule_id": "typescript.repeated-guard",
      "severity": "medium",
      "confidence": 0.82,
      "summary": "Repeated guard can be consolidated without changing behavior.",
      "suggested_action": "extract local predicate or flatten branch"
    }
  ],
  "edits": [],
  "verification": [],
  "metrics": {
    "files_scanned": 57,
    "elapsed_ms": 18421,
    "token_estimate": 0
  }
}
```

## Orchestrator Responsibilities

The orchestrator belongs outside the individual worker skill, but inside the host harness whenever possible. It should:

- discover shard boundaries from package manifests, workspace files, language-specific project files, or explicit user input;
- cap concurrency and retries;
- isolate write-capable runs in worktrees or temporary checkouts;
- provide each worker only its shard and relevant rule pack;
- collect JSON results into a run directory;
- de-duplicate findings by repo, file, span hash, and rule id;
- optionally run verification workers on a sample or on high-risk findings;
- produce one compact final report.

The orchestrator should not shell out to a nested agent process for the primary path. It should use Claude workflow tools, Codex subagent workflows, Codex cloud/app task primitives, or equivalent host-native delegation.

## Plugin Responsibilities

The plugin should provide the reusable worker contract and merger utilities:

- a documented packet schema;
- a documented result schema;
- a read-only shard scan script;
- a result merge script;
- skill instructions that behave well when invoked inside a workflow;
- worker instructions that do not assume interactive prompts or parent conversation history;
- guidance for using the worker in Codex subagent workflows and Claude dynamic workflows;
- output that is useful both to a person and to an orchestrator.

## PRD Implication

The PRD should include an explicit workflow-scale requirement. Code Hygiene must be compatible with host-level orchestration that runs many isolated workers across repo shards. It should not depend on the main conversation context, interactive prompts, global repo scans, or nested agent CLI processes for its core worker behavior.
