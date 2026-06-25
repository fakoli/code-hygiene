# Code Smells

Use this catalog as signal, not as a mandate. A smell means "inspect this carefully," not "rewrite it automatically."

## Report Tags

Use these tags in packets and reports when they apply:

- `delete`: dead code, unused flexibility, speculative feature, or redundant layer.
- `reuse`: existing local helper, type, pattern, or component already solves the problem.
- `stdlib`: hand-rolled code can be replaced by the language standard library.
- `native`: platform feature can replace custom code or a dependency.
- `dependency`: new dependency is avoidable, or an existing dependency already covers the need.
- `yagni`: abstraction, option, interface, factory, or configuration has only one real use.
- `shrink`: same behavior can be expressed more directly without losing clarity.

When a tag would make code shorter but less safe, keep the guard and mark the tag as intentionally skipped.

## Control Flow

### Deep nesting

Signals:

- repeated `if` blocks inside loops or callbacks
- success path hidden under multiple conditions
- branches with repeated setup or cleanup

Safe moves:

- use guard clauses for invalid or edge cases
- extract a clearly named predicate when it is reused or domain-specific
- move repeated setup outside branches

Avoid:

- replacing readable branches with dense boolean expressions
- changing short-circuit behavior
- hiding important domain decisions in generic helpers

### Nested ternaries

Signals:

- ternary expressions inside ternary arms
- formatting depends on indentation to be understandable

Safe moves:

- use `if`/`else` or `switch` when more than two outcomes exist
- name the decision with a local helper only if it clarifies domain meaning

Avoid:

- converting all ternaries by rule; simple two-way ternaries are often fine

### Duplicated branches

Signals:

- branches that call the same function with small argument differences
- repeated validation or error construction
- repeated return shapes

Safe moves:

- compute the varying value once, then call the shared operation
- extract a tiny helper only when the helper name explains intent

Avoid:

- generic helpers named `handle`, `process`, `doThing`, or `buildData`
- combining branches whose ordering or side effects matter

## Data And Naming

### Vague local names

Signals:

- `data`, `item`, `result`, `temp`, `obj`, `val` in non-trivial logic
- names that describe type but not role

Safe moves:

- rename locals to domain roles such as `selectedPlan`, `retryDelay`, or `normalizedEmail`
- keep names consistent with nearby code

Avoid:

- renaming public fields, exported symbols, route params, or serialized keys
- long names that repeat obvious type information

### Boolean flag soup

Signals:

- multiple booleans passed together
- conditionals such as `if (isActive && !isArchived && hasAccess && !isTrial)`

Safe moves:

- name a domain predicate locally
- replace flag arguments with an options object only if the project already uses that pattern

Avoid:

- introducing new types or enums for a single local condition

## Abstraction

### Unnecessary abstraction

Signals:

- helper called once and named mechanically after its implementation
- wrapper that forwards arguments without adding meaning
- interface or class with one implementation and no stable boundary

Safe moves:

- inline the helper when it makes call sites clearer
- remove pass-through wrappers when they obscure behavior

Avoid:

- flattening useful domain boundaries, test seams, or framework boundaries

### Platform wrapper

Signals:

- package or helper wraps a standard library call
- UI component recreates an HTML/CSS/browser feature
- application code enforces a rule the database can enforce

Safe moves:

- replace wrapper code with the standard or native feature when target runtimes support it
- keep a compatibility fallback only when the project has an explicit target that needs it

Avoid:

- removing libraries that handle real edge cases the native feature does not cover for this project
- changing browser, runtime, or database compatibility without checking project support policy

### Premature generalization

Signals:

- generic parameters or options that no caller uses
- configuration paths for one known case
- abstractions designed for hypothetical future variants

Safe moves:

- remove unused options
- narrow helper signatures to current needs

Avoid:

- deleting extension points that are documented requirements

## Comments

### Obvious comments

Signals:

- comments that restate the next line
- comments that describe syntax instead of intent

Safe moves:

- remove obvious comments
- replace misleading comments with clearer names or direct intent comments

Avoid:

- deleting comments that explain domain constraints, historical context, security decisions, or non-obvious ordering

## Error Handling

### Silent failures

Signals:

- empty catch blocks
- fallback values without logging or caller-visible state
- broad `except` or `catch` around large blocks

Safe moves:

- narrow the protected block
- preserve existing fallback behavior while making intent explicit
- add logging only when the project has an established logging pattern

Avoid:

- changing error propagation or user-visible failures during simplification

## Tests

### Brittle test setup

Signals:

- repeated setup data with irrelevant fields
- assertions that duplicate implementation details
- unclear test names

Safe moves:

- extract fixture helpers if several tests share the same domain setup
- rename tests to describe behavior
- remove irrelevant fixture fields

Avoid:

- reducing behavioral coverage
- deleting edge cases just because they look repetitive
