# python.mutable-default examples

Before:

```python
def add_item(item, bucket=[]):
    bucket.append(item)
    return bucket
```

After:

```python
def add_item(item, bucket=None):
    if bucket is None:
        bucket = []
    bucket.append(item)
    return bucket
```
