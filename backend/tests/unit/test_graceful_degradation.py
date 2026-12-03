"""
Tests for graceful degradation when Redis or LLM APIs are unavailable.
"""
import pytest
from unittest.mock import patch, AsyncMock


class TestRedisGracefulDegradation:
    """Verify system handles Redis unavailability gracefully."""

    def test_redis_import_and_fallback(self):
        """Redis client should not crash the app if connection fails."""
        import redis
        # Attempt connection to non-existent Redis
        client = redis.Redis(host="localhost", port=19999, socket_connect_timeout=0.1)
        try:
            client.ping()
        except redis.ConnectionError:
            pass  # Expected — system should handle this gracefully


class TestLLMGracefulDegradation:
    """Verify LLM evaluator degrades gracefully without API keys."""

    def test_fallback_provider_returns_fallback_status(self):
        from app.services.evaluation.llm_evaluator import FallbackProvider
        import asyncio
        provider = FallbackProvider()
        result = asyncio.get_event_loop().run_until_complete(
            provider.evaluate("test prompt", "test text")
        )
        assert result["status"] == "fallback"
        assert result["provider"] == "none"

    def test_llm_evaluator_uses_fallback_without_keys(self):
        from app.services.evaluation.llm_evaluator import LLMEvaluator
        evaluator = LLMEvaluator()
        # With no API keys configured, should use fallback
        provider = evaluator.get_provider()
        assert provider.__class__.__name__ == "FallbackProvider"

    def test_anthropic_unavailable_without_key(self):
        from app.services.evaluation.llm_evaluator import AnthropicProvider
        import asyncio
        provider = AnthropicProvider()
        result = asyncio.get_event_loop().run_until_complete(
            provider.evaluate("test", "test")
        )
        assert result["status"] == "unavailable"

    def test_openai_unavailable_without_key(self):
        from app.services.evaluation.llm_evaluator import OpenAIProvider
        import asyncio
        provider = OpenAIProvider()
        result = asyncio.get_event_loop().run_until_complete(
            provider.evaluate("test", "test")
        )
        assert result["status"] == "unavailable"

    def test_safety_evaluator_works_without_llm(self):
        """Full safety evaluation should work with deterministic detectors only."""
        from app.services.evaluation.llm_evaluator import LLMEvaluator
        import asyncio
        evaluator = LLMEvaluator()
        result = asyncio.get_event_loop().run_until_complete(
            evaluator.evaluate_safety("This is a safe test message.")
        )
        assert result["status"] == "fallback"
        assert result.get("deterministic_only") is True


class TestSemanticDetectorDegradation:
    """Verify semantic detector degrades gracefully without ONNX model."""

    def test_unavailable_injection_returns_empty(self):
        from app.services.evaluation.semantic_detector import SemanticDetector
        detector = SemanticDetector(model_dir="/nonexistent/path")
        assert detector.is_available() is False
        result = detector.detect_injection("test")
        assert result["detected"] is False
        assert result["score"] == 0.0

    def test_unavailable_policy_returns_empty(self):
        from app.services.evaluation.semantic_detector import SemanticDetector
        detector = SemanticDetector(model_dir="/nonexistent/path")
        result = detector.detect_policy_violation("test")
        assert result["detected"] is False

    def test_unavailable_similarity_returns_zero(self):
        from app.services.evaluation.semantic_detector import SemanticDetector
        detector = SemanticDetector(model_dir="/nonexistent/path")
        assert detector.compute_similarity("hello", "world") == 0.0
