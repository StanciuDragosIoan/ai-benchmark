Let me analyze the requirements carefully:

1. `async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list`
2. For each element `x` of `items`, call `await func(x)`
3. At most `limit` calls of `func` running simultaneously. `limit < 1` raises `ValueError` before anything runs.
4. Return results in same order as `items`.
5. If a call raises an exception (any `Exception` subclass), retry up to `retries` extra attempts. A retry also counts against `limit`.
6. If `timeout` is set, each individual attempt is limited to `timeout` seconds. An attempt that takes longer is cancelled and counts as a failed attempt with `TimeoutError`.
7. If all attempts for an item fail, put the exception from the last attempt into the result list at that item's position.
8. If the task running `gather_limited` is cancelled, cancel every call of `func` still running, do not start new ones, let `CancelledError` propagate.
9. Use only standard library (`asyncio`). Empty `items` returns `[]`.

Let me think about the design:

- I need a semaphore to limit concurrent calls to `limit`.
- I need to process items in order, but with concurrency limited by the semaphore.
- For each item, I need to handle retries and timeout.
- On cancellation, I need to cancel all running tasks.

Approach:
1. Validate `limit >= 1`, raise `ValueError` if not.
2. Convert `items` to a list (to handle iterables).
3. If empty, return `[]`.
4. Create a semaphore with `limit`.
5. For each item, create a task that:
   - Acquires the semaphore
   - Tries to call `func(x)` with timeout
   - On exception (not CancelledError), retries up to `retries` times
   - On timeout, treats as failed attempt with TimeoutError
   - If all attempts fail, stores the last exception
6. Use `asyncio.gather` or manage tasks manually.

Wait, I need to be careful about cancellation. If the outer task is cancelled, I need to cancel all running `func` calls.

Let me think about this more carefully:

- I'll create a task for each item.
- Each task acquires the semaphore, then attempts the call.
- I'll use `asyncio.gather` with `return_exceptions=False` but handle exceptions within each task.

Actually, let me reconsider. The requirement says:
- "If all attempts for an item fail, put the exception from the last attempt into the result list in that item's position instead of raising."

So exceptions are caught and stored in the result list. This means I should handle exceptions within each per-item coroutine.

For cancellation:
- "If the task running `gather_limited` is cancelled, cancel every call of `func` that is still running, do not start any new ones, and let the `CancelledError` propagate."

This means I need to handle `CancelledError` specially - it should NOT be caught by the retry logic (since it's not an `Exception` subclass in Python 3.9+, it's a `BaseException`). Actually, in Python 3.9+, `CancelledError` inherits from `BaseException`, not `Exception`. So catching `Exception` won't catch `CancelledError`. Good.

But I need to make sure that when cancellation happens, all running tasks are cancelled. Let me use a pattern where I create all tasks, and if the outer coroutine is cancelled, I cancel all tasks.

Let me think about the structure:

```python
import asyncio

async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    
    items = list(items)
    if not items:
        return []
    
    semaphore = asyncio.Semaphore(limit)
    results = [None] * len(items)
    
    async def process_item(index, item):
        last_exception = None
        for attempt in range(retries + 1):
            async with semaphore:
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(item), timeout=timeout)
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
    
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        for task in tasks:
            if not task.done():
                task.cancel()
        # Wait for all tasks to finish cancellation
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
    
    return results
```

Wait, there's a problem. When `asyncio.gather` is cancelled, it cancels all its child tasks. But I need to make sure that the cancellation propagates properly.

Actually, let me reconsider. When the outer task is cancelled:
1. `asyncio.gather` will receive the cancellation
2. `asyncio.gather` will cancel all its child tasks
3. The child tasks will receive `CancelledError`
4. The `CancelledError` should propagate out of `gather_limited`

But there's a subtlety: if I'm inside the `except asyncio.CancelledError` block and I try to `await asyncio.gather(*tasks, return_exceptions=True)`, that might not work because we're already in a cancelled state.

Actually, in Python 3.9+, when a task is cancelled, the `CancelledError` is raised at the next `await` point. If I catch it and try to await something else, it might work or might not depending on the implementation.

Let me think about this differently. A better approach might be:

```python
import asyncio

async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    
    items = list(items)
    if not items:
        return []
    
    semaphore = asyncio.Semaphore(limit)
    results = [None] * len(items)
    
    async def process_item(index, item):
        last_exception = None
        for attempt in range(retries + 1):
            async with semaphore:
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(item), timeout=timeout)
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
    
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        # Cancel all tasks that haven't finished
        for task in tasks:
            if not task.done():
                task.cancel()
        # We need to wait for them to actually cancel, but we're in a cancelled state
        # Use shield or just let it propagate
        raise
    
    return results
```

