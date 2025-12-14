"""
Configuration management for DebateEngine.

Handles API keys, model selection, and other settings with
environment variable support and validation.
"""

from typing import Optional, Literal
from pydantic import Field
from pydantic_settings import BaseSettings


class Config(BaseSettings):
    """
    DebateEngine configuration with environment variable support.

    Environment Variables:
        GOOGLE_API_KEY: Google AI API key for Gemini
        OPENAI_API_KEY: OpenAI API key for GPT-4
        ANTHROPIC_API_KEY: Anthropic API key for Claude

    The system can use different LLMs for different roles to get
    diverse perspectives in the debate.
    """

    # API Keys
    google_api_key: Optional[str] = Field(
        default=None,
        description="Google AI API key for Gemini models"
    )
    openai_api_key: Optional[str] = Field(
        default=None,
        description="OpenAI API key for GPT models"
    )
    anthropic_api_key: Optional[str] = Field(
        default=None,
        description="Anthropic API key for Claude models"
    )

    # Model Selection
    advocate_a_model: str = Field(
        default="gemini-2.0-flash",
        description="Model for Advocate A"
    )
    advocate_b_model: str = Field(
        default="gemini-2.0-flash",
        description="Model for Advocate B"
    )
    critic_model: str = Field(
        default="gemini-2.0-flash",
        description="Model for the Critic"
    )
    judge_model: str = Field(
        default="gemini-2.0-flash",
        description="Model for the Judge"
    )

    # Debate Settings
    num_rounds: int = Field(
        default=2,
        ge=1,
        le=5,
        description="Number of debate rounds"
    )
    include_rebuttals: bool = Field(
        default=True,
        description="Include rebuttal phase in each round"
    )
    include_critique: bool = Field(
        default=True,
        description="Include critic analysis before verdict"
    )
    temperature: float = Field(
        default=0.7,
        ge=0.0,
        le=2.0,
        description="LLM temperature for response creativity"
    )

    # Timeouts (in seconds)
    argument_timeout: int = Field(
        default=60,
        description="Timeout for generating an argument"
    )
    verdict_timeout: int = Field(
        default=90,
        description="Timeout for generating the verdict"
    )

    # Output Settings
    verbose: bool = Field(
        default=False,
        description="Enable verbose logging"
    )

    class Config:
        env_prefix = ""
        env_file = ".env"
        env_file_encoding = "utf-8"

    def get_provider_for_model(self, model: str) -> Literal["google", "openai", "anthropic"]:
        """Determine which provider to use based on model name."""
        if model.startswith("gemini"):
            return "google"
        elif model.startswith("gpt"):
            return "openai"
        elif model.startswith("claude"):
            return "anthropic"
        else:
            # Default to Google
            return "google"

    def validate_api_keys(self) -> list[str]:
        """
        Check which providers have valid API keys configured.

        Returns:
            List of available providers
        """
        available = []
        if self.google_api_key:
            available.append("google")
        if self.openai_api_key:
            available.append("openai")
        if self.anthropic_api_key:
            available.append("anthropic")
        return available

    def get_api_key_for_model(self, model: str) -> Optional[str]:
        """Get the appropriate API key for a model."""
        provider = self.get_provider_for_model(model)
        if provider == "google":
            return self.google_api_key
        elif provider == "openai":
            return self.openai_api_key
        elif provider == "anthropic":
            return self.anthropic_api_key
        return None
