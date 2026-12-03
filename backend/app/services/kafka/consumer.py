import json
import logging
import signal
import asyncio
from typing import Optional, Callable

try:
    from confluent_kafka import Consumer, KafkaError, KafkaException
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False

from app.core.config import settings

logger = logging.getLogger(__name__)


class KafkaConsumer:
    def __init__(self, group_id: str = None):
        self.group_id = group_id or settings.KAFKA_CONSUMER_GROUP
        self._consumer: Optional[Any] = None
        self._running = False

    def _get_consumer(self):
        if self._consumer is None and KAFKA_AVAILABLE:
            self._consumer = Consumer({
                "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
                "group.id": self.group_id,
                "auto.offset.reset": "earliest",
                "enable.auto.commit": False,
                "max.poll.interval.ms": 300000,
                "session.timeout.ms": 30000,
            })
        return self._consumer

    def subscribe(self, topics: list[str]):
        consumer = self._get_consumer()
        if consumer:
            consumer.subscribe(topics)
            logger.info(f"Subscribed to topics: {topics}")
        else:
            logger.warning("Kafka unavailable, consumer not subscribed")

    def poll_messages(self, timeout: float = 1.0):
        consumer = self._get_consumer()
        if not consumer:
            return None
        try:
            msg = consumer.poll(timeout)
            if msg is None:
                return None
            if msg.error():
                if msg.error().code() == KafkaError._PARTITION_EOF:
                    return None
                raise KafkaException(msg.error())
            return {
                "topic": msg.topic(),
                "partition": msg.partition(),
                "offset": msg.offset(),
                "key": msg.key().decode("utf-8") if msg.key() else None,
                "value": json.loads(msg.value().decode("utf-8")) if msg.value() else None,
            }
        except Exception as e:
            logger.error(f"Error polling Kafka: {e}")
            return None

    def commit(self):
        consumer = self._get_consumer()
        if consumer:
            try:
                consumer.commit(asynchronous=False)
            except Exception as e:
                logger.error(f"Commit failed: {e}")

    def close(self):
        if self._consumer:
            self._consumer.close()
            self._consumer = None


kafka_consumer = KafkaConsumer()
