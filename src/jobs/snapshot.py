from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from loguru import logger
from src.db.session import SessionLocal
from src.db.models import Contract, Snapshot
from src.binance.endpoints import BinanceAPI
from src.config import settings

ET = ZoneInfo("America/New_York")


def _is_trading_hours() -> bool:
    now_et = datetime.now(ET)
    return 10 <= now_et.hour < 19


async def snapshot_job(api: BinanceAPI):
    if not _is_trading_hours():
        logger.debug("Outside trading hours, skipping snapshot")
        return

    logger.info("Running snapshot job")
    session = SessionLocal()
    try:
        contracts = (
            session.query(Contract)
            .filter(Contract.tracking_active == True)
            .all()
        )
        if not contracts:
            logger.info("No active contracts to snapshot")
            return

        now = datetime.now(timezone.utc)

        spot = 0.0
        try:
            index_data = await api.index_price()
            spot = float(index_data.get("indexPrice", 0))
        except Exception as exc:
            logger.warning(f"Failed to get index price: {exc}")

        for contract in contracts:
            hours_since_listing = (now - contract.onboard_ts).total_seconds() / 3600
            hours_to_expiry = (contract.expiry_date - now).total_seconds() / 3600

            if hours_to_expiry < 4 or hours_since_listing > settings.max_tracking_hours:
                contract.tracking_active = False
                logger.info(f"Deactivated {contract.symbol}")
                continue

            mark_price = 0.0
            iv = 0.0
            try:
                mark_data = await api.mark_price(contract.symbol)
                if isinstance(mark_data, list) and mark_data:
                    mark_price = float(mark_data[0].get("markPrice", 0))
                    iv = float(mark_data[0].get("markIV", 0))
            except Exception as exc:
                logger.warning(f"Failed to get mark for {contract.symbol}: {exc}")
                continue

            oi = 0.0
            volume = 0.0
            bid = 0.0
            ask = 0.0
            try:
                ticker_data = await api.ticker(contract.symbol)
                if isinstance(ticker_data, list) and ticker_data:
                    t = ticker_data[0]
                    oi = float(t.get("openInterest", 0))
                    volume = float(t.get("volume", 0))
                    bid = float(t.get("bidPrice", 0))
                    ask = float(t.get("askPrice", 0))
            except Exception as exc:
                logger.warning(f"Failed to get ticker for {contract.symbol}: {exc}")

            snapshot = Snapshot(
                symbol=contract.symbol,
                ts=now,
                mark_price=mark_price,
                iv=iv,
                spot=spot,
                oi=oi,
                volume_24h=volume,
                bid=bid,
                ask=ask,
            )
            session.add(snapshot)

            if mark_price > (contract.peak_mark or 0):
                contract.peak_mark = mark_price
                contract.peak_ts = now
            if iv > (contract.peak_iv or 0):
                contract.peak_iv = iv

        session.commit()
        logger.info(f"Snapshot: updated {len(contracts)} contracts")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
