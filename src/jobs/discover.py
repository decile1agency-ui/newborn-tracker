from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from loguru import logger
from src.db.session import SessionLocal
from src.db.models import Contract, Snapshot
from src.binance.endpoints import BinanceAPI

ET = ZoneInfo("America/New_York")


def _is_trading_hours() -> bool:
    now_et = datetime.now(ET)
    return 10 <= now_et.hour < 19


async def discover_job(api: BinanceAPI):
    if not _is_trading_hours():
        logger.debug("Outside trading hours, skipping discover")
        return

    logger.info("Running discover job")
    data = await api.exchange_info()

    now = datetime.now(timezone.utc)
    cutoff = now - timedelta(hours=25)

    session = SessionLocal()
    try:
        new_count = 0
        for sym_info in data.get("optionSymbols", []):
            if sym_info.get("underlying") != "ETHUSDT":
                continue

            onboard_ms = sym_info.get("onboardDate", 0)
            onboard_dt = datetime.fromtimestamp(onboard_ms / 1000, tz=timezone.utc)
            if onboard_dt < cutoff:
                continue

            expiry_ms = sym_info.get("expiryDate", 0)
            expiry_dt = datetime.fromtimestamp(expiry_ms / 1000, tz=timezone.utc)
            dte = (expiry_dt - onboard_dt).total_seconds() / 86400
            if dte > 4:
                continue

            symbol = sym_info["symbol"]
            if session.get(Contract, symbol):
                continue

            mark_price = 0.0
            iv = 0.0
            try:
                mark_data = await api.mark_price(symbol)
                if isinstance(mark_data, list) and mark_data:
                    mark_price = float(mark_data[0].get("markPrice", 0))
                    iv = float(mark_data[0].get("markIV", 0))
            except Exception as exc:
                logger.warning(f"Failed to get mark for {symbol}: {exc}")

            spot = 0.0
            try:
                index_data = await api.index_price()
                spot = float(index_data.get("indexPrice", 0))
            except Exception as exc:
                logger.warning(f"Failed to get index price: {exc}")

            side_raw = sym_info.get("side", "")
            side = side_raw[0] if side_raw else "?"
            strike = float(sym_info.get("strikePrice", 0))

            contract = Contract(
                symbol=symbol,
                strike=strike,
                expiry_date=expiry_dt,
                side=side,
                onboard_ts=onboard_dt,
                listing_spot=spot,
                listing_iv=iv,
                listing_mark=mark_price,
                dte_at_listing=dte,
                tracking_active=True,
                peak_mark=mark_price,
                peak_iv=iv,
                peak_ts=now,
            )
            session.add(contract)

            snapshot = Snapshot(
                symbol=symbol,
                ts=now,
                mark_price=mark_price,
                iv=iv,
                spot=spot,
                oi=0,
                volume_24h=0,
                bid=0,
                ask=0,
            )
            session.add(snapshot)
            new_count += 1

        session.commit()
        logger.info(f"Discover: {new_count} new contracts")
    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
