import asyncio


async def gather_limited(func, items, *, limit, retries=0, timeout=None):
    if limit < 1:
        raise ValueError("limit must be >= 1")
    items = list(items)
    sem = asyncio.Semaphore(limit)

    async def one(x):
        last = None
        for _ in range(retries + 1):
            async with sem:
                try:
                    if timeout is None:
                        return await func(x)
                    return await asyncio.wait_for(func(x), timeout)
                except asyncio.TimeoutError as e:
                    last = e if isinstance(e, TimeoutError) else TimeoutError()
                except Exception as e:
                    last = e
        return last

    tasks = [asyncio.ensure_future(one(x)) for x in items]
    try:
        return list(await asyncio.gather(*tasks))
    except asyncio.CancelledError:
        for t in tasks:
            t.cancel()
        await asyncio.gather(*tasks, return_exceptions=True)
        raise
