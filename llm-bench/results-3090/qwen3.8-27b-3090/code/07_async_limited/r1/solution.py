import asyncio


async def run_limited(factories, limit):
    if limit < 1:
        raise ValueError("limit must be >= 1")
    if not factories:
        return []

    sem = asyncio.Semaphore(limit)

    async def _run_one(factory):
        async with sem:
            return await factory()

    results = await asyncio.gather(*(_run_one(f) for f in factories))
    return list(results)
