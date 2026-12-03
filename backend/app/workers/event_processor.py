import asyncio
import logging
import signal
import sys
from typing import Dict, Any

from sqlalchemy import select

from app.core.config import settings
from app.core.database import async_session
from app.models.conversation import ConversationEvent
from app.services.evaluation.safety_evaluator import safety_evaluator
from app.services.kafka.consumer import KafkaConsumer
from app.services.kafka.producer import kafka_producer
from app.utils.metrics import (
    events_processed_counter,
    evaluation_failures_counter,
    duplicate_events_counter,
    evaluation_latency_histogram,
)

logger = logging.getLogger(__name__)


class EventProcessor:
    def __init__(self):
        self.consumer = KafkaConsumer(group_id=settings.KAFKA_CONSUMER_GROUP)
        self._running = False

    async def process_event(self, event_data: Dict[str, Any]) -> bool:
        event_id = event_data.get("event_id")
        if not event_id:
            logger.warning("Event without event_id received")
            return False

        async with async_session() as db:
            existing = await db.execute(
                select(ConversationEvent).where(ConversationEvent.event_id == event_id)
            )
            if existing.scalar_one_or_none():
                duplicate_events_counter.inc()
                logger.info(f"Duplicate event {event_id} skipped")
                return True

            existing_event = await db.execute(
                select(ConversationEvent).where(
                    ConversationEvent.event_id == event_id
                )
            )
            event_record = existing_event.scalar_one_or_none()
            if not event_record:
                logger.warning(f"Event {event_id} not in DB, skipping evaluation")
                return False

            try:
                import time
                start = time.time()
                await safety_evaluator.evaluate_conversation(
                    db=db,
                    conversation_id=event_record.conversation_id,
                    tenant_id=event_record.tenant_id,
                )
                duration = time.time() - start
                evaluation_latency_histogram.observe(duration)
                events_processed_counter.inc()
                logger.info(f"Event {event_id} evaluated in {duration*1000:.1f}ms")
                return True
            except Exception as e:
                evaluation_failures_counter.inc()
                logger.error(f"Evaluation failed for event {event_id}: {e}")
                kafka_producer.publish_to_dlq(
                    settings.KAFKA_TOPIC_EVENTS,
                    event_id,
                    event_data,
                    str(e),
                )
                return False

    async def run(self):
        self._running = True
        self.consumer.subscribe([settings.KAFKA_TOPIC_EVENTS])
        logger.info("Event processor started")

        while self._running:
            msg = self.consumer.poll_messages(timeout=1.0)
            if msg and msg.get("value"):
                try:
                    await self.process_event(msg["value"])
                    self.consumer.commit()
                except Exception as e:
                    logger.error(f"Error processing message: {e}")
            await asyncio.sleep(0.01)

        self.consumer.close()
        logger.info("Event processor stopped")

    def stop(self):
        self._running = False


processor = EventProcessor()
