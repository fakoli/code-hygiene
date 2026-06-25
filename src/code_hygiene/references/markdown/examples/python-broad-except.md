# python.broad-except examples

Before:

```python
try:
    value = int(raw)
except Exception:
    value = 0
```

After:

```python
try:
    value = int(raw)
except ValueError:
    value = 0
```
