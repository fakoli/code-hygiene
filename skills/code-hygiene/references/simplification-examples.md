# Simplification Examples

These examples show the expected taste: clearer structure, stable behavior, and narrow edits.

## Good: Replace Nested Ternary With Explicit Branching

Before:

```ts
const label = user.isAdmin
  ? user.isSuspended
    ? "Suspended admin"
    : "Admin"
  : user.isSuspended
    ? "Suspended user"
    : "User";
```

After:

```ts
let label: string;

if (user.isAdmin && user.isSuspended) {
  label = "Suspended admin";
} else if (user.isAdmin) {
  label = "Admin";
} else if (user.isSuspended) {
  label = "Suspended user";
} else {
  label = "User";
}
```

Why this is better:

- each outcome is visible
- no nested expression parsing is required
- behavior is unchanged

## Good: Name A Reused Domain Predicate

Before:

```ts
if (account.status === "active" && account.emailVerified && !account.lockedAt) {
  showBillingPortal(account.id);
}
```

After:

```ts
const canAccessBilling =
  account.status === "active" && account.emailVerified && !account.lockedAt;

if (canAccessBilling) {
  showBillingPortal(account.id);
}
```

Why this is better:

- the boolean has domain meaning
- the condition remains local
- no unnecessary helper or exported API is introduced

## Good: Remove Redundant Branches

Before:

```py
if user.is_admin:
    return build_response(user, include_private=True)

return build_response(user, include_private=False)
```

After:

```py
return build_response(user, include_private=user.is_admin)
```

Why this is better:

- the only varying value is explicit
- there are no hidden side effects
- behavior is unchanged

## Good: Inline A One-Off Wrapper

Before:

```ts
function getDisplayName(user: User): string {
  return formatUserName(user);
}

return getDisplayName(user);
```

After:

```ts
return formatUserName(user);
```

Why this is better:

- the wrapper adds no domain meaning
- the real operation is easier to see

## Bad: Dense Expression Compression

Before:

```ts
if (!user.email) {
  return "missing-email";
}

if (!user.emailVerified) {
  return "unverified-email";
}

return "ready";
```

Bad after:

```ts
return !user.email ? "missing-email" : !user.emailVerified ? "unverified-email" : "ready";
```

Why this is worse:

- it introduces a nested ternary
- it optimizes line count instead of clarity

## Bad: Generic Helper For One Call Site

Before:

```ts
const retryDelayMs = attempt * 250;
```

Bad after:

```ts
function calculateValue(input: number, multiplier: number): number {
  return input * multiplier;
}

const retryDelayMs = calculateValue(attempt, 250);
```

Why this is worse:

- the helper hides the domain meaning
- the abstraction is more generic than the problem

## Bad: Behavior-Changing Cleanup

Before:

```ts
try {
  await sendReceipt(order);
} catch (error) {
  logger.warn({ error, orderId: order.id }, "receipt send failed");
}
```

Bad after:

```ts
await sendReceipt(order);
```

Why this is worse:

- it changes error propagation
- it removes intentional best-effort behavior
