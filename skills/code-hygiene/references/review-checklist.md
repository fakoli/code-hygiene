# Review Checklist

Use this before returning.

## Scope

- Only scoped files were edited.
- Generated, vendored, lock, minified, snapshot, and build output files were skipped unless explicitly targeted.
- Public API, schema, migration, route, or serialized-output changes were not introduced accidentally.

## Behavior

- Error propagation is unchanged.
- Default values and nullability are unchanged.
- Ordering is unchanged where callers, snapshots, or serializers could observe it.
- Tests still assert the same behavior.

## Clarity

- The result is easier to scan than the original.
- Names describe domain roles, not just types.
- Extracted helpers have one clear purpose and are not more generic than current callers require.
- Comments explain intent or constraints, not obvious syntax.

## Verification

- Relevant formatter, lint, typecheck, or tests were run when available.
- If verification failed, the report explains whether the failure appears related to the simplification.
- If verification was skipped, the report gives the concrete blocker.

## Report

Include:

- files changed
- smells addressed
- checks run
- residual risk or skipped opportunities
