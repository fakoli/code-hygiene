# Quiet Smell Cache Architecture

## Placement

The current working repo is `code-hygiene/`. Treat it as the standalone prototype repo for now.

This keeps the design isolated while the host behavior is still being tested. If the plugin becomes part of a larger marketplace, this repo can be copied or moved into a plugin collection with its research and design notes intact.

Repository roles:

- `docs/research/`: local copies of source documentation and prior-art examples.
- `docs/design/`: decisions, architecture, schemas, and implementation phases.
- `skills/`: explicit user-facing and worker-agent skill flows.
- `scripts/`: deterministic scanners and context collectors.
- `hooks/`: future quiet lifecycle hooks. Do not add a Codex manifest pointer until hook install behavior is smoke-tested.

## Product Model

The plugin should have two operating modes.

Background hook mode:

- Runs after relevant code-writing tools.
- Stays quiet by default.
- Writes compact smell observations to local JSONL state.
- Avoids adding tool output to the conversation.
- Targets a normal fast path under 80 ms.

Explicit skill mode:

- Runs when the user invokes Code Hygiene directly.
- May spend context intentionally.
- Reads current code, recent diff, smell-cache state, and selected references.
- Can run the scanner visibly and return findings.
- Can delegate a bounded packet to a focused worker agent.

This split is the core design constraint. Hooks create cheap signal. Skills convert that signal into useful conversation and edits.

## Host Feature Comparison

| Area | Codex | Claude Code |
| --- | --- | --- |
| Plugin manifest | `.codex-plugin/plugin.json` | `.claude-plugin/plugin.json` |
| Skills | `skills/` with `SKILL.md`, optional `agents/openai.yaml` | `skills/` with `SKILL.md`, supporting files, examples, scripts |
| Subagents | Best modeled as a focused Codex skill with `agents/openai.yaml` metadata today | First-class subagents can be bundled by plugins and invoked directly |
| Plugin hooks | Supported via bundled hooks, including default `hooks/hooks.json` | Supported via plugin hooks and skill/agent frontmatter hooks |
| Hook handler types | Command hooks are the practical supported path. Prompt and agent hook forms may parse but are skipped by current Codex behavior. | Command, HTTP, MCP tool, prompt, and agent style hooks are documented |
| Useful event | `PostToolUse` after `apply_patch`, `Edit`, or `Write` | `PostToolUse` after `Edit`, `Write`, `MultiEdit`, and related file tools |
| Quiet output strategy | Command writes JSONL state and prints nothing or a tiny success response | Same, but Claude also has richer event coverage for future variants |
| Lifecycle breadth | Enough for write-after-scan and session-start cleanup | Broader lifecycle events, including file/worktree and batch events |

Codex hook files should stay strict: the root object should contain only `hooks`. Prior local evidence showed top-level hook metadata can break installs.

## Hook Flow

The hook should be intentionally small.

1. Receive `PostToolUse` event input.
2. Extract tool name, repository root, changed file paths, and host/session identifiers if available.
3. Filter to source files and recent changed files.
4. Run fast lexical or AST-lite checks only.
5. Append one JSON object per observation to local JSONL state.
6. Return no explanatory text.

The hook should not load large Markdown references. It should use precompiled rule metadata and simple detectors. Rich examples belong in skill mode.

For the first Codex implementation, prefer default plugin hook discovery through `hooks/hooks.json` instead of adding a `hooks` field to `.codex-plugin/plugin.json`. The manifest can stay validator-friendly while hook behavior is tested separately.

## JSONL Event Schema

Each observation should be self-contained enough to survive context compaction and later correlation.

```json
{
  "schema": 1,
  "ts": "2026-06-24T21:17:00Z",
  "host": "codex",
  "event": "PostToolUse",
  "tool": "apply_patch",
  "repo": "code-hygiene",
  "git_root": "/Users/sdoumbouya/code/codex-env/code-hygiene",
  "commit": "abc1234",
  "session_id": "optional-host-session-id",
  "file": "src/example.py",
  "line": 42,
  "col": 1,
  "end_line": 49,
  "language": "python",
  "rule_id": "python.broad-except",
  "rule_family": "error-handling",
  "severity": "medium",
  "confidence": 0.74,
  "message": "Broad exception handling hides unrelated failures.",
  "span_hash": "sha256-of-normalized-span",
  "diff_hash": "sha256-of-current-diff-or-empty",
  "source": "hook-fast"
}
```

Recommended files:

- `state/events.jsonl`: append-only observations.
- `state/index.json`: compact latest-observation index by repo, file, line, and rule id.
- `state/pending.jsonl`: optional queue for paths the fast hook could not scan inside budget.
- `state/metrics.jsonl`: hook runtime, skipped files, timeouts, and detector errors.

Rotation should be aggressive. Keep the last N observations per repo, or cap each repo state directory around a small fixed size such as 5 MB.

