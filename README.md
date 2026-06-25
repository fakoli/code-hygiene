# Code Hygiene

Codex-native prototype for smell detection, cleanup, simplification, and safe code shrinking, inspired by Anthropic's `code-simplifier` agent and structured around Codex primitives:

- a user-facing hygiene orchestration skill
- a focused packet-driven worker skill for scoped cleanup
- bundled smell and example references
- small scripts for diff scoping and context discovery
- minimality rules inspired by over-engineering review workflows
- an evaluation plan that checks behavior, safety, and diff size together
- captured Codex and Claude plugin docs under `docs/research/`
- a quiet hook and JSONL smell-cache architecture under `docs/design/`

The intended workflow is:

1. Determine the target files from explicit paths or git diff.
2. Collect only relevant project guidance, nearby patterns, tests, and verification commands.
3. Build a compact hygiene packet with smell, idiom, simplification, or shrink signals.
4. Run the focused worker agent against that packet.
5. Apply behavior-preserving cleanup and verify it.

This prototype is not installed into a marketplace yet. It is meant to be inspected and iterated before installing.

## Layout

```text
code-hygiene/
+-- .codex-plugin/plugin.json
+-- README.md
+-- docs/
|   +-- design/
|   |   +-- quiet-smell-cache-architecture.md
|   |   +-- workflow-scale-architecture.md
|   +-- research/
|       +-- claude/
|       +-- codex/
+-- scripts/
|   +-- candidate-smells.sh
|   +-- changed-files.sh
|   +-- collect-context.sh
+-- src/
|   +-- code_hygiene/
|       +-- adapters/
|       +-- skill/
+-- skills/
    +-- code-hygiene/
    |   +-- SKILL.md
    |   +-- agents/openai.yaml
    |   +-- references/
    |       +-- code-smells.md
    |       +-- evaluation-plan.md
    |       +-- language-patterns.md
    |       +-- minimality-ladder.md
    |       +-- review-checklist.md
    |       +-- simplification-examples.md
|   +-- hygiene-worker/
|       +-- SKILL.md
|       +-- agents/openai.yaml
|   +-- smell-report/
|       +-- SKILL.md
+-- eval/
    +-- run_benchmarks.py
    +-- fixtures/
```

## Skill Map

Current skills:

- `code-hygiene`: visible orchestration skill for smell review, cleanup, simplification, safe shrink passes, and bounded verification.
- `hygiene-worker`: internal focused worker for prepared packets.
- `smell-report`: read-only report skill for cached findings.

Likely future user-facing skills:

- `shrink-code`: reduce source surface area while preserving readability and behavior.
- `idiom-check`: compare changed code against language-specific idiom references.
- `dead-code-sweep`: remove provably unused local code when tests or static analysis can verify it.

## Example Packet

```yaml
scope:
  reason: recent git diff
  files:
    - src/api/users.ts
    - src/api/users.test.ts
constraints:
  preserve_behavior: true
  public_api_changes: forbidden unless explicitly requested
  generated_files: skip
style_context:
  guidance_files:
    - AGENTS.md
  local_patterns:
    - src/api/accounts.ts
signals:
  smells:
    - duplicated guard clauses
    - nested branching
    - yagni abstraction with one implementation
verification:
  commands:
    - npm test -- src/api/users.test.ts
```

## Ponytail Lessons Applied

Ponytail is useful because it separates "less code" from "careless code." The prototype borrows that stance:

- First look for deletion, reuse, standard library, and native platform answers.
- Treat over-engineering as a reportable category with tags, not vague taste.
- Preserve safety checks, validation, and error handling even when they cost a few lines.
- Evaluate shorter code with runnable behavior checks, not line count alone.

It does not copy Ponytail's always-on lifecycle hooks yet. For this plugin, a scoped one-shot hygiene flow is the safer first version.

## Quiet Hook Direction

The next design direction is a two-mode workflow:

- Background hooks run after code-writing tools, detect cheap code-smell signals, and append JSONL observations to local plugin state without adding prose to the conversation.
- Explicit skill invocation reads the current diff, current files, cached observations, and only the matching smell references, then reports or fixes the issues visibly.

See `docs/design/quiet-smell-cache-architecture.md` for the host comparison, JSONL schema, rule-card format, context-budget strategy, and implementation phases.

## Workflow Scale Direction

Code Hygiene should also work as a shardable worker inside host-native orchestration. A monorepo workflow should be able to run one hygiene worker per package or library through Claude dynamic workflows, Codex subagent workflows, or equivalent cloud/app harness primitives, then collect structured results, de-duplicate findings, and report a compact merged summary.

See `docs/design/workflow-scale-architecture.md` for the shard packet schema, result schema, and Codex/Claude workflow mapping.
