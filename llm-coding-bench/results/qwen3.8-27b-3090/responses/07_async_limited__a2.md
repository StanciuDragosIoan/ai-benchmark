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