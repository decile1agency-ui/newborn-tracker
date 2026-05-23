from src.binance.client import BinanceClient


class BinanceAPI:
    def __init__(self, client: BinanceClient):
        self.client = client

    async def exchange_info(self) -> dict:
        return await self.client.get("/eapi/v1/exchangeInfo")

    async def mark_price(self, symbol: str) -> list:
        return await self.client.get("/eapi/v1/mark", {"symbol": symbol})

    async def ticker(self, symbol: str) -> list:
        return await self.client.get("/eapi/v1/ticker", {"symbol": symbol})

    async def index_price(self, underlying: str = "ETHUSDT") -> dict:
        return await self.client.get("/eapi/v1/index", {"underlying": underlying})
