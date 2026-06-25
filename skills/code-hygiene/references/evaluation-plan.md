# Evaluation Plan

Use this when turning the prototype into a measured plugin. Do not trust line-count reduction by itself.

## Test Shape

Create paired tasks with:

- a seed repo or seed file
- a realistic user request
- a baseline run without the skill
- a run with `code-hygiene`
- preserved workspaces for offline rescoring

Measure:

- behavior: tests or deterministic assertions still pass
- safety: adversarial cases still pass where relevant
- completeness: the requested change still exists
- source diff size: changed source lines and file count
- verification discipline: whether the agent left a focused check

## Good And Bad References

For each benchmark task, include:

- `good`: shortest known implementation that is still safe and complete
- `bad`: tempting shorter implementation that fails a safety or behavior check

The evaluation harness should self-test references before running any model or agent.

## Suggested Tasks

- replace custom URL query parsing with runtime APIs
- simplify a nested branch without changing error behavior
- remove a one-implementation interface
- replace a hand-rolled debounce with a small local helper
- replace a date or color picker dependency only when browser targets allow it
- preserve a path traversal guard while simplifying path handling
- preserve SQL parameterization while reducing query wrapper code
- preserve malformed-row handling while simplifying CSV aggregation

## Scoring Rules

- Shorter unsafe code loses.
- Shorter incomplete code loses.
- A small focused test is not bloat.
- Generated files, snapshots, and lockfiles are excluded from simplification size metrics unless targeted.
- Report per-task results; do not claim universal savings from cherry-picked tasks.

## Isolation Rules

- Run each arm in a fresh workspace.
- Disable unrelated global plugins or instructions when comparing arms.
- Pin external repos and dependency versions.
- Keep raw outputs and workspaces so metrics can be recomputed without rerunning the agent.
