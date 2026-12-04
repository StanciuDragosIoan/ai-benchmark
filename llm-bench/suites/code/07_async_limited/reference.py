import asyncio


async def run_limited(factories, limit):
    if limit < 1:
        raise ValueError("limit")
    sem = asyncio.Semaphore(limit)

    async def one(f):
        async with sem:
            return await f()

    return await asyncio.gather(*(one(f) for f in factories))
