# Minimality Ladder

Run this ladder after understanding the code path. The goal is the smallest correct change, not the smallest-looking diff.

## Ladder

1. Delete: does this code need to exist?
2. Reuse: does this repo already have the helper, type, component, query, or pattern?
3. Standard library: does the language runtime already provide it?
4. Native platform: does the browser, OS, database, framework, or protocol already provide it?
5. Existing dependency: does an already-installed dependency solve it without new surface area?
6. Local one-liner or small local expression: is the direct version clearer than a named helper?
7. New code: write the minimum code that preserves behavior and leaves one useful check for non-trivial logic.

Stop at the first rung that works for this project and its target runtime.

## Boundaries

Never simplify away:

- input validation at trust boundaries
- authorization and permission checks
- escaping, parameterization, path containment, or injection defenses
- data-loss prevention
- accessibility semantics
- concurrency and cancellation correctness
- error reporting that callers rely on
- calibration or configuration required by real hardware, runtime, or deployment variance
- explicitly requested behavior

## Common Native Replacements

These are prompts to inspect, not automatic rewrites.

| Area | Custom code often seen | Check first |
| --- | --- | --- |
| Browser forms | date, color, range, file, dialog widgets | HTML inputs, `<dialog>`, CSS |
| Browser observers | scroll, resize, mutation polling | `IntersectionObserver`, `ResizeObserver`, `MutationObserver` |
| Browser data | query-string parsing, UUIDs, cloning | `URLSearchParams`, `crypto.randomUUID`, `structuredClone` |
| JavaScript formatting | date, number, currency, plural formatting | `Intl.*` APIs |
| Node filesystem | mkdirp, rimraf, path-exists wrappers | `fs.mkdir`, `fs.rm`, `fs.existsSync` |
| Python data containers | simple record classes | `dataclasses` |
| Python caching | custom memoization | `functools.lru_cache` |
| Python CLI | single-command parser | `argparse` |
| Database rules | uniqueness, referential integrity, ranges | constraints and indexes |

## Packet Notes

For every non-trivial candidate edit, record the ladder result:

```yaml
minimality:
  delete: "not safe; behavior still required"
  reuse: "no existing helper found"
  stdlib: "URLSearchParams covers query parsing"
  native: "not applicable"
  already_installed_dependency: "not needed"
  minimum_code: "replace custom parser with direct URLSearchParams call"
```

This makes the worker's reasoning auditable without making it verbose.
