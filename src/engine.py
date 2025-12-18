"""
DebateEngine - Multi-Agent Adversarial Debate Orchestrator

Coordinates multiple AI agents in a structured debate to reach
better technical decisions through adversarial reasoning.
"""

import asyncio
import time
from typing import Optional, Callable, Any
from datetime import datetime

from .config import Config
from .models import (
    AgentRole,
    DebateQuestion,
    DebateRound,
    DebateResult,
    DebateConfig,
)
from .agents import AdvocateAgent, CriticAgent, JudgeAgent


class DebateEngine:
    """
    Multi-Agent Adversarial Debate Engine.

    Orchestrates debates between AI agents to make better technical decisions.
    Uses the following agents:
    - Advocate A: Argues for Option A
    - Advocate B: Argues for Option B
    - Critic: Analyzes both arguments for flaws
    - Judge: Delivers the final verdict

    The debate follows a structured format:
    1. Opening Arguments (both advocates)
    2. Rebuttal Round(s)
    3. Critic Analysis
    4. Final Verdict

    Example:
        ```python
        engine = DebateEngine(
            google_api_key="your-key",
        )

        result = await engine.debate(
            question="Which database should we use?",
            option_a="PostgreSQL",
            option_b="MongoDB",
            context="User service with complex queries",
        )

        print(result.verdict.recommendation)
        ```
    """

    def __init__(
        self,
        google_api_key: Optional[str] = None,
        openai_api_key: Optional[str] = None,
        anthropic_api_key: Optional[str] = None,
        config: Optional[Config] = None,
    ):
        """
        Initialize the DebateEngine.

        Args:
            google_api_key: Google AI API key for Gemini
            openai_api_key: OpenAI API key for GPT models
            anthropic_api_key: Anthropic API key for Claude
            config: Optional pre-configured Config object
        """
        if config:
            self.config = config
        else:
            self.config = Config(
                google_api_key=google_api_key,
                openai_api_key=openai_api_key,
                anthropic_api_key=anthropic_api_key,
            )

        # Validate we have at least one API key
        available = self.config.validate_api_keys()
        if not available:
            raise ValueError(
                "At least one API key required. Set GOOGLE_API_KEY, "
                "OPENAI_API_KEY, or ANTHROPIC_API_KEY."
            )

        # Agents will be initialized per-debate with specific positions
        self._advocate_a: Optional[AdvocateAgent] = None
        self._advocate_b: Optional[AdvocateAgent] = None
        self._critic: Optional[CriticAgent] = None
        self._judge: Optional[JudgeAgent] = None

        # Progress callback for UI updates
        self._progress_callback: Optional[Callable[[str, Any], None]] = None

    def set_progress_callback(self, callback: Callable[[str, Any], None]):
        """
        Set a callback for progress updates during debate.

        Args:
            callback: Function called with (event_type, data) tuples
        """
        self._progress_callback = callback

    def _emit_progress(self, event: str, data: Any = None):
        """Emit a progress event if callback is set."""
        if self._progress_callback:
            self._progress_callback(event, data)

    def _init_agents(self, question: DebateQuestion):
        """Initialize all agents with their positions."""
        self._advocate_a = AdvocateAgent(
            config=self.config,
            model=self.config.advocate_a_model,
            agent_role=AgentRole.ADVOCATE_A,
            position=question.option_a,
        )

        self._advocate_b = AdvocateAgent(
            config=self.config,
            model=self.config.advocate_b_model,
            agent_role=AgentRole.ADVOCATE_B,
            position=question.option_b,
        )

        self._critic = CriticAgent(
            config=self.config,
            model=self.config.critic_model,
        )

        self._judge = JudgeAgent(
            config=self.config,
            model=self.config.judge_model,
        )

    async def debate(
        self,
        question: str,
        option_a: str,
        option_b: str,
        context: Optional[str] = None,
        domain: Optional[str] = None,
        debate_config: Optional[DebateConfig] = None,
    ) -> DebateResult:
        """
        Run a full debate on a technical question.

        Args:
            question: The main question to debate
            option_a: First option to argue for
            option_b: Second option to argue for
            context: Additional context or constraints
            domain: Technical domain (e.g., "databases", "architecture")
            debate_config: Optional configuration for this specific debate

        Returns:
            Complete DebateResult with all rounds, critique, and verdict

        Example:
            ```python
            result = await engine.debate(
                question="Should we use microservices or monolith?",
                option_a="Microservices",
                option_b="Monolith",
                context="Early-stage startup, team of 5 engineers",
                domain="architecture",
            )
            ```
        """
        start_time = time.time()

        # Create the debate question
        debate_question = DebateQuestion(
            question=question,
            option_a=option_a,
            option_b=option_b,
            context=context,
            domain=domain,
        )

        # Apply debate config
        config = debate_config or DebateConfig()
        num_rounds = config.num_rounds

        # Initialize agents
        self._emit_progress("init", {"message": "Initializing debate agents..."})
        self._init_agents(debate_question)

        rounds = []

        # Run debate rounds
        for round_num in range(1, num_rounds + 1):
            self._emit_progress("round_start", {"round": round_num, "total": num_rounds})

            round_data = await self._run_round(
                debate_question,
                round_num,
                rounds,
                include_rebuttals=config.include_rebuttals,
            )
            rounds.append(round_data)

            self._emit_progress("round_complete", {"round": round_num})

        # Critic analysis
        critique = None
        if config.include_critique:
            self._emit_progress("critique_start", {"message": "Critic analyzing arguments..."})
            critique = await self._critic.analyze(debate_question, rounds)
            self._emit_progress("critique_complete", {"findings": len(critique.findings)})

        # Judge's verdict
        self._emit_progress("verdict_start", {"message": "Judge deliberating..."})
        verdict = await self._judge.deliver_verdict(debate_question, rounds, critique)
        self._emit_progress("verdict_complete", {"winner": verdict.winner})

        # Calculate duration
        duration_ms = (time.time() - start_time) * 1000

        result = DebateResult(
            question=debate_question,
            rounds=rounds,
            critique=critique,
            verdict=verdict,
            total_duration_ms=duration_ms,
            metadata={
                "advocate_a_model": self.config.advocate_a_model,
                "advocate_b_model": self.config.advocate_b_model,
                "critic_model": self.config.critic_model,
                "judge_model": self.config.judge_model,
                "timestamp": datetime.now().isoformat(),
            }
        )

        self._emit_progress("complete", {"result": result.summary})

        return result

    async def _run_round(
        self,
        question: DebateQuestion,
        round_number: int,
        previous_rounds: list[DebateRound],
        include_rebuttals: bool = True,
    ) -> DebateRound:
        """
        Run a single debate round.

        Args:
            question: The debate question
            round_number: Current round (1-indexed)
            previous_rounds: List of previous rounds
            include_rebuttals: Whether to include rebuttal phase

        Returns:
            DebateRound with arguments and optional rebuttals
        """
        round_data = DebateRound(round_number=round_number)

        # Get previous arguments if this isn't the first round
        prev_a_arg = None
        prev_b_arg = None
        if previous_rounds:
            last_round = previous_rounds[-1]
            prev_a_arg = last_round.advocate_a_argument
            prev_b_arg = last_round.advocate_b_argument

        # Opening arguments (can run in parallel for first round)
        if round_number == 1:
            self._emit_progress("argument", {"agent": "Advocate A", "action": "making opening argument"})
            arg_a = await self._advocate_a.make_argument(question, None, round_number)

            self._emit_progress("argument", {"agent": "Advocate B", "action": "making opening argument"})
            arg_b = await self._advocate_b.make_argument(question, arg_a, round_number)
        else:
            # In subsequent rounds, advocates respond to each other
            self._emit_progress("argument", {"agent": "Advocate A", "action": "responding to opponent"})
            arg_a = await self._advocate_a.make_argument(question, prev_b_arg, round_number)

            self._emit_progress("argument", {"agent": "Advocate B", "action": "responding to opponent"})
            arg_b = await self._advocate_b.make_argument(question, arg_a, round_number)

        round_data.advocate_a_argument = arg_a
        round_data.advocate_b_argument = arg_b

        # Rebuttal phase
        if include_rebuttals:
            self._emit_progress("rebuttal", {"agent": "Advocate A", "action": "preparing rebuttal"})
            rebuttal_a = await self._advocate_a.make_rebuttal(question, arg_a, arg_b)

            self._emit_progress("rebuttal", {"agent": "Advocate B", "action": "preparing rebuttal"})
            rebuttal_b = await self._advocate_b.make_rebuttal(question, arg_b, arg_a)

            round_data.advocate_a_rebuttal = rebuttal_a
            round_data.advocate_b_rebuttal = rebuttal_b

        return round_data

    async def quick_debate(
        self,
        question: str,
        option_a: str,
        option_b: str,
        context: Optional[str] = None,
    ) -> DebateResult:
        """
        Run a quick single-round debate without rebuttals.

        Faster than full debate, good for initial screening.

        Args:
            question: The question to debate
            option_a: First option
            option_b: Second option
            context: Optional context

        Returns:
            DebateResult with single round and verdict
        """
        return await self.debate(
            question=question,
            option_a=option_a,
            option_b=option_b,
            context=context,
            debate_config=DebateConfig(
                num_rounds=1,
                include_rebuttals=False,
                include_critique=True,
            ),
        )
