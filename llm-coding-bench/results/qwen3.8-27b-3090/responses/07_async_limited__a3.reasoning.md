Let me analyze the requirements carefully:

1. `async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list`
2. For each element `x` in `items`, call `await func(x)`
3. At most `limit` calls running simultaneously. `limit < 1` raises `ValueError` before anything runs.
4. Return results in same order as `items`.
5. If a call raises an Exception, retry up to `retries` extra attempts (so `retries + 1` total). Retries count against `limit`.
6. If `timeout` is set, each attempt is limited to `timeout` seconds. Timeout → `TimeoutError` as failed attempt.
7. If all attempts fail, put the exception from the last attempt in the result list at that position.
8. If the task running `gather_limited` is cancelled, cancel every running `func` call, don't start new ones, let `CancelledError` propagate.
9. Use only standard library (`asyncio`). Empty `items` returns `[]`.

Let me think about the design:

- I need a semaphore to limit concurrency to `limit`.
- I need to process items in order but with limited concurrency.
- I need to handle retries per item.
- I need to handle timeout per attempt.
- I need to handle cancellation properly.

Approach:
- Convert `items` to a list first (to handle any iterable).
- Use an `asyncio.Semaphore(limit)` to limit concurrency.
- For each item, create a task that:
  - Acquires the semaphore
  - Tries up to `retries + 1` times
  - Each attempt uses `asyncio.wait_for` if timeout is set
  - On exception (including TimeoutError), retries
  - On final failure, stores the exception in the result
  - Releases the semaphore
- Use `asyncio.gather` or manage tasks manually.

Wait, but I need to handle cancellation properly. If the outer task is cancelled, I need to cancel all running func calls.

Let me think about this more carefully:

Option 1: Use `asyncio.gather` with all tasks. If the outer task is cancelled, `asyncio.gather` will cancel all child tasks. But I need to make sure the semaphore is properly handled.

Option 2: Create tasks manually and use `asyncio.gather` or `asyncio.TaskGroup`.

Actually, let me think about the cancellation requirement more carefully: "If the task running `gather_limited` is cancelled, cancel every call of `func` that is still running, do not start any new ones, and let the `CancelledError` propagate."

