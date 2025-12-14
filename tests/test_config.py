"""
Unit tests for configuration.
"""

import pytest
import os
from unittest.mock import patch

from debate_engine.config import Config


class TestConfig:
    """Tests for Config class."""

    def test_default_config(self):
        """Test default configuration values."""
        with patch.dict(os.environ, {}, clear=True):
            config = Config(
                google_api_key="test-key",
            )

            assert config.advocate_a_model == "gemini-2.0-flash"
            assert config.advocate_b_model == "gemini-2.0-flash"
            assert config.critic_model == "gemini-2.0-flash"
            assert config.judge_model == "gemini-2.0-flash"
            assert config.num_rounds == 2
            assert config.temperature == 0.7

    def test_validate_api_keys(self):
        """Test API key validation."""
        config = Config(
            google_api_key="google-key",
            openai_api_key="openai-key",
        )

        available = config.validate_api_keys()
        assert "google" in available
        assert "openai" in available
        assert "anthropic" not in available

    def test_validate_api_keys_empty(self):
        """Test with no API keys."""
        config = Config()
        available = config.validate_api_keys()
        assert len(available) == 0

    def test_get_provider_for_model(self):
        """Test provider detection from model name."""
        config = Config(google_api_key="test")

        assert config.get_provider_for_model("gemini-2.0-flash") == "google"
        assert config.get_provider_for_model("gemini-pro") == "google"
        assert config.get_provider_for_model("gpt-4") == "openai"
        assert config.get_provider_for_model("gpt-3.5-turbo") == "openai"
        assert config.get_provider_for_model("claude-3-opus") == "anthropic"
        assert config.get_provider_for_model("claude-3-sonnet") == "anthropic"
        assert config.get_provider_for_model("unknown-model") == "google"  # Default

    def test_get_api_key_for_model(self):
        """Test getting appropriate API key for model."""
        config = Config(
            google_api_key="google-key",
            openai_api_key="openai-key",
            anthropic_api_key="anthropic-key",
        )

        assert config.get_api_key_for_model("gemini-pro") == "google-key"
        assert config.get_api_key_for_model("gpt-4") == "openai-key"
        assert config.get_api_key_for_model("claude-3-opus") == "anthropic-key"

    def test_config_from_environment(self):
        """Test configuration from environment variables."""
        env_vars = {
            "GOOGLE_API_KEY": "env-google-key",
            "OPENAI_API_KEY": "env-openai-key",
        }

        with patch.dict(os.environ, env_vars, clear=True):
            config = Config()

            assert config.google_api_key == "env-google-key"
            assert config.openai_api_key == "env-openai-key"


class TestConfigModels:
    """Tests for model configuration."""

    def test_different_models_per_agent(self):
        """Test configuring different models for each agent."""
        config = Config(
            google_api_key="google-key",
            openai_api_key="openai-key",
            anthropic_api_key="anthropic-key",
            advocate_a_model="gpt-4",
            advocate_b_model="claude-3-opus",
            critic_model="gemini-pro",
            judge_model="gpt-4",
        )

        assert config.advocate_a_model == "gpt-4"
        assert config.advocate_b_model == "claude-3-opus"
        assert config.critic_model == "gemini-pro"
        assert config.judge_model == "gpt-4"

        # Verify we can get the right API keys
        assert config.get_api_key_for_model(config.advocate_a_model) == "openai-key"
        assert config.get_api_key_for_model(config.advocate_b_model) == "anthropic-key"
        assert config.get_api_key_for_model(config.critic_model) == "google-key"