## Rule And Reference Formats

There are three useful layers.

Markdown references:

- Best for rich explanation, idioms, examples, and language-specific nuance.
- Good match for the existing `references/` directory.
- Loaded only during explicit skill mode.

Rule-card JSONL:

- Best for hook and fast skill execution.
- One compact record per smell, keyed by `rule_id`.
- Can include language, detector type, severity, one-line message, and reference file pointer.
- Lets the skill hot-load only matched rules instead of entire reference files.

Generated indexes:

- Best for speed.
- Precompute `extension -> language -> rule ids -> detector`.
- Lets hook startup avoid scanning the reference directory.
- Can be rebuilt by a script when references change.

The likely best format is hybrid: Markdown references remain the human instruction layer, while generated JSONL rule cards and indexes serve hooks and quick scans.

## Linters And Static Analysis

Linters are complementary, not the hook foundation.

Use built-in or installed linters in explicit skill mode when the repo already has them configured. They are too slow and too noisy for the 80 ms hook path.

The scanner should focus on smell patterns that normal linters often miss:

- over-abstracted one-off helpers
- repeated branches or guard logic
- stale compatibility paths
- avoidable wrapper functions
- complex conditionals that can be named or flattened
- language-specific clarity traps

For deeper runs, add optional adapters:

- Python: `ruff`, `mypy`, `pytest`, AST checks.
- TypeScript: `eslint`, `tsc`, existing test scripts.
- Go: `go test`, `go vet`, `staticcheck` if present.
- Rust: `cargo clippy`, `cargo test`.

Adapters should be discoverable and opt-in per explicit skill run.

## Correlation Strategy

The visible skill should not report every cached smell. It should correlate.

Inputs:

- current explicit file paths or git diff
- current file content
- recent hook events
- line ranges touched by the user or agent
- matching rule cards
- selected language references

Filters:

- same git root
- same file path
- event timestamp within current session or current diff window
- span hash still matches current code when possible
- line range overlaps changed hunks
- confidence above reporting threshold

The skill can then say: this changed hunk appears to match rule `python.broad-except`, here is why, here is the smallest safe simplification.

## Latency Budget

Target fast path:

- Hook process startup and input parse: 10 to 25 ms.
- Path filtering and cache lookup: 5 to 15 ms.
- Fast detectors over changed hunks: 25 to 40 ms.
- JSONL append and index update: 5 to 15 ms.
- Normal total: under 80 ms.

Timeouts:

- Hook command timeout should be short, around 1 second for the prototype.
- If scanning exceeds budget, write a `pending` event and exit.
- Never block the coding loop on rich analysis.

The hook should prefer changed hunks over full files. Full-file analysis belongs to explicit skill mode or a background worker.

## Context Budget

Background mode should contribute zero useful prose to the conversation.

Explicit skill mode should load in this order:

1. Current files and changed hunks.
2. Matching cached observations.
3. Matching rule cards.
4. One or two relevant reference files.
5. Examples only for rules that survive correlation.

This gives the model rich examples only when they are relevant, instead of paying for a language smell encyclopedia on every run.

## Implementation Phases

Phase 1: design and source capture.

- Keep official Codex and Claude docs under `docs/research/`.
- Maintain this design doc as the working contract.
- Keep the plugin manifest validator-clean.

Phase 2: visible skill scan.

- Add a deterministic scanner script that can emit the JSONL schema.
- Let the user-facing skill run it and show selected findings.
- Add rule-card JSONL and a generated rule index.

Phase 3: Codex quiet hook.

- Add `hooks/hooks.json` with a `PostToolUse` command hook.
- Match code-writing tools only.
- Write to plugin-local state and print no findings.
- Smoke-test install and hook review behavior.

Phase 4: Claude adapter.

- Add `.claude-plugin/plugin.json` only after the Codex prototype is stable.
- Map Claude tool names and richer events to the same scanner.
- Consider a Claude subagent for isolated simplification reviews.

Phase 5: benchmark and regression suite.

- Add fixture repos and changed hunks by language.
- Measure hook runtime and report P50, P95, and timeout counts.
- Compare explicit skill output against expected smells and safe simplifications.

## Name Decision

The plugin name is `Code Hygiene`, with repo and package id `code-hygiene`.

The name signals ongoing code health rather than only simplification. Simplification, smell detection, language idiom checks, dead-code cleanup, and safe source shrinking can all live under the same umbrella.

Naming constraints preserved by `Code Hygiene`:

- Does not imply replacement for linters.
- Works for Codex and Claude.
- Suggests code health, smell detection, and cleanup.
- Is short enough for a plugin and skill invocation.

Internal names:

- `code-hygiene`: plugin id, repo name, and primary orchestration skill.
- `hygiene-worker`: focused internal worker skill.
- `hygiene-cache`: quiet hook state subsystem.
- `shrink-code`: likely future explicit skill for readable source reduction.
