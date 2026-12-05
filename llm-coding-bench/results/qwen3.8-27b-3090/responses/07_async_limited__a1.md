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

    async def _process_item(x: Any) -> Any:
        async with semaphore:
            last_exc: Exception | None = None
            for _ in range(retries + 1):
                try:
                    if timeout is not None:
                        result = await asyncio.wait_for(func(x), timeout=timeout)
                    else:
                        result = await func(x)
                    return result
                except asyncio.CancelledError:
                    raise
                except Exception as exc:
                    last_exc = exc
            return last_exc

    results = await asyncio.gather(*(_process_item(x) for x in items))
    return list(results)
```