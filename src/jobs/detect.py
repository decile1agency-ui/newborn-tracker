import json
from datetime import datetime, timezone, timedelta
from zoneinfo import ZoneInfo
from loguru import logger
from src.db.session import SessionLocal
from src.db.models import Contract, Snapshot, Alert
from src.binance.endpoints import BinanceAPI
from src.signals.reversal import check_reversal
from src.alerts.telegram import format_alert, send_alert

ET = ZoneInfo("America/New_York")


def _is_trading_hours() -> bool:
    now_et = datetime.now(ET)
    return 10 <= now_et.hour < 19


async def detect_job(api: BinanceAPI):
    if not _is_trading_hours():
        logger.debug("Outside trading hours, skipping detect")
        return

    logger.info("Running detect job")
    session = SessionLocal()
    try:
        contracts = (
            session.query(Contract)
            .filter(Contract.tracking_active == True)
            .all()
        )
        if not contracts:
            return

        current_spot = 0.0
        try:
            index_data = await api.index_price()
            current_spot = float(index_data.get("indexPrice", 0))
        except Exception as exc:
            logger.warning(f"Failed to get index price: {exc}")
            return

        now = datetime.now(timezone.utc)
        four_hours_ago = now - timedelta(hours=4)

        for contract in contracts:
            try:
                mark_data = await api.mark_price(contract.symbol)
                if not isinstance(mark_data, list) or not mark_data:
                    continue
                current_mark = float(mark_data[0].get("markPrice", 0))
                current_iv = float(mark_data[0].get("markIV", 0))
            except Exception:
                continue

            old_snap = (
                session.query(Snapshot)
                .filter(Snapshot.symbol == contract.symbol, Snapshot.ts <= four_hours_ago)
                .order_by(Snapshot.ts.desc())
                .first()
            )
            spot_4h_ago = old_snap.spot if old_snap else None

            has_prior = (
                session.query(Alert)
                .filter(Alert.symbol == contract.symbol)
                .first()
                is not None
            )

            if not check_reversal(
                listing_mark=contract.listing_mark or 0,
                peak_mark=contract.peak_mark or 0,
                peak_iv=contract.peak_iv or 0,
                current_mark=current_mark,
                current_iv=current_iv,
                current_spot=current_spot,
                spot_4h_ago=spot_4h_ago,
                expiry_date=contract.expiry_date,
                has_prior_alert=has_prior,
            ):
                continue

            hours_ago = (now - contract.onboard_ts).total_seconds() / 3600
            dte = (contract.expiry_date - now).total_seconds() / 86400
            spot_change_pct = 0.0
            if spot_4h_ago and spot_4h_ago > 0:
                spot_change_pct = ((current_spot - spot_4h_ago) / spot_4h_ago) * 100

            snap_count = (
                session.query(Snapshot)
                .filter(Snapshot.symbol == contract.symbol)
                .count()
            )

            payload = {
                "symbol": contract.symbol,
                "side": contract.side,
                "strike": contract.strike,
                "hours_ago": hours_ago,
                "dte": dte,
                "peak_mark": contract.peak_mark,
                "current_mark": current_mark,
                "peak_iv": contract.peak_iv,
                "current_iv": current_iv,
                "spot": current_spot,
                "spot_change_pct": spot_change_pct,
                "snapshot_count": snap_count,
            }

            alert = Alert(
                symbol=contract.symbol,
                alert_type="reversal",
                triggered_ts=now,
                payload_json=json.dumps(payload),
                sent=False,
            )
            session.add(alert)

            message = format_alert(
                symbol=contract.symbol,
                side=contract.side or "?",
                strike=contract.strike or 0,
                hours_ago=hours_ago,
                dte=dte,
                peak_mark=contract.peak_mark or 0,
                current_mark=current_mark,
                peak_iv=contract.peak_iv or 0,
                current_iv=current_iv,
                spot=current_spot,
                spot_change_pct=spot_change_pct,
                snapshot_count=snap_count,
            )

            try:
                await send_alert(message)
                alert.sent = True
            except Exception as exc:
                logger.error(f"Alert send failed for {contract.symbol}: {exc}")

            session.commit()
            logger.info(f"Reversal alert fired for {contract.symbol}")

    except Exception:
        session.rollback()
        raise
    finally:
        session.close()
