import json
import logging
from typing import Dict, Any, Optional

try:
    from confluent_kafka import Producer, KafkaError
    KAFKA_AVAILABLE = True
except ImportError:
    KAFKA_AVAILABLE = False

from app.core.config import settings

logger = logging.getLogger(__name__)


class KafkaProducer:
    def __init__(self):
        self._producer: Optional[Any] = None

    def _get_producer(self):
        if self._producer is None and KAFKA_AVAILABLE:
            try:
                self._producer = Producer({
                    "bootstrap.servers": settings.KAFKA_BOOTSTRAP_SERVERS,
                    "acks": "all",
                    "retries": 5,
                    "enable.idempotence": True,
                    "max.in.flight.requests.per.connection": 5,
                })
                logger.info("Kafka producer initialized")
            except Exception as e:
                logger.warning(f"Kafka producer init failed: {e}. Events will not be streamed.")
        return self._producer

    def _delivery_callback(self, err, msg):
        if err:
            logger.error(f"Kafka delivery failed: {err}")
        else:
            logger.debug(f"Kafka message delivered to {msg.topic()} [{msg.partition()}]")

    def publish(self, topic: str, key: str, value: Dict[str, Any]) -> bool:
        producer = self._get_producer()
        if producer is None:
            logger.info(f"Kafka unavailable, skipping publish to {topic}")
            return False
        try:
            producer.produce(
                topic=topic,
                key=key.encode("utf-8"),
                value=json.dumps(value, default=str).encode("utf-8"),
                callback=self._delivery_callback,
            )
            producer.poll(0)
            return True
        except Exception as e:
            logger.error(f"Failed to publish to Kafka: {e}")
            return False

    def flush(self, timeout: float = 5.0):
        producer = self._get_producer()
        if producer:
            producer.flush(timeout)

    def publish_to_dlq(self, original_topic: str, key: str, value: Dict[str, Any], error: str):
        dlq_value = {
            "original_topic": original_topic,
            "original_key": key,
            "original_value": value,
            "error": error,
        }
        self.publish(settings.KAFKA_TOPIC_DLQ, key, dlq_value)
        logger.warning(f"Event {key} sent to DLQ: {error}")


kafka_producer = KafkaProducer()
