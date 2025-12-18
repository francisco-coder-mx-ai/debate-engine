"""
Base agent class for all debate participants.

Provides common LLM interaction functionality that all agents inherit.
"""

import json
import re
from abc import ABC, abstractmethod
from typing import Any, Dict, Optional, TypeVar, Type

from ..config import Config

T = TypeVar('T')


class BaseAgent(ABC):
    """
    Abstract base class for all debate agents.

    Handles LLM initialization and common utilities.
    All agents must implement their specific logic methods.
    """

    def __init__(self, config: Config, model: str):
        """
        Initialize the agent with configuration and model.

        Args:
            config: Global configuration
            model: Model name to use (e.g., "gemini-2.0-flash")
        """
        self.config = config
        self.model = model
        self._client = None
        self._provider = config.get_provider_for_model(model)
        self._init_client()

    def _init_client(self):
        """Initialize the appropriate LLM client based on model."""
        if self._provider == "google":
            import google.generativeai as genai
            api_key = self.config.google_api_key
            if not api_key:
                raise ValueError("Google API key required for Gemini models")
            genai.configure(api_key=api_key)
            self._client = genai.GenerativeModel(self.model)

        elif self._provider == "openai":
            from openai import OpenAI
            api_key = self.config.openai_api_key
            if not api_key:
                raise ValueError("OpenAI API key required for GPT models")
            self._client = OpenAI(api_key=api_key)

        elif self._provider == "anthropic":
            from anthropic import Anthropic
            api_key = self.config.anthropic_api_key
            if not api_key:
                raise ValueError("Anthropic API key required for Claude models")
            self._client = Anthropic(api_key=api_key)

    async def _generate(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """
        Generate a response from the LLM.

        Args:
            prompt: The user prompt
            system_prompt: Optional system prompt for context

        Returns:
            The LLM's response text
        """
        if self._provider == "google":
            return await self._generate_google(prompt, system_prompt)
        elif self._provider == "openai":
            return await self._generate_openai(prompt, system_prompt)
        elif self._provider == "anthropic":
            return await self._generate_anthropic(prompt, system_prompt)
        else:
            raise ValueError(f"Unknown provider: {self._provider}")

    async def _generate_google(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate using Google Gemini."""
        full_prompt = prompt
        if system_prompt:
            full_prompt = f"{system_prompt}\n\n{prompt}"

        response = self._client.generate_content(
            full_prompt,
            generation_config={
                "temperature": self.config.temperature,
                "max_output_tokens": 4096,
            }
        )
        return response.text

    async def _generate_openai(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate using OpenAI GPT."""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self._client.chat.completions.create(
            model=self.model,
            messages=messages,
            temperature=self.config.temperature,
            max_tokens=4096,
        )
        return response.choices[0].message.content

    async def _generate_anthropic(self, prompt: str, system_prompt: Optional[str] = None) -> str:
        """Generate using Anthropic Claude."""
        message = self._client.messages.create(
            model=self.model,
            max_tokens=4096,
            system=system_prompt or "",
            messages=[
                {"role": "user", "content": prompt}
            ],
        )
        return message.content[0].text

    def _parse_json_response(self, response: str, model_class: Type[T]) -> T:
        """
        Parse LLM response as JSON and validate against a Pydantic model.

        Args:
            response: Raw LLM response text
            model_class: Pydantic model class to validate against

        Returns:
            Validated Pydantic model instance
        """
        # Try to extract JSON from the response
        json_str = self._extract_json(response)

        try:
            data = json.loads(json_str)
            return model_class(**data)
        except (json.JSONDecodeError, ValueError) as e:
            # Try to fix common JSON issues
            json_str = self._fix_json(json_str)
            try:
                data = json.loads(json_str)
                return model_class(**data)
            except Exception:
                raise ValueError(f"Failed to parse response as {model_class.__name__}: {e}")

    def _extract_json(self, text: str) -> str:
        """Extract JSON from text that may contain markdown or other content."""
        # Try to find JSON in code blocks
        code_block_match = re.search(r'```(?:json)?\s*([\s\S]*?)\s*```', text)
        if code_block_match:
            return code_block_match.group(1).strip()

        # Try to find raw JSON object
        json_match = re.search(r'\{[\s\S]*\}', text)
        if json_match:
            return json_match.group(0)

        # Return as-is if no patterns found
        return text.strip()

    def _fix_json(self, json_str: str) -> str:
        """Attempt to fix common JSON formatting issues."""
        # Remove trailing commas
        json_str = re.sub(r',\s*([}\]])', r'\1', json_str)

        # Fix unquoted keys
        json_str = re.sub(r'(\{|\,)\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:', r'\1"\2":', json_str)

        # Fix single quotes to double quotes
        json_str = json_str.replace("'", '"')

        return json_str

    @property
    @abstractmethod
    def role(self) -> str:
        """Return the agent's role name."""
        pass
