"""
DebateEngine - Multi-Agent Adversarial Debate for Technical Decisions

A cutting-edge AI system where multiple agents debate technical decisions
through adversarial reasoning, reaching better conclusions than any single agent.
"""

from .models import (
    DebateQuestion,
    Argument,
    Counterargument,
    Critique,
    Verdict,
    DebateResult,
    AgentRole,
    ArgumentStrength,
)
from .config import Config
from .engine import DebateEngine

__version__ = "0.1.0"
__all__ = [
    "DebateEngine",
    "Config",
    "DebateQuestion",
    "Argument",
    "Counterargument",
    "Critique",
    "Verdict",
    "DebateResult",
    "AgentRole",
    "ArgumentStrength",
]
