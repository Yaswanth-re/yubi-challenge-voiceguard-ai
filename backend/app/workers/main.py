import asyncio
import logging
import signal
import sys

import structlog

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s %(message)s",
)
logger = logging.getLogger(__name__)


async def main():
    from app.workers.event_processor import processor

    loop = asyncio.get_event_loop()

    def shutdown(signum, frame):
        logger.info("Shutdown signal received")
        processor.stop()

    signal.signal(signal.SIGTERM, shutdown)
    signal.signal(signal.SIGINT, shutdown)

    logger.info("VoiceGuard AI Worker starting...")
    await processor.run()


if __name__ == "__main__":
    asyncio.run(main())
