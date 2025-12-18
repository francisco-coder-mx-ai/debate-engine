"""
Prompt templates for all debate agents.

Contains carefully engineered prompts for:
- Advocate: Making arguments and rebuttals
- Critic: Analyzing debate quality
- Judge: Delivering verdicts
"""

from .advocate import ADVOCATE_SYSTEM_PROMPT, ARGUMENT_PROMPT, REBUTTAL_PROMPT
from .critic import CRITIC_SYSTEM_PROMPT, CRITIQUE_PROMPT
from .judge import JUDGE_SYSTEM_PROMPT, VERDICT_PROMPT

__all__ = [
    "ADVOCATE_SYSTEM_PROMPT",
    "ARGUMENT_PROMPT",
    "REBUTTAL_PROMPT",
    "CRITIC_SYSTEM_PROMPT",
    "CRITIQUE_PROMPT",
    "JUDGE_SYSTEM_PROMPT",
    "VERDICT_PROMPT",
]
