"""
Agent implementations for the debate system.

Each agent has a specific role:
- Advocate: Argues for a specific position
- Critic: Analyzes both arguments for flaws
- Judge: Makes the final verdict
"""

from .base import BaseAgent
from .advocate import AdvocateAgent
from .critic import CriticAgent
from .judge import JudgeAgent

__all__ = [
    "BaseAgent",
    "AdvocateAgent",
    "CriticAgent",
    "JudgeAgent",
]
