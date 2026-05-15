import asyncio
import logging

from apscheduler.schedulers.background import BackgroundScheduler

from app.config import SCHEDULER_INTERVAL_MINUTES
from app.database import async_session
from app.services.order_service import promote_pending_orders

logger = logging.getLogger(__name__)

scheduler = BackgroundScheduler()


async def _promote_pending() -> None:
    async with async_session() as db:
        count = await promote_pending_orders(db)
        if count:
            logger.info("Promoted %d PENDING order(s) to PROCESSING", count)


def promote_pending_job() -> None:
    """Sync wrapper called by APScheduler — runs the async function in a new loop."""
    asyncio.run(_promote_pending())


def start_scheduler() -> None:
    scheduler.add_job(
        promote_pending_job,
        "interval",
        minutes=SCHEDULER_INTERVAL_MINUTES,
        id="promote_pending_orders",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(
        "Scheduler started — promoting PENDING orders every %d minute(s)",
        SCHEDULER_INTERVAL_MINUTES,
    )


def stop_scheduler() -> None:
    scheduler.shutdown(wait=False)
    logger.info("Scheduler stopped")