# Python hygiene notes

Prefer narrow exception handling, local allocation for mutable state, and the
standard library before adding helper abstractions. Keep behavior-preserving
cleanup small enough that focused tests can validate it.