This means:
- Cancel running func calls
- Don't start new ones
- Let CancelledError propagate (don't catch it)

If I use `asyncio.gather`, when the parent is cancelled, it cancels all children. But I need to be careful about the semaphore - if a task is cancelled while waiting for the semaphore, that's fine.

Let me think about the structure:

```python
import asyncio

async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    
    items = list(items)
    if not items:
        return []
    
    results = [None] * len(items)
    semaphore = asyncio.Semaphore(limit)
    
    async def process_item(index, item):
        last_exception = None
        for attempt in range(retries + 1):
            async with semaphore:
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(item), timeout)
                    else:
                        result = await func(item)
                    results[index] = result
                    return
                except asyncio.CancelledError:
                    raise
                except TimeoutError:
                    last_exception = TimeoutError()
                except Exception as e:
                    last_exception = e
        results[index] = last_exception
    
    tasks = [asyncio.create_task(process_item(i, item)) for i, item in enumerate(items)]
    await asyncio.gather(*tasks)
    return results
```

Wait, there's an issue. If the outer task is cancelled, `asyncio.gather` will cancel all tasks. But the `async with semaphore` context manager might not handle cancellation well in all cases. Let me think...

Actually, `asyncio.Semaphore` does handle cancellation properly - if a task is cancelled while waiting to acquire, it will release its place in the queue.

But there's a subtlety: if a task is cancelled while inside the `async with semaphore` block (i.e., while `func(item)` is running), the semaphore will be released when the context manager exits (via the `__aexit__` method). That should be fine.

Wait, actually there's another issue. When `asyncio.gather` is cancelled (because the parent task is cancelled), it cancels all child tasks. The child tasks will get `CancelledError` raised at their current await point. If they're inside `func(item)`, the `func` will be cancelled. If they're waiting on the semaphore, they'll be cancelled there.

But I need to make sure that `CancelledError` propagates from `gather_limited`. If I use `asyncio.gather(*tasks)` and the parent is cancelled, `gather` will raise `CancelledError`. That should work.

Actually wait - let me re-read the requirement: "If the task running `gather_limited` is cancelled, cancel every call of `func` that is still running, do not start any new ones, and let the `CancelledError` propagate."

So the behavior is:
1. Cancel running func calls ✓ (gather cancels children)
2. Don't start new ones ✓ (tasks waiting on semaphore get cancelled)
3. Let CancelledError propagate ✓ (gather raises CancelledError)

This seems to work with the approach above.

But wait, there's a subtlety with `asyncio.wait_for`. If `func(item)` is running and gets cancelled, `wait_for` will propagate the `CancelledError`. That's fine.

Let me also consider: what if `func` is not a coroutine function but returns a coroutine? The spec says `await func(x)`, so `func(x)` should return an awaitable. I'll just do `await func(item)`.

Actually, let me reconsider the timeout handling. `asyncio.wait_for` wraps the coroutine. If the timeout expires, it cancels the inner task and raises `TimeoutError`. But in Python 3.11+, `asyncio.wait_for` raises `asyncio.TimeoutError` which is the same as `TimeoutError`.

Wait, in Python 3.11, `asyncio.TimeoutError` is an alias for `TimeoutError`. In earlier versions, `asyncio.TimeoutError` is a subclass of `OSError`. Let me just catch `TimeoutError` to be safe, or catch `asyncio.TimeoutError`.

Actually, looking at the spec: "an attempt that takes longer is cancelled and counts as a failed attempt with `TimeoutError`". So I should store `TimeoutError` as the exception.

Let me also think about edge cases:
- What if `retries` is negative? The spec says `retries: int = 0`. I'll assume it's non-negative. If it's negative, `range(retries + 1)` would be `range(0)` or less, meaning no attempts. But that seems wrong. Let me just handle it as-is - if `retries < 0`, then `retries + 1 <= 0`, so no attempts are made, and `last_exception` would be `None`. Hmm, that's a bit odd. Let me just assume `retries >= 0` as the spec implies.

Actually, re-reading: "retry it, up to `retries` extra attempts per item (so at most `retries + 1` calls per item)". So if `retries = 0`, there's 1 attempt. If `retries = 2`, there are 3 attempts.

Let me also think about whether I should use `asyncio.TaskGroup` (Python 3.11+) or stick with `asyncio.gather`. Since the spec says "Use only the standard library (asyncio)", and `TaskGroup` is part of asyncio, I could use it. But `gather` is more universally available. Let me use `gather` for broader compatibility.

Actually, there's a problem with `asyncio.gather` and cancellation. When the parent task is cancelled, `gather` cancels all children and then raises `CancelledError`. But if a child task catches `CancelledError` (which mine doesn't for the outer level), it could be problematic. In my implementation, I re-raise `CancelledError` in `process_item`, so it should be fine.

Wait, actually I need to be more careful. Let me re-examine:

In `process_item`, I have:
```python
except asyncio.CancelledError:
    raise
```

This is correct - I let it propagate.

But what about the `async with semaphore` block? If cancellation happens while inside the block, the `__aexit__` will be called, which will release the semaphore. That's fine.

Let me also think about whether I need to handle the case where `func` is called and returns a non-awaitable. The spec says `await func(x)`, so I'll assume it returns an awaitable.

One more thing: the spec says "If a call raises an exception (any `Exception` subclass)". This means I should catch `Exception` but NOT `BaseException` (like `CancelledError`, `KeyboardInterrupt`, `SystemExit`). My `except Exception as e` handles this correctly since `CancelledError` is a `BaseException` in Python 3.9+ (it was moved from `Exception` to `BaseException`).

Wait, actually in Python 3.9, `asyncio.CancelledError` was changed to inherit from `BaseException` instead of `Exception`. So `except Exception` won't catch it. Good.

But in Python 3.8 and earlier, `asyncio.CancelledError` inherits from `concurrent.futures.CancelledError` which inherits from `Exception`. Hmm, but the spec says to use `asyncio` and the modern API, so I'll assume Python 3.9+.

Actually, let me be safe and explicitly catch `asyncio.CancelledError` before `Exception`:

```python
except asyncio.CancelledError:
    raise
except Exception as e:
    last_exception = e
```

This is what I already have. Good.