Hmm, but the issue is: when `asyncio.gather` is cancelled (because the outer task is cancelled), it already cancels all child tasks. So the `except asyncio.CancelledError` block might be redundant in terms of cancelling tasks. But the requirement says "cancel every call of `func` that is still running, do not start any new ones".

Actually, `asyncio.gather` when cancelled does cancel all its children. So that should handle it. But I need to make sure the `CancelledError` propagates.

Wait, there's another issue. If I use `asyncio.wait_for`, and the outer task is cancelled, `wait_for` will propagate the cancellation to the inner task. That should be fine.

But there's a subtlety with `asyncio.wait_for` and cancellation. In Python 3.9+, `asyncio.wait_for` properly handles cancellation.

Let me also consider: what if `func(item)` is a coroutine (not a task)? `asyncio.wait_for` expects an awaitable. If `func(item)` returns a coroutine, `wait_for` will wrap it in a task. That should be fine.

Actually wait - `asyncio.wait_for` in Python 3.11+ has some changes. Let me make sure I'm using it correctly.

In Python 3.11+, `asyncio.wait_for` is:
```python
async def wait_for(fut, timeout):
    ...
```

It takes an awaitable and a timeout. If the timeout expires, it cancels the future and raises `TimeoutError`.

One issue: if `func(item)` returns a coroutine, and I pass it to `wait_for`, `wait_for` will create a task from it. If that task is cancelled (due to timeout or outer cancellation), the coroutine will be cancelled. Good.

But what about the case where `func(item)` is already a task? The problem statement says "call `await func(x)`", so `func(x)` should return an awaitable (coroutine). I'll assume it returns a coroutine.

Let me also think about the `TimeoutError` case. When `asyncio.wait_for` times out, it raises `TimeoutError`. I catch that and store it as the last exception. Good.

Now, about the cancellation handling. Let me think about what happens step by step:

1. `gather_limited` is running, has created tasks and is awaiting `asyncio.gather(*tasks)`.
2. The outer task is cancelled.
3. `asyncio.gather` receives the cancellation.
4. `asyncio.gather` cancels all its child tasks (the `process_item` tasks).
5. Each `process_item` task, if it's in the middle of `await func(item)` or `await asyncio.wait_for(...)`, will receive `CancelledError`.
6. The `CancelledError` propagates up through `process_item` (since I re-raise it).
7. `asyncio.gather` sees that all tasks are done (cancelled), and raises `CancelledError`.
8. My `except asyncio.CancelledError` block catches it.
9. I re-raise it.

This seems correct. But wait - in step 4, `asyncio.gather` cancels the tasks. But what if a task is waiting on the semaphore? It will also be cancelled. Good.

