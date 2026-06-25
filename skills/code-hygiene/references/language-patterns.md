# Language Patterns

Use these cues to choose conservative edits and focused verification.

## JavaScript And TypeScript

Good candidates:

- nested ternaries with more than two outcomes
- repeated object literals that differ by one or two fields
- local variables named only by type, such as `data` or `result`
- unnecessary async wrappers that only return another promise
- one-off pass-through React components or hooks

Be careful with:

- public exports and route handlers
- object key order when snapshots or serialized output may depend on it
- `null` versus `undefined`
- error propagation from `async` functions
- React hook dependency arrays

Verification cues:

- inspect `package.json` scripts first
- prefer targeted test commands when the project supports them
- run typecheck when changing types, props, or exported functions

## Python

Good candidates:

- repeated guard clauses that return the same shape
- broad `except Exception` around too much code
- temporary variables that only obscure a direct return
- duplicated test fixtures

Be careful with:

- truthiness differences between `None`, empty strings, empty lists, and zero
- exception types and traceback preservation
- import order when the project uses formatter tooling
- dataclass, pydantic, or ORM field names

Verification cues:

- inspect `pyproject.toml`, `pytest.ini`, `tox.ini`, and `noxfile.py`
- prefer targeted `pytest path::test_name` when available
- run type checking only if the project already uses it

## Go

Good candidates:

- duplicated error wrapping
- deeply nested validation before the main path
- helpers that obscure simple struct initialization

Be careful with:

- named return values
- nil versus empty slices
- error wrapping semantics
- exported identifiers

Verification cues:

- run `go test ./...` only when the package is small or the repo expects it
- otherwise run `go test ./path/to/package`

## Rust

Good candidates:

- repeated match arms with shared behavior
- local clones that can be avoided without lifetime complexity
- overly broad helper traits or generic functions

Be careful with:

- changing ownership in ways that make code harder to read
- public APIs and error types
- feature-gated code

Verification cues:

- prefer `cargo test -p <package>` or targeted package checks
- run `cargo fmt --check` if formatting changed

## Swift

Good candidates:

- repeated SwiftUI modifier chains that can become a local view helper
- nested `if let` that can use guard clauses
- unclear local names inside view builders

Be careful with:

- SwiftUI state ownership
- view identity
- async task cancellation
- public symbols used by previews or App Intents

Verification cues:

- prefer project-specific XcodeBuildMCP workflows when available
- use targeted build/test commands when the package is SwiftPM-first
