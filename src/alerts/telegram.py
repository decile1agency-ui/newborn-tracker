from telegram import Bot
from loguru import logger
from src.config import settings


def format_alert(
    symbol: str,
    side: str,
    strike: float,
    hours_ago: float,
    dte: float,
    peak_mark: float,
    current_mark: float,
    peak_iv: float,
    current_iv: float,
    spot: float,
    spot_change_pct: float,
    snapshot_count: int,
) -> str:
    pct_off_peak = ((peak_mark - current_mark) / peak_mark) * 100 if peak_mark else 0
    return (
        f"\U0001f3af NEWBORN REVERSAL\n"
        f"Symbol: {symbol}\n"
        f"Side: {side} @ {strike}\n"
        f"Listed: {hours_ago:.1f}h ago | DTE: {dte:.1f}\n"
        f"Peak mark: ${peak_mark:.4f} → Now: ${current_mark:.4f} ({pct_off_peak:.1f}%)\n"
        f"IV: {peak_iv:.1f}% → {current_iv:.1f}%\n"
        f"Spot: ${spot:.2f} (4h Δ: {spot_change_pct:.2f}%)\n"
        f"Snapshot count: {snapshot_count}"
    )


async def send_alert(text: str):
    if not settings.telegram_bot_token or not settings.telegram_chat_id:
        logger.warning("Telegram not configured, skipping alert")
        return
    try:
        bot = Bot(token=settings.telegram_bot_token)
        async with bot:
            await bot.send_message(chat_id=settings.telegram_chat_id, text=text)
        logger.info("Telegram alert sent")
    except Exception as exc:
        logger.error(f"Telegram send error: {exc}")
        raise
