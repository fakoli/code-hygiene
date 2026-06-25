# python.broad-except

Broad `except` handlers catch unrelated failures and make cleanup riskier. Prefer
catching the narrow exception type that the protected operation can raise, and
keep any fallback behavior close to that operation.
