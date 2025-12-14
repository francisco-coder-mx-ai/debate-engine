"""
Integration tests for DebateEngine.

Note: These tests require API keys to run fully.
Tests are skipped if no API key is available.
"""

import pytest
import os
import asyncio

from debate_engine import DebateEngine, Config
from debate_engine.models import DebateConfig, DebateResult


def has_api_key():
    """Check if any API key is available."""
    return any([
        os.getenv("GOOGLE_API_KEY"),
        os.getenv("OPENAI_API_KEY"),
        os.getenv("ANTHROPIC_API_KEY"),
    ])


class TestDebateEngineInit:
    """Tests for DebateEngine initialization."""

    def test_init_requires_api_key(self):
        """Test that initialization requires at least one API key."""
        with pytest.raises(ValueError, match="At least one API key required"):
            DebateEngine()

    def test_init_with_google_key(self):
        """Test initialization with Google API key."""
        engine = DebateEngine(google_api_key="test-key")
        assert engine.config.google_api_key == "test-key"

    def test_init_with_config_object(self):
        """Test initialization with Config object."""
        config = Config(
            google_api_key="test-key",
            num_rounds=3,
            temperature=0.5,
        )
        engine = DebateEngine(config=config)

        assert engine.config.google_api_key == "test-key"
        assert engine.config.num_rounds == 3
        assert engine.config.temperature == 0.5


class TestProgressCallback:
    """Tests for progress callback functionality."""

    def test_set_progress_callback(self):
        """Test setting a progress callback."""
        engine = DebateEngine(google_api_key="test-key")

        events = []
        def callback(event, data):
            events.append((event, data))

        engine.set_progress_callback(callback)

        # Emit a test event
        engine._emit_progress("test_event", {"value": 123})

        assert len(events) == 1
        assert events[0] == ("test_event", {"value": 123})

    def test_no_callback_doesnt_error(self):
        """Test that emitting without callback doesn't error."""
        engine = DebateEngine(google_api_key="test-key")
        # Should not raise
        engine._emit_progress("test", None)


@pytest.mark.skipif(not has_api_key(), reason="No API key available")
class TestDebateEngineIntegration:
    """Integration tests requiring API keys."""

    @pytest.mark.asyncio
    async def test_quick_debate(self):
        """Test running a quick debate."""
        engine = DebateEngine()

        result = await engine.quick_debate(
            question="Which is better for a REST API?",
            option_a="FastAPI",
            option_b="Flask",
            context="Small team, need quick development",
        )

        assert isinstance(result, DebateResult)
        assert result.verdict is not None
        assert result.verdict.recommendation is not None
        assert len(result.rounds) == 1
        assert result.total_duration_ms > 0

    @pytest.mark.asyncio
    async def test_full_debate(self):
        """Test running a full multi-round debate."""
        engine = DebateEngine()

        result = await engine.debate(
            question="Which database for analytics?",
            option_a="PostgreSQL",
            option_b="ClickHouse",
            context="Large-scale analytics, 1TB daily data",
            domain="databases",
            debate_config=DebateConfig(
                num_rounds=2,
                include_rebuttals=True,
                include_critique=True,
            ),
        )

        assert isinstance(result, DebateResult)
        assert len(result.rounds) == 2
        assert result.critique is not None
        assert len(result.critique.findings) > 0
        assert result.verdict.winner is not None or result.verdict.recommendation

    @pytest.mark.asyncio
    async def test_debate_with_progress(self):
        """Test debate with progress callback."""
        engine = DebateEngine()

        events = []
        def on_progress(event, data):
            events.append(event)

        engine.set_progress_callback(on_progress)

        await engine.quick_debate(
            question="Test question?",
            option_a="A",
            option_b="B",
        )

        # Should have received multiple events
        assert "init" in events
        assert "round_start" in events
        assert "complete" in events


class TestDebateResultExport:
    """Tests for result export functionality."""

    @pytest.mark.skipif(not has_api_key(), reason="No API key available")
    @pytest.mark.asyncio
    async def test_export_to_markdown(self):
        """Test exporting debate result to markdown."""
        engine = DebateEngine()

        result = await engine.quick_debate(
            question="Test export?",
            option_a="Option A",
            option_b="Option B",
        )

        markdown = result.to_markdown()

        assert "# Debate:" in markdown
        assert "**Option A:**" in markdown
        assert "**Option B:**" in markdown
        assert "## Verdict" in markdown
        assert result.verdict.recommendation in markdown
