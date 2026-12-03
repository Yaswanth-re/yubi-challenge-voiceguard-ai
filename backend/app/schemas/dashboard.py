from datetime import datetime
from typing import Optional, List, Dict, Any
from pydantic import BaseModel


class DashboardOverview(BaseModel):
    total_conversations: int = 0
    total_evaluations: int = 0
    total_violations: int = 0
    critical_incidents: int = 0
    evaluation_success_rate: float = 0.0
    avg_processing_latency_ms: float = 0.0
    events_today: int = 0
    recent_incidents: List[Dict[str, Any]] = []
    violation_trends: List[Dict[str, Any]] = []
    risk_distribution: Dict[str, int] = {}


class AnalyticsData(BaseModel):
    violation_distribution: Dict[str, int] = {}
    risk_distribution: Dict[str, int] = {}
    detection_metrics: Dict[str, float] = {}
    processing_latency: Dict[str, float] = {}
    throughput: Dict[str, float] = {}
    agent_performance: List[Dict[str, Any]] = []
    time_trends: List[Dict[str, Any]] = []


class PerformanceData(BaseModel):
    p50_latency_ms: float = 0.0
    p95_latency_ms: float = 0.0
    p99_latency_ms: float = 0.0
    throughput_per_sec: float = 0.0
    error_rate: float = 0.0
    queue_lag: int = 0
    worker_utilization: float = 0.0
    uptime_seconds: float = 0.0
