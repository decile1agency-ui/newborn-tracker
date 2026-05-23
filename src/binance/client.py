import asyncio
import random
import aiohttp
from loguru import logger

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/125.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:128.0) Gecko/20100101 Firefox/128.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10.15; rv:127.0) Gecko/20100101 Firefox/127.0",
]

BASE_URL = "https://eapi.binance.com"
MAX_RETRIES = 5


class BinanceClient:
    def __init__(self):
        self._session: aiohttp.ClientSession | None = None

    async def start(self):
        self._session = aiohttp.ClientSession(
            timeout=aiohttp.ClientTimeout(total=30),
        )

    async def close(self):
        if self._session:
            await self._session.close()

    async def get(self, path: str, params: dict | None = None) -> dict | list:
        if not self._session:
            await self.start()

        url = f"{BASE_URL}{path}"
        for attempt in range(MAX_RETRIES):
            try:
                headers = {"User-Agent": random.choice(USER_AGENTS)}
                async with self._session.get(url, params=params, headers=headers) as resp:
                    logger.info(f"GET {path} -> {resp.status}")
                    if resp.status == 200:
                        return await resp.json()
                    if resp.status in (418, 429, 500, 502, 503):
                        wait = 2 ** (attempt + 1)
                        logger.warning(f"{resp.status} on {path}, backoff {wait}s")
                        await asyncio.sleep(wait)
                        continue
                    text = await resp.text()
                    raise RuntimeError(f"HTTP {resp.status} on {path}: {text}")
            except (aiohttp.ClientError, asyncio.TimeoutError) as exc:
                wait = 2 ** (attempt + 1)
                logger.warning(f"Request error on {path}: {exc}, backoff {wait}s")
                if attempt < MAX_RETRIES - 1:
                    await asyncio.sleep(wait)

        raise RuntimeError(f"Failed after {MAX_RETRIES} retries: {path}")
