"""
Judge Agent - Makes the final verdict based on all debate evidence.

The judge considers both advocates' arguments, the critic's analysis,
and synthesizes a final recommendation that may combine the best
of both positions.
"""

from typing import List, Optional

from .base import BaseAgent
from ..models import (
    AgentRole,
    Argument,
    Critique,
    Verdict,
    VerdictReasoning,
    DebateQuestion,
    DebateRound,
)
from ..config import Config
from ..prompts.judge import JUDGE_SYSTEM_PROMPT, VERDICT_PROMPT


class JudgeAgent(BaseAgent):
    """
    Judge agent that delivers the final verdict.

    The judge's job is to:
    1. Consider all arguments from both advocates
    2. Weigh the critic's analysis
    3. Identify the strongest position
    4. Synthesize a nuanced recommendation
    5. Note conditions under which the recommendation might change
    """

    def __init__(self, config: Config, model: str):
        """
        Initialize the judge.

        Args:
            config: Global configuration
            model: LLM model to use
        """
        super().__init__(config, model)

    @property
    def role(self) -> str:
        return AgentRole.JUDGE.value

    async def deliver_verdict(
        self,
        question: DebateQuestion,
        rounds: List[DebateRound],
        critique: Optional[Critique] = None,
    ) -> Verdict:
        """
        Analyze the debate and deliver a final verdict.

        Args:
            question: The original debate question
            rounds: All debate rounds
            critique: The critic's analysis (if available)

        Returns:
            Final Verdict with winner, reasoning, and recommendations
        """
        system_prompt = JUDGE_SYSTEM_PROMPT

        # Build comprehensive context
        debate_summary = self._build_debate_summary(question, rounds)
        critique_summary = self._build_critique_summary(critique) if critique else "No critic analysis available."

        prompt = VERDICT_PROMPT.format(
            question=question.question,
            option_a=question.option_a,
            option_b=question.option_b,
            context=question.context or "No additional context.",
            domain=question.domain or "general technical",
            debate_summary=debate_summary,
            critique_summary=critique_summary,
        )

        response = await self._generate(prompt, system_prompt)

        try:
            verdict = self._parse_json_response(response, Verdict)
            return verdict
        except ValueError:
            # Fallback: construct verdict from text
            return self._construct_verdict_from_text(response, question)

    def _build_debate_summary(
        self,
        question: DebateQuestion,
        rounds: List[DebateRound],
    ) -> str:
        """Build a summary of the debate for the judge."""
        lines = []

        for round_data in rounds:
            lines.append(f"\n## Round {round_data.round_number}")

            if round_data.advocate_a_argument:
                arg = round_data.advocate_a_argument
                lines.append(f"\n### Advocate A ({arg.position})")
                lines.append(f"**Thesis:** {arg.thesis}")
                lines.append(f"**Confidence:** {arg.confidence:.0%}")
                lines.append("\n**Key Points:**")
                for point in arg.supporting_points:
                    lines.append(f"- {point}")
                if arg.evidence:
                    lines.append("\n**Evidence:**")
                    for ev in arg.evidence:
                        lines.append(f"- {ev}")
                if arg.trade_offs:
                    lines.append("\n**Acknowledged Trade-offs:**")
                    for t in arg.trade_offs:
                        lines.append(f"- {t}")

            if round_data.advocate_b_argument:
                arg = round_data.advocate_b_argument
                lines.append(f"\n### Advocate B ({arg.position})")
                lines.append(f"**Thesis:** {arg.thesis}")
                lines.append(f"**Confidence:** {arg.confidence:.0%}")
                lines.append("\n**Key Points:**")
                for point in arg.supporting_points:
                    lines.append(f"- {point}")
                if arg.evidence:
                    lines.append("\n**Evidence:**")
                    for ev in arg.evidence:
                        lines.append(f"- {ev}")
                if arg.trade_offs:
                    lines.append("\n**Acknowledged Trade-offs:**")
                    for t in arg.trade_offs:
                        lines.append(f"- {t}")

            # Include rebuttals
            if round_data.advocate_a_rebuttal:
                reb = round_data.advocate_a_rebuttal
                lines.append(f"\n### Advocate A Rebuttal")
                for counter in reb.counterarguments:
                    lines.append(f"- Countered: \"{counter.target_point}\"")
                    lines.append(f"  Response: {counter.counter} (Strength: {counter.strength.value})")
                if reb.concessions:
                    lines.append("\n**Concessions:**")
                    for c in reb.concessions:
                        lines.append(f"- {c}")

            if round_data.advocate_b_rebuttal:
                reb = round_data.advocate_b_rebuttal
                lines.append(f"\n### Advocate B Rebuttal")
                for counter in reb.counterarguments:
                    lines.append(f"- Countered: \"{counter.target_point}\"")
                    lines.append(f"  Response: {counter.counter} (Strength: {counter.strength.value})")
                if reb.concessions:
                    lines.append("\n**Concessions:**")
                    for c in reb.concessions:
                        lines.append(f"- {c}")

        return "\n".join(lines)

    def _build_critique_summary(self, critique: Critique) -> str:
        """Build a summary of the critic's analysis."""
        lines = ["## Critic's Analysis", ""]

        # Group findings by target
        a_findings = critique.get_findings_for(AgentRole.ADVOCATE_A)
        b_findings = critique.get_findings_for(AgentRole.ADVOCATE_B)

        if a_findings:
            lines.append("### Advocate A Findings:")
            for f in a_findings:
                lines.append(f"- [{f.severity.upper()}] {f.category}: {f.description}")

        if b_findings:
            lines.append("\n### Advocate B Findings:")
            for f in b_findings:
                lines.append(f"- [{f.severity.upper()}] {f.category}: {f.description}")

        if critique.missing_considerations:
            lines.append("\n### Missing Considerations (Neither Side):")
            for mc in critique.missing_considerations:
                lines.append(f"- {mc}")

        lines.append(f"\n### Overall Assessment:")
        lines.append(critique.overall_assessment)

        return "\n".join(lines)

    def _construct_verdict_from_text(
        self,
        text: str,
        question: DebateQuestion,
    ) -> Verdict:
        """Fallback: construct verdict from unstructured text."""
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        # Try to determine winner from text
        winner = None
        text_lower = text.lower()
        option_a_lower = question.option_a.lower()
        option_b_lower = question.option_b.lower()

        # Count mentions and positive sentiment
        a_score = text_lower.count(option_a_lower) + text_lower.count("option a") + text_lower.count("advocate a")
        b_score = text_lower.count(option_b_lower) + text_lower.count("option b") + text_lower.count("advocate b")

        if "winner" in text_lower or "recommend" in text_lower:
            if a_score > b_score:
                winner = question.option_a
            elif b_score > a_score:
                winner = question.option_b

        # Extract recommendation (usually the longest or last paragraph)
        recommendation = max(paragraphs, key=len) if paragraphs else "See detailed analysis."

        return Verdict(
            winner=winner,
            confidence=0.7,
            reasoning=VerdictReasoning(
                key_factors=paragraphs[:3] if len(paragraphs) >= 3 else ["Technical merit", "Practical considerations"],
                advocate_a_strengths=["Strong technical arguments"],
                advocate_a_weaknesses=["Some limitations noted"],
                advocate_b_strengths=["Valid alternative perspective"],
                advocate_b_weaknesses=["Some limitations noted"],
            ),
            recommendation=recommendation[:1000],
            conditions=["Recommendation may vary based on specific requirements."],
            dissent=None,
        )
