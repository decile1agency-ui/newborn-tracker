import asyncio
import os
import sys
from datetime import datetime, timezone

from aiohttp import web
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.interval import IntervalTrigger
from loguru import logger

from src.config import settings
from src.db.session import init_db, SessionLocal
from src.db.models import Contract, Snapshot
from src.binance.client import BinanceClient
from src.binance.endpoints import BinanceAPI
from src.jobs.discover import discover_job
from src.jobs.snapshot import snapshot_job
from src.jobs.detect import detect_job

client = BinanceClient()
api = BinanceAPI(client)


async def health(request):
    session = SessionLocal()
    try:
        tracked = session.query(Contract).filter(Contract.tracking_active == True).count()
        last_snap = session.query(Snapshot).order_by(Snapshot.ts.desc()).first()
        last_ts = last_snap.ts.isoformat() if last_snap else None
    finally:
        session.close()
    return web.json_response({
        "status": "ok",
        "tracked_contracts": tracked,
        "last_snapshot_ts": last_ts,
    })


async def run_discover():
    try:
        await discover_job(api)
    except Exception as exc:
        logger.error(f"Discover job failed: {exc}")


async def run_snapshot():
    try:
        await snapshot_job(api)
    except Exception as exc:
        logger.error(f"Snapshot job failed: {exc}")


async def run_detect():
    try:
        await detect_job(api)
    except Exception as exc:
        logger.error(f"Detect job failed: {exc}")


async def main():
    logger.remove()
    logger.add(sys.stderr, level=settings.log_level)

    if settings.database_url.startswith("sqlite"):
        os.makedirs("data", exist_ok=True)

    init_db()
    await client.start()

    scheduler = AsyncIOScheduler()
    scheduler.add_job(
        run_discover,
        IntervalTrigger(minutes=settings.discover_interval_minutes),
        id="discover",
        next_run_time=datetime.now(timezone.utc),
    )
    scheduler.add_job(
        run_snapshot,
        IntervalTrigger(minutes=settings.snapshot_interval_minutes),
        id="snapshot",
        next_run_time=datetime.now(timezone.utc),
    )
    scheduler.add_job(
        run_detect,
        IntervalTrigger(minutes=settings.snapshot_interval_minutes),
        id="detect",
        next_run_time=datetime.now(timezone.utc),
    )
    scheduler.start()

    port = int(os.environ.get("PORT", settings.port))
    app = web.Application()
    app.router.add_get("/health", health)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", port)
    await site.start()

    logger.info(f"Newborn Tracker started on :{port}")

    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        scheduler.shutdown()
        await client.close()
        await runner.cleanup()


if __name__ == "__main__":
    asyncio.run(main())