Actually, I realize there might be an issue. When `asyncio.gather` is cancelled, it cancels all children and then raises `CancelledError`. But if I catch that `CancelledError` and try to do more work (like cancelling tasks that aren't done), I might be in a problematic state.

Let me simplify: since `asyncio.gather` already handles cancelling all children when it's cancelled, I just need to let the `CancelledError` propagate.

```python
try:
    await asyncio.gather(*tasks)
except asyncio.CancelledError:
    raise
```

Actually, I don't even need the try/except if I just let it propagate naturally. But I should make sure I'm not accidentally catching it.

Wait, there's another issue. What if some tasks complete successfully and others are cancelled? `asyncio.gather` by default (without `return_exceptions=True`) will raise the first exception. If a task is cancelled, it raises `CancelledError`. So `asyncio.gather` will raise `CancelledError` if any task is cancelled.

But what if a task raises a regular exception? Well, in my design, `process_item` catches all `Exception` subclasses and stores them in `results`. So `process_item` should never raise a regular exception. It only raises `CancelledError` (which it re-raises).

So `asyncio.gather(*tasks)` should either:
- Complete successfully (all tasks done, results filled)
- Raise `CancelledError` (if cancelled)

This seems clean. Let me also handle the edge case where `items` is a generator or other iterable - I convert it to a list first.

Let me also think about whether I need to handle the case where `func` is not async. The problem says "call `await func(x)`", so `func(x)` must return an awaitable. I'll assume it does.

One more thing: the `asyncio.wait_for` behavior. In Python 3.11+, if the timeout is 0 or negative, it immediately raises `TimeoutError`. I'll just pass it through.

Actually, let me re-read the requirement: "If `timeout` is set, each individual attempt is limited to `timeout` seconds". So `timeout` is per-attempt, not per-item. My implementation does this correctly since I call `wait_for` inside the retry loop.

Let me also consider: what if `timeout` is `None`? Then I don't use `wait_for` at all. My code handles this with the `if timeout is not None` check.

Let me also think about whether I should use `asyncio.shield` anywhere. I don't think so, because:
- For timeout: `wait_for` handles it.
- For cancellation: I want the cancellation to propagate.

I think my implementation is correct. Let me write the final version:

```python
import asyncio


async def gather_limited(func, items, *, limit: int, retries: int = 0, timeout: float | None = None) -> list:
    if limit < 1:
        raise ValueError("limit must be >= 1")
    
    items = list(items)
    if not items:
        return []
    
    semaphore = asyncio.Semaphore(limit)
    results: list = [None] * len(items)
    
    async def process_item(index: int, item) -> None:
        last_exception: BaseException | None = None
        for _ in range(retries + 1):
            async with semaphore:
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(item), timeout=timeout)
                    else:
                        result = await func(item)
                    results[index] = result
                    return
                except asyncio.CancelledError:
                    raise
                except TimeoutError as e:
                    last_exception = e
                except Exception as e:
                    last_exception = e
        results[index] = last_exception
    
    tasks = [asyncio.create_task(process_item(i, item)) for i, item in enumerate(items)]
    
    try:
        await asyncio.gather(*tasks)
    except asyncio.CancelledError:
        for task in tasks:
            if not task.done():
                task.cancel()
        raise
    
    return results
```

Wait, I need to double-check: when `asyncio.gather` is cancelled, does it cancel all its children? Let me verify.

From the Python docs: "If gather() is cancelled, all submitted awaitables (that have not completed yet) are also cancelled."

Yes, so `asyncio.gather` handles the cancellation of children. My extra `for task in tasks: task.cancel()` is redundant but harmless (cancelling an already-cancelled task is a no-op).

Actually, wait. There's a subtlety. When `asyncio.gather` is cancelled, it cancels the children and then waits for them to finish. But if I'm in the `except` block, the `CancelledError` has already been raised. The children should already be in the process of being cancelled.

Actually, I think the flow is:
1. Outer task is cancelled.
2. `asyncio.gather` (which is the current await) receives the cancellation.
3. `asyncio.gather` cancels all children.
4. `asyncio.gather` waits for all children to complete (they should complete quickly since they're being cancelled).
5. `asyncio.gather` raises `CancelledError`.
6. My `except` block runs.
7. I re-raise.

So by the time my `except` block runs, all children should already be cancelled. The extra `task.cancel()` calls are just safety.

But wait, there's a potential issue: in step 4, `asyncio.gather` waits for children. But we're in a cancelled state. Can we still await? In Python 3.9+, I believe `asyncio.gather` handles this internally - it uses `asyncio.shield` or similar mechanisms to wait for children even when the parent is cancelled.

Actually, looking at the CPython source, when `gather` is cancelled, it cancels all children and then does `await asyncio.gather(*children, return_exceptions=True)` to wait for them. But since the parent is cancelled, this inner gather might also be cancelled...

Hmm, this is getting complicated. Let me look at this from a different angle.

Actually, in Python 3.11+, the implementation of `gather` when cancelled is:
1. Cancel all children.
2. Raise CancelledError immediately (without waiting for children).

Wait no, let me check. From the docs: "If gather() is cancelled, all submitted awaitables (that have not completed yet) are also cancelled."

It says they are cancelled, but doesn't explicitly say it waits for them. In practice, I think `gather` does wait for them to finish before raising.

But actually, for our purposes, it doesn't matter much. The key requirement is:
- Cancel every call of `func` that is still running ✓ (gather does this)
- Do not start any new ones ✓ (no new tasks are created after the initial batch)
- Let the `CancelledError` propagate ✓ (we re-raise)

I think my implementation is correct. Let me also make sure I handle the case where `func(item)` might not be a coroutine but some other awaitable. `asyncio.wait_for` accepts any awaitable, and `await func(item)` works with any awaitable. So this should be fine.

One more consideration: the `asyncio.wait_for` function. In Python 3.11+, it was reimplemented. In earlier versions (3.8-3.10), it used `ensure_future` internally. The behavior should be the same: if the timeout expires, the inner task is cancelled and `TimeoutError` is raised.

But there's a subtlety: if the outer task is cancelled while `wait_for` is waiting, `wait_for` should propagate the cancellation to the inner task and then raise `CancelledError`. This is the correct behavior.

I'm satisfied with my implementation. Let me finalize it.

Actually, one more thought: should I use `asyncio.wait_for` or implement the timeout manually? `asyncio.wait_for` is the standard way and is in the standard library, so I'll use it.

Also, I should consider: what if `timeout` is 0? `asyncio.wait_for` with timeout=0 will immediately check if the future is done. If not, it will cancel it and raise `TimeoutError`. This seems like reasonable behavior.

What if `timeout` is negative? Same as 0, I think.

Let me finalize my solution. I think it's correct and handles all the edge cases.

Wait, one more thing: the type hint says `float | None`. This syntax requires Python 3.10+. I'll use it as specified.

Also, I should make sure the module is self-contained and can be saved as `solution.py`.

Let me write the final version: