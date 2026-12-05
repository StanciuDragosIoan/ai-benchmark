Write a Python module that will be saved as `solution.py`.

Implement:

```python
async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list: ...
```

- For each element `x` of the iterable `items`, call `await func(x)`.
- At most `limit` calls of `func` may be running at the same time. `limit < 1` raises `ValueError` (raise it when called, before anything runs).
- Return a list of results in the same order as `items`.
- If a call raises an exception (any `Exception` subclass), retry it, up to `retries` extra attempts per item (so at most `retries + 1` calls per item). A retry also counts against `limit`.
- If `timeout` is set, each individual attempt is limited to `timeout` seconds; an attempt that takes longer is cancelled and counts as a failed attempt with `TimeoutError`.
- If all attempts for an item fail, put the exception from the last attempt into the result list in that item's position instead of raising. Other items are not affected.
- If the task running `gather_limited` is cancelled, cancel every call of `func` that is still running, do not start any new ones, and let the `CancelledError` propagate.
- Use only the standard library (`asyncio`). Empty `items` returns `[]`.
