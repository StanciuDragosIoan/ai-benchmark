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
- I need to handle retries.
- I need to handle timeouts per attempt.
- I need to handle cancellation properly.

Approach:
- Convert `items` to a list first (to handle any iterable).
- Use an `asyncio.Semaphore(limit)` to limit concurrency.
- For each item, create a task that:
  - Acquires the semaphore
  - Tries up to `retries + 1` times
  - Each attempt uses `asyncio.wait_for` if timeout is set
  - If all attempts fail, stores the last exception
  - Releases the semaphore
- Use `asyncio.gather` or manage tasks manually.

Wait, but I need to handle cancellation properly. If the outer task is cancelled, I need to cancel all running func calls.

Let me think about this more carefully:

Option 1: Create all tasks at once, use a semaphore to limit concurrency.
- Create a list of tasks, one per item.
- Each task acquires the semaphore, does its work (with retries), releases semaphore.
- Use `asyncio.gather(*tasks)` to wait for all.
- If the outer task is cancelled, `asyncio.gather` will cancel all child tasks.

Wait, but `asyncio.gather` with `return_exceptions=False` will propagate the first exception. But we want to catch exceptions per-item and store them in the result list. So I should handle exceptions within each task.

Actually, let me reconsider. Each task should:
1. Acquire semaphore
2. For attempt in range(retries + 1):
   a. Try to call func(x) with timeout
   b. If success, break
   c. If exception, store it, continue
3. Release semaphore
4. Return either the result or the last exception

Then `asyncio.gather(*tasks)` will collect all results.

But wait - if the outer task is cancelled, `asyncio.gather` will cancel all tasks. That's the behavior we want.

Let me think about the timeout. `asyncio.wait_for(func(x), timeout=timeout)` - if timeout expires, it raises `asyncio.TimeoutError` (which is a subclass of `Exception` in Python 3.11+... actually let me check).

In Python 3.11+, `asyncio.TimeoutError` is an alias for the built-in `TimeoutError`. In earlier versions, it's a subclass of `Exception`. Either way, it's an `Exception` subclass, so it will be caught by our retry logic.

Wait, the spec says "an attempt that takes longer is cancelled and counts as a failed attempt with `TimeoutError`". So I should catch the timeout and treat it as a failed attempt. The exception stored should be `TimeoutError`.

Let me also consider: `asyncio.wait_for` cancels the inner task on timeout. That's fine.

Now for cancellation handling:
- If the task running `gather_limited` is cancelled, we need to cancel all running `func` calls.
- If I use `asyncio.gather(*tasks)`, when the outer task is cancelled, `gather` will cancel all its child tasks. This should work.

But wait, there's a subtlety. If I'm using a semaphore and a task is waiting to acquire the semaphore, cancelling it should be fine - it just won't proceed.

Let me also think about: "do not start any new ones" - this means if a task is waiting for the semaphore, it should be cancelled and not proceed.

I think using `asyncio.gather` with all tasks created upfront, and each task acquiring the semaphore, should work. When the outer task is cancelled:
- `gather` cancels all child tasks
- Tasks that are waiting on the semaphore get cancelled
- Tasks that are running `func(x)` get cancelled
- `CancelledError` propagates

Let me code this up:

```python
import asyncio
from typing import Any, Callable, Iterable


async def gather_limited(
    func: Callable,
    items: Iterable,
    *,
    limit: int,
    retries: int = 0,
    timeout: float | None = None,
) -> list:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    
    items = list(items)
    if not items:
        return []
    
    semaphore = asyncio.Semaphore(limit)
    
    async def process_item(x):
        async with semaphore:
            last_exc = None
            for _ in range(retries + 1):
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(x), timeout=timeout)
                    else:
                        result = await func(x)
                    return result
                except asyncio.CancelledError:
                    raise
                except Exception as e:
                    last_exc = e
            return last_exc
    
    results = await asyncio.gather(*(process_item(x) for x in items))
    return list(results)
```

Wait, there's an issue. `asyncio.wait_for` in Python 3.11+ raises `TimeoutError` (the built-in one). In earlier versions, it raises `asyncio.TimeoutError`. Both are `Exception` subclasses, so they'll be caught by `except Exception`.

But wait - what about `CancelledError`? In Python 3.9+, `CancelledError` is a subclass of `BaseException`, not `Exception`. So `except Exception` won't catch it. Good, that's what we want - we re-raise it.

Actually, let me re-read the spec: "If a call raises an exception (any Exception subclass), retry it". So we only retry on `Exception` subclasses, not `BaseException` like `CancelledError`. My code handles this correctly.

Let me also think about edge cases:
- `retries = 0` means only 1 attempt total.
- `timeout = None` means no timeout.
- Empty items returns `[]`.

I think the code looks good. Let me also consider: what if `func` is not a coroutine function but returns a coroutine? `await func(x)` should work either way as long as `func(x)` returns an awaitable.

Actually, wait. Let me re-read: "call `await func(x)`". So `func(x)` should return an awaitable. My code does `await func(x)` which is correct.

One more thing: the spec says "If the task running `gather_limited` is cancelled, cancel every call of `func` that is still running, do not start any new ones, and let the `CancelledError` propagate."

With `asyncio.gather`, when the outer task is cancelled, all child tasks are cancelled. Tasks that haven't started yet (waiting for semaphore) will also be cancelled. This satisfies "do not start any new ones".

But wait, there's a subtlety with `asyncio.gather`. In Python 3.11+, if one task in `gather` is cancelled, it doesn't necessarily cancel the others unless the `gather` itself is cancelled. Let me think...

Actually, when the outer task (the one calling `gather_limited`) is cancelled, the `await asyncio.gather(...)` will receive the cancellation. `asyncio.gather` will then cancel all its child tasks. This is the correct behavior.

Let me verify: when you cancel a task that's awaiting `asyncio.gather`, the `gather` future gets cancelled, which cancels all the child tasks. Yes, this is correct.

Actually, I want to double-check one thing. In Python 3.12, `asyncio.gather` behavior: "If gather() is cancelled, all submitted awaitables (that have not completed yet) are also cancelled." Yes, this is what we want.

I think my solution is correct. Let me finalize it.

Actually, one more consideration: the `asyncio.wait_for` function. When it times out, it cancels the inner task and raises `TimeoutError`. But what if the inner task catches the cancellation? In that case, `wait_for` still raises `TimeoutError`. This is fine for our purposes.

Also, I should make sure that `TimeoutError` is properly handled. In Python 3.11+, `asyncio.TimeoutError` is `TimeoutError` (the built-in). In Python 3.10 and earlier, `asyncio.TimeoutError` is a separate class that inherits from `Exception`. Either way, it's caught by `except Exception`.

Let me finalize the code. I think it's clean and correct.

Wait, one more thought: should I use `asyncio.wait_for` or `asyncio.timeout` (Python 3.11+)? The spec says "Use only the standard library (asyncio)". Both are standard library. But `asyncio.wait_for` is more compatible across versions. Let me stick with `asyncio.wait_for`.

Actually, I realize there might be an issue with `asyncio.wait_for` and cancellation. If the outer task is cancelled while `wait_for` is running, `wait_for` will cancel the inner task and then the `CancelledError` will propagate. This is correct behavior.

Let me also think about whether I need to handle the case where `func(x)` itself raises `CancelledError`. In that case, it should propagate (not be retried), which is what my code does since `CancelledError` is not caught by `except Exception`.

I'm satisfied with the solution. Let me write the final version.