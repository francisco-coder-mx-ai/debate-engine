"""
Advocate Agent - Argues for a specific position in the debate.

The advocate's job is to make the strongest possible case for their
assigned position while acknowledging trade-offs.
"""

from typing import Optional, List

from .base import BaseAgent
from ..models import (
    AgentRole,
    Argument,
    Rebuttal,
    Counterargument,
    ArgumentStrength,
    DebateQuestion,
)
from ..config import Config
from ..prompts.advocate import ADVOCATE_SYSTEM_PROMPT, ARGUMENT_PROMPT, REBUTTAL_PROMPT


class AdvocateAgent(BaseAgent):
    """
    Advocate agent that argues for a specific position.

    Can be configured as Advocate A or Advocate B, each arguing
    for their respective option in the debate question.
    """

    def __init__(
        self,
        config: Config,
        model: str,
        agent_role: AgentRole,
        position: str,
    ):
        """
        Initialize the advocate.

        Args:
            config: Global configuration
            model: LLM model to use
            agent_role: Either ADVOCATE_A or ADVOCATE_B
            position: The option this advocate argues for
        """
        super().__init__(config, model)
        self.agent_role = agent_role
        self.position = position

    @property
    def role(self) -> str:
        return self.agent_role.value

    async def make_argument(
        self,
        question: DebateQuestion,
        opponent_argument: Optional[Argument] = None,
        round_number: int = 1,
    ) -> Argument:
        """
        Generate an argument for the advocate's position.

        Args:
            question: The debate question
            opponent_argument: Previous argument from opponent (if any)
            round_number: Current round number

        Returns:
            Structured Argument with thesis, points, and evidence
        """
        system_prompt = ADVOCATE_SYSTEM_PROMPT.format(
            position=self.position,
            role=self.agent_role.value,
        )

        # Build context about opponent's argument if available
        opponent_context = ""
        if opponent_argument:
            opponent_context = f"""
Your opponent ({opponent_argument.position}) has argued:

Thesis: {opponent_argument.thesis}

Their supporting points:
{self._format_list(opponent_argument.supporting_points)}

Their evidence:
{self._format_list(opponent_argument.evidence)}

Their acknowledged trade-offs:
{self._format_list(opponent_argument.trade_offs)}

You must counter their strongest points while making your own case.
"""

        prompt = ARGUMENT_PROMPT.format(
            question=question.question,
            position=self.position,
            opponent_position=question.option_b if self.agent_role == AgentRole.ADVOCATE_A else question.option_a,
            context=question.context or "No additional context provided.",
            domain=question.domain or "general technical",
            round_number=round_number,
            opponent_argument=opponent_context,
        )

        response = await self._generate(prompt, system_prompt)

        try:
            argument = self._parse_json_response(response, Argument)
            # Ensure role and position are set correctly
            argument.role = self.agent_role
            argument.position = self.position
            return argument
        except ValueError:
            # Fallback: construct argument from unstructured response
            return self._construct_argument_from_text(response)

    async def make_rebuttal(
        self,
        question: DebateQuestion,
        own_argument: Argument,
        opponent_argument: Argument,
    ) -> Rebuttal:
        """
        Generate a rebuttal to the opponent's argument.

        Args:
            question: The debate question
            own_argument: This advocate's previous argument
            opponent_argument: Opponent's argument to rebut

        Returns:
            Structured Rebuttal with counterarguments and concessions
        """
        system_prompt = ADVOCATE_SYSTEM_PROMPT.format(
            position=self.position,
            role=self.agent_role.value,
        )

        prompt = REBUTTAL_PROMPT.format(
            question=question.question,
            position=self.position,
            own_thesis=own_argument.thesis,
            own_points=self._format_list(own_argument.supporting_points),
            opponent_position=opponent_argument.position,
            opponent_thesis=opponent_argument.thesis,
            opponent_points=self._format_list(opponent_argument.supporting_points),
            opponent_evidence=self._format_list(opponent_argument.evidence),
        )

        response = await self._generate(prompt, system_prompt)

        try:
            rebuttal = self._parse_json_response(response, Rebuttal)
            rebuttal.role = self.agent_role
            return rebuttal
        except ValueError:
            # Fallback: construct basic rebuttal
            return self._construct_rebuttal_from_text(response)

    def _format_list(self, items: List[str]) -> str:
        """Format a list of items as numbered points."""
        if not items:
            return "None provided."
        return "\n".join(f"{i+1}. {item}" for i, item in enumerate(items))

    def _construct_argument_from_text(self, text: str) -> Argument:
        """Fallback: construct an argument from unstructured text."""
        # Split text into paragraphs
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        thesis = paragraphs[0] if paragraphs else "Position supported."
        points = paragraphs[1:4] if len(paragraphs) > 1 else ["Strong technical choice."]

        return Argument(
            role=self.agent_role,
            position=self.position,
            thesis=thesis[:500],  # Limit length
            supporting_points=points[:5],
            evidence=[],
            trade_offs=[],
            confidence=0.7,
        )

    def _construct_rebuttal_from_text(self, text: str) -> Rebuttal:
        """Fallback: construct a rebuttal from unstructured text."""
        paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]

        counterarguments = []
        for p in paragraphs[:3]:
            counterarguments.append(Counterargument(
                target_point="Opponent's argument",
                counter=p[:300],
                strength=ArgumentStrength.MODERATE,
            ))

        return Rebuttal(
            role=self.agent_role,
            counterarguments=counterarguments,
            strengthened_points=[],
            concessions=[],
        )
