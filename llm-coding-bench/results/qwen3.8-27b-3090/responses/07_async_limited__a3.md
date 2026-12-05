```python
import asyncio


async def gather_limited(
    func,
    items,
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

    results: list = [None] * len(items)
    semaphore = asyncio.Semaphore(limit)

    async def _process(index: int, item) -> None:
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
                except Exception as exc:
                    last_exception = exc
        results[index] = last_exception

    tasks = [asyncio.create_task(_process(i, item)) for i, item in enumerate(items)]
    await asyncio.gather(*tasks)
    return results
```