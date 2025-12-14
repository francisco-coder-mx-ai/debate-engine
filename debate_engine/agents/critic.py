"""
Critic Agent - Analyzes both sides' arguments for flaws and strengths.

The critic is neutral and objective, identifying logical flaws,
unsupported claims, missing considerations, and notable strengths
in both advocates' arguments.
"""

from typing import List

from .base import BaseAgent
from ..models import (
    AgentRole,
    Argument,
    Critique,
    CritiqueFinding,
    DebateQuestion,
    DebateRound,
)
from ..config import Config
from ..prompts.critic import CRITIC_SYSTEM_PROMPT, CRITIQUE_PROMPT


class CriticAgent(BaseAgent):
    """
    Neutral critic that analyzes both sides' arguments.

    The critic's job is to:
    1. Identify logical flaws and unsupported claims
    2. Find missing considerations neither side addressed
    3. Highlight genuine strengths
    4. Provide an objective assessment to help the judge
    """

    def __init__(self, config: Config, model: str):
        """
        Initialize the critic.

        Args:
            config: Global configuration
            model: LLM model to use
        """
        super().__init__(config, model)

    @property
    def role(self) -> str:
        return AgentRole.CRITIC.value

    async def analyze(
        self,
        question: DebateQuestion,
        rounds: List[DebateRound],
    ) -> Critique:
        """
        Analyze all debate rounds and produce a critique.

        Args:
            question: The original debate question
            rounds: All debate rounds with arguments and rebuttals

        Returns:
            Comprehensive Critique with findings for both sides
        """
        system_prompt = CRITIC_SYSTEM_PROMPT

        # Build comprehensive summary of the debate
        debate_summary = self._build_debate_summary(question, rounds)

        prompt = CRITIQUE_PROMPT.format(
            question=question.question,
            option_a=question.option_a,
            option_b=question.option_b,
            context=question.context or "No additional context.",
            domain=question.domain or "general technical",
            debate_summary=debate_summary,
        )

        response = await self._generate(prompt, system_prompt)

        try:
            critique = self._parse_json_response(response, Critique)
            return critique
        except ValueError:
            # Fallback: construct critique from text
            return self._construct_critique_from_text(response)

    def _build_debate_summary(
        self,
        question: DebateQuestion,
        rounds: List[DebateRound],
    ) -> str:
        """Build a comprehensive summary of the debate for analysis."""
        lines = []

        for round_data in rounds:
            lines.append(f"\n### Round {round_data.round_number}")

            if round_data.advocate_a_argument:
                arg = round_data.advocate_a_argument
                lines.append(f"\n**Advocate A ({arg.position}):**")
                lines.append(f"Thesis: {arg.thesis}")
                lines.append("Supporting Points:")
                for i, point in enumerate(arg.supporting_points, 1):
                    lines.append(f"  {i}. {point}")
                if arg.evidence:
                    lines.append("Evidence:")
                    for ev in arg.evidence:
                        lines.append(f"  - {ev}")
                if arg.trade_offs:
                    lines.append("Acknowledged Trade-offs:")
                    for t in arg.trade_offs:
                        lines.append(f"  - {t}")
                lines.append(f"Confidence: {arg.confidence:.0%}")

            if round_data.advocate_b_argument:
                arg = round_data.advocate_b_argument
                lines.append(f"\n**Advocate B ({arg.position}):**")
                lines.append(f"Thesis: {arg.thesis}")
                lines.append("Supporting Points:")
                for i, point in enumerate(arg.supporting_points, 1):
                    lines.append(f"  {i}. {point}")
                if arg.evidence:
                    lines.append("Evidence:")
                    for ev in arg.evidence:
                        lines.append(f"  - {ev}")
                if arg.trade_offs:
                    lines.append("Acknowledged Trade-offs:")
                    for t in arg.trade_offs:
                        lines.append(f"  - {t}")
                lines.append(f"Confidence: {arg.confidence:.0%}")

            if round_data.advocate_a_rebuttal:
                reb = round_data.advocate_a_rebuttal
                lines.append(f"\n**Advocate A Rebuttal:**")
                for counter in reb.counterarguments:
                    lines.append(f"  - Re: \"{counter.target_point}\" -> {counter.counter}")
                if reb.concessions:
                    lines.append("Concessions:")
                    for c in reb.concessions:
                        lines.append(f"  - {c}")

            if round_data.advocate_b_rebuttal:
                reb = round_data.advocate_b_rebuttal
                lines.append(f"\n**Advocate B Rebuttal:**")
                for counter in reb.counterarguments:
                    lines.append(f"  - Re: \"{counter.target_point}\" -> {counter.counter}")
                if reb.concessions:
                    lines.append("Concessions:")
                    for c in reb.concessions:
                        lines.append(f"  - {c}")

        return "\n".join(lines)

    def _construct_critique_from_text(self, text: str) -> Critique:
        """Fallback: construct critique from unstructured text."""
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        findings = []

        # Try to extract findings from text
        for p in paragraphs[:6]:
            # Alternate between advocates
            target = AgentRole.ADVOCATE_A if len(findings) % 2 == 0 else AgentRole.ADVOCATE_B

            # Determine severity based on keywords
            severity = "moderate"
            if any(word in p.lower() for word in ["critical", "major", "serious", "fatal"]):
                severity = "critical"
            elif any(word in p.lower() for word in ["minor", "small", "slight"]):
                severity = "minor"
            elif any(word in p.lower() for word in ["strong", "good", "excellent", "well"]):
                severity = "positive"

            # Determine category
            category = "general"
            if any(word in p.lower() for word in ["logic", "fallacy", "reasoning"]):
                category = "logical_flaw"
            elif any(word in p.lower() for word in ["missing", "didn't address", "overlooked"]):
                category = "missing_consideration"
            elif any(word in p.lower() for word in ["unsupported", "no evidence", "claim"]):
                category = "unsupported_claim"
            elif any(word in p.lower() for word in ["strong", "good", "excellent"]):
                category = "strength"

            findings.append(CritiqueFinding(
                target=target,
                category=category,
                description=p[:400],
                severity=severity,
            ))

        return Critique(
            findings=findings,
            missing_considerations=[],
            overall_assessment=paragraphs[-1] if paragraphs else "Analysis complete.",
        )
