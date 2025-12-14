"""
Unit tests for data models.
"""

import pytest
from datetime import datetime

from debate_engine.models import (
    AgentRole,
    ArgumentStrength,
    DebateQuestion,
    Argument,
    Counterargument,
    Rebuttal,
    CritiqueFinding,
    Critique,
    VerdictReasoning,
    Verdict,
    DebateRound,
    DebateResult,
    DebateConfig,
)


class TestDebateQuestion:
    """Tests for DebateQuestion model."""

    def test_create_basic_question(self):
        """Test creating a basic debate question."""
        question = DebateQuestion(
            question="Which database should we use?",
            option_a="PostgreSQL",
            option_b="MongoDB",
        )

        assert question.question == "Which database should we use?"
        assert question.option_a == "PostgreSQL"
        assert question.option_b == "MongoDB"
        assert question.context is None
        assert question.domain is None

    def test_create_question_with_context(self):
        """Test creating a question with context."""
        question = DebateQuestion(
            question="Which framework?",
            option_a="React",
            option_b="Vue",
            context="Enterprise dashboard, team knows JS",
            domain="frontend",
        )

        assert question.context == "Enterprise dashboard, team knows JS"
        assert question.domain == "frontend"


class TestArgument:
    """Tests for Argument model."""

    def test_create_argument(self):
        """Test creating an argument."""
        arg = Argument(
            role=AgentRole.ADVOCATE_A,
            position="PostgreSQL",
            thesis="PostgreSQL is better for ACID compliance.",
            supporting_points=["Full ACID support", "Mature ecosystem"],
            evidence=["Used by Stripe", "10K TPS benchmarks"],
            trade_offs=["Harder to scale horizontally"],
            confidence=0.85,
        )

        assert arg.role == AgentRole.ADVOCATE_A
        assert arg.position == "PostgreSQL"
        assert len(arg.supporting_points) == 2
        assert len(arg.evidence) == 2
        assert len(arg.trade_offs) == 1
        assert arg.confidence == 0.85

    def test_argument_confidence_bounds(self):
        """Test that confidence must be between 0 and 1."""
        with pytest.raises(ValueError):
            Argument(
                role=AgentRole.ADVOCATE_A,
                position="Test",
                thesis="Test",
                supporting_points=[],
                confidence=1.5,  # Invalid
            )

        with pytest.raises(ValueError):
            Argument(
                role=AgentRole.ADVOCATE_A,
                position="Test",
                thesis="Test",
                supporting_points=[],
                confidence=-0.1,  # Invalid
            )


class TestCounterargument:
    """Tests for Counterargument model."""

    def test_create_counterargument(self):
        """Test creating a counterargument."""
        counter = Counterargument(
            target_point="MongoDB is more flexible",
            counter="Flexibility comes at cost of consistency",
            strength=ArgumentStrength.STRONG,
        )

        assert counter.target_point == "MongoDB is more flexible"
        assert counter.strength == ArgumentStrength.STRONG


class TestRebuttal:
    """Tests for Rebuttal model."""

    def test_create_rebuttal(self):
        """Test creating a rebuttal."""
        rebuttal = Rebuttal(
            role=AgentRole.ADVOCATE_A,
            counterarguments=[
                Counterargument(
                    target_point="Schema flexibility",
                    counter="Causes data inconsistency",
                    strength=ArgumentStrength.MODERATE,
                ),
            ],
            strengthened_points=["ACID is critical for financial data"],
            concessions=["MongoDB is easier to start with"],
        )

        assert rebuttal.role == AgentRole.ADVOCATE_A
        assert len(rebuttal.counterarguments) == 1
        assert len(rebuttal.strengthened_points) == 1
        assert len(rebuttal.concessions) == 1


class TestCritique:
    """Tests for Critique model."""

    def test_create_critique(self):
        """Test creating a critique."""
        critique = Critique(
            findings=[
                CritiqueFinding(
                    target=AgentRole.ADVOCATE_A,
                    category="logical_flaw",
                    description="Assumes all apps need ACID",
                    severity="moderate",
                ),
                CritiqueFinding(
                    target=AgentRole.ADVOCATE_B,
                    category="unsupported_claim",
                    description="No evidence for scale claims",
                    severity="critical",
                ),
            ],
            missing_considerations=["Cost analysis", "Team expertise"],
            overall_assessment="Both made valid points but missed key factors.",
        )

        assert len(critique.findings) == 2
        assert len(critique.missing_considerations) == 2

    def test_get_findings_for_advocate(self):
        """Test filtering findings by advocate."""
        critique = Critique(
            findings=[
                CritiqueFinding(
                    target=AgentRole.ADVOCATE_A,
                    category="strength",
                    description="Good evidence",
                    severity="positive",
                ),
                CritiqueFinding(
                    target=AgentRole.ADVOCATE_B,
                    category="logical_flaw",
                    description="Weak reasoning",
                    severity="moderate",
                ),
                CritiqueFinding(
                    target=AgentRole.ADVOCATE_A,
                    category="missing_consideration",
                    description="Ignored cost",
                    severity="minor",
                ),
            ],
            missing_considerations=[],
            overall_assessment="Analysis complete.",
        )

        a_findings = critique.get_findings_for(AgentRole.ADVOCATE_A)
        b_findings = critique.get_findings_for(AgentRole.ADVOCATE_B)

        assert len(a_findings) == 2
        assert len(b_findings) == 1