Now let me also think about the `TimeoutError` case. When `asyncio.wait_for` times out, it raises `asyncio.TimeoutError`. In Python 3.11+, this is the same as `TimeoutError`. In earlier versions, it's a different class. Let me catch both:

```python
except (TimeoutError, asyncio.TimeoutError):
    last_exception = TimeoutError()
```

Actually, in Python 3.11+, `asyncio.TimeoutError` IS `TimeoutError`. In Python 3.10 and earlier, `asyncio.TimeoutError` is a subclass of `OSError`. So catching `TimeoutError` might not catch `asyncio.TimeoutError` in older versions. Let me catch both to be safe.

Hmm, but the spec says the result should be `TimeoutError`. So I'll create a new `TimeoutError()` instance.

Let me finalize my implementation:

```python
import asyncio


async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    
    items = list(items)
    if not items:
        return []
    
    results = [None] * len(items)
    semaphore = asyncio.Semaphore(limit)
    
    async def process_item(index: int, item) -> None:
        last_exception: Exception | None = None
        for _ in range(retries + 1):
            async with semaphore:
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(item), timeout)
                    else:
                        result = await func(item)
                    results[index] = result
                    return
                except asyncio.CancelledError:
                    raise
                except (TimeoutError, asyncio.TimeoutError):
                    last_exception = TimeoutError()
                except Exception as e:
                    last_exception = e
        results[index] = last_exception
    
    tasks = [asyncio.create_task(process_item(i, item)) for i, item in enumerate(items)]
    await asyncio.gather(*tasks)
    return results
```

Wait, I need to double-check: does `asyncio.wait_for` in Python 3.11+ raise `TimeoutError` or `asyncio.TimeoutError`? In 3.11+, they're the same. In 3.10 and earlier, `asyncio.wait_for` raises `asyncio.TimeoutError`.

Let me just catch `Exception` broadly and check if it's a timeout:

Actually, my current approach is fine. Let me catch `TimeoutError` and `asyncio.TimeoutError` separately (they might be the same class in some versions, but catching both is safe).

Hmm wait, in Python 3.11+, `asyncio.TimeoutError` is literally `TimeoutError` (they're the same object). So `except (TimeoutError, asyncio.TimeoutError)` is just `except TimeoutError`. In Python 3.10, `asyncio.TimeoutError` is a subclass of `OSError`, and `TimeoutError` is also a subclass of `OSError` but they're different classes. So I need to catch both.

Actually, let me check: in Python 3.10, is `asyncio.TimeoutError` a subclass of `TimeoutError`? Let me think... `asyncio.TimeoutError` in 3.10 is defined as `class TimeoutError(OSError)`. And the built-in `TimeoutError` is also `class TimeoutError(OSError)`. They're different classes! So I need to catch both.

My current code handles this correctly with `except (TimeoutError, asyncio.TimeoutError)`.

Let me also consider: what if `func(item)` itself raises `TimeoutError`? In that case, it would be caught by my `except (TimeoutError, asyncio.TimeoutError)` clause and treated as a timeout. That seems reasonable.

One more consideration: the spec says "an attempt that takes longer is cancelled and counts as a failed attempt with `TimeoutError`". So the exception stored should be a `TimeoutError` instance. My code does `last_exception = TimeoutError()`. Good.

I think my implementation is correct. Let me also add a type hint for the return type and make sure everything is clean.

Actually, wait. Let me reconsider the cancellation behavior. When the outer task is cancelled:

1. `asyncio.gather(*tasks)` is the current await point.
2. When the outer task is cancelled, `gather` will cancel all child tasks.
3. Each child task will receive `CancelledError` at its current await point.
4. If a child is waiting on the semaphore, it gets cancelled there.
5. If a child is running `func(item)`, it gets cancelled there.
6. The `CancelledError` propagates up through `process_item` (since I re-raise it).
7. `gather` collects all the cancellations and then raises `CancelledError` to the caller.

This matches the spec: "cancel every call of `func` that is still running, do not start any new ones, and let the `CancelledError` propagate."

I think this is correct. Let me finalize.

Actually, one more thought: should I use `asyncio.shield` anywhere? No, I don't think so. The spec doesn't mention shielding.

Also, I should make sure that if `items` is a generator/iterator, I consume it into a list first. I do `items = list(items)`. Good.

Let me write the final version.