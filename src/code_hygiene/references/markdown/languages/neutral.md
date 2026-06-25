# Language-neutral hygiene notes

Prefer deletion, reuse, and small local simplifications before introducing new
abstractions. Treat generated, vendored, lock, and minified files as read-only
unless the user explicitly scopes them.
