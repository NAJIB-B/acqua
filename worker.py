import asyncio
from sqlalchemy.ext.asyncio import AsyncSession
from shared_logging import get_service_logger
logger = get_service_logger("notification-service")
from AUTH_SERVICE.services.notification_service import NotificationService
from database import get_intaris_db
# ... other imports

async def main_worker_loop():
    """
    Main loop to run the notification queue processor continuously.
    """
    try:
        while True:
            # Create a new session for each loop iteration
            logger.info("Starting new round")
            async for session in get_intaris_db():
                processed_count = await NotificationService.process_notification_queue(session)
                if processed_count > 0:
                    logger.info(f"Worker processed {processed_count} notifications. Waiting for next run...")
                else:
                    logger.info("No notifications to process. Waiting...")

            # Wait for a period before checking for new emails again
            await asyncio.sleep(30)

    except asyncio.CancelledError:
        logger.warning("Worker received shutdown signal. Exiting...")
    except Exception as e:
        logger.error(f"Main worker loop failed with error: {e}")
    finally:
        logger.info("Worker has shut down.")

if __name__ == "__main__":
    logger.info("Starting notification queue worker...")
    asyncio.run(main_worker_loop())