class TestVerdict:
    """Tests for Verdict model."""

    def test_create_verdict_with_winner(self):
        """Test creating a verdict with a winner."""
        verdict = Verdict(
            winner="PostgreSQL",
            confidence=0.85,
            reasoning=VerdictReasoning(
                key_factors=["ACID compliance", "Query complexity"],
                advocate_a_strengths=["Strong evidence"],
                advocate_a_weaknesses=["Ignored scaling"],
                advocate_b_strengths=["Good flexibility argument"],
                advocate_b_weaknesses=["Weak on consistency"],
            ),
            recommendation="Use PostgreSQL for the user service.",
            conditions=["Reconsider if scale exceeds 10M users"],
        )

        assert verdict.winner == "PostgreSQL"
        assert verdict.confidence == 0.85
        assert len(verdict.reasoning.key_factors) == 2

    def test_create_nuanced_verdict(self):
        """Test creating a nuanced verdict without clear winner."""
        verdict = Verdict(
            winner=None,
            confidence=0.6,
            reasoning=VerdictReasoning(
                key_factors=["Both valid for different scenarios"],
                advocate_a_strengths=[],
                advocate_a_weaknesses=[],
                advocate_b_strengths=[],
                advocate_b_weaknesses=[],
            ),
            recommendation="Use PostgreSQL for user data, MongoDB for logs.",
            conditions=["This hybrid approach adds complexity"],
            dissent="Some argue for full PostgreSQL simplicity.",
        )

        assert verdict.winner is None
        assert verdict.dissent is not None


class TestDebateResult:
    """Tests for DebateResult model."""

    def test_create_debate_result(self):
        """Test creating a complete debate result."""
        question = DebateQuestion(
            question="PostgreSQL vs MongoDB?",
            option_a="PostgreSQL",
            option_b="MongoDB",
        )

        rounds = [
            DebateRound(
                round_number=1,
                advocate_a_argument=Argument(
                    role=AgentRole.ADVOCATE_A,
                    position="PostgreSQL",
                    thesis="Best for consistency",
                    supporting_points=["ACID"],
                    confidence=0.8,
                ),
                advocate_b_argument=Argument(
                    role=AgentRole.ADVOCATE_B,
                    position="MongoDB",
                    thesis="Best for flexibility",
                    supporting_points=["Schema-less"],
                    confidence=0.75,
                ),
            )
        ]

        critique = Critique(
            findings=[],
            missing_considerations=[],
            overall_assessment="Good debate.",
        )

        verdict = Verdict(
            winner="PostgreSQL",
            confidence=0.8,
            reasoning=VerdictReasoning(
                key_factors=["Data consistency"],
                advocate_a_strengths=[],
                advocate_a_weaknesses=[],
                advocate_b_strengths=[],
                advocate_b_weaknesses=[],
            ),
            recommendation="Use PostgreSQL.",
        )

        result = DebateResult(
            question=question,
            rounds=rounds,
            critique=critique,
            verdict=verdict,
            total_duration_ms=5000,
        )

        assert result.summary == "Verdict: PostgreSQL (confidence: 80%)"
        assert result.total_duration_ms == 5000

    def test_to_markdown(self):
        """Test markdown export."""
        question = DebateQuestion(
            question="Test question?",
            option_a="A",
            option_b="B",
        )

        result = DebateResult(
            question=question,
            rounds=[],
            critique=Critique(
                findings=[],
                missing_considerations=[],
                overall_assessment="Test",
            ),
            verdict=Verdict(
                winner="A",
                confidence=0.9,
                reasoning=VerdictReasoning(
                    key_factors=["Factor 1"],
                    advocate_a_strengths=[],
                    advocate_a_weaknesses=[],
                    advocate_b_strengths=[],
                    advocate_b_weaknesses=[],
                ),
                recommendation="Choose A.",
            ),
            total_duration_ms=1000,
        )

        markdown = result.to_markdown()
        assert "# Debate: Test question?" in markdown
        assert "**Winner:** A" in markdown
        assert "Choose A." in markdown


class TestDebateConfig:
    """Tests for DebateConfig model."""

    def test_default_config(self):
        """Test default configuration values."""
        config = DebateConfig()

        assert config.num_rounds == 2
        assert config.include_rebuttals is True
        assert config.include_critique is True
        assert config.max_points_per_argument == 5
        assert config.temperature == 0.7

    def test_custom_config(self):
        """Test custom configuration."""
        config = DebateConfig(
            num_rounds=3,
            include_rebuttals=False,
            temperature=0.5,
        )

        assert config.num_rounds == 3
        assert config.include_rebuttals is False
        assert config.temperature == 0.5

    def test_config_bounds(self):
        """Test configuration bounds validation."""
        with pytest.raises(ValueError):
            DebateConfig(num_rounds=0)

        with pytest.raises(ValueError):
            DebateConfig(num_rounds=10)

        with pytest.raises(ValueError):
            DebateConfig(temperature=3.0)
