from prometheus_client import Counter, Histogram, Gauge, Summary

events_received_counter = Counter(
    "conversation_events_received_total",
    "Total conversation events received",
    ["tenant_id"],
)
events_processed_counter = Counter(
    "conversation_events_processed_total",
    "Total conversation events processed",
)
evaluation_failures_counter = Counter(
    "evaluation_failures_total",
    "Total evaluation failures",
)
violations_detected_counter = Counter(
    "violations_detected_total",
    "Total violations detected",
    ["violation_type", "severity"],
)
critical_violations_counter = Counter(
    "critical_violations_total",
    "Total critical violations",
)
duplicate_events_counter = Counter(
    "duplicate_events_total",
    "Total duplicate events rejected",
)
api_request_latency = Histogram(
    "api_request_latency_seconds",
    "API request latency",
    ["endpoint", "method", "status"],
    buckets=[0.01, 0.025, 0.05, 0.075, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0],
)
evaluation_latency_histogram = Histogram(
    "evaluation_latency_seconds",
    "Evaluation pipeline latency",
    buckets=[0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0],
)
worker_processing_counter = Counter(
    "worker_processing_total",
    "Total events processed by workers",
)
queue_lag_gauge = Gauge(
    "queue_lag",
    "Kafka consumer queue lag",
)
