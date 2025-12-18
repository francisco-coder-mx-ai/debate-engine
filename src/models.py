"""
Data models for the DebateEngine system.

Defines all structured data types used in multi-agent debates including
questions, arguments, critiques, and verdicts.
"""

from enum import Enum
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, Field


class AgentRole(str, Enum):
    """Roles that agents can play in a debate."""
    ADVOCATE_A = "advocate_a"
    ADVOCATE_B = "advocate_b"
    CRITIC = "critic"
    JUDGE = "judge"


class ArgumentStrength(str, Enum):
    """Strength rating for arguments."""
    STRONG = "strong"
    MODERATE = "moderate"
    WEAK = "weak"
    FLAWED = "flawed"


class DebateQuestion(BaseModel):
    """
    A technical question to be debated.

    The question defines two options (A and B) that advocates will argue for.
    Optional context provides background information.
    """
    question: str = Field(..., description="The main question to debate")
    option_a: str = Field(..., description="First option to argue for")
    option_b: str = Field(..., description="Second option to argue for")
    context: Optional[str] = Field(None, description="Additional context or constraints")
    domain: Optional[str] = Field(None, description="Technical domain (e.g., 'databases', 'architecture')")

    class Config:
        json_schema_extra = {
            "example": {
                "question": "Which database should we use for our user service?",
                "option_a": "PostgreSQL",
                "option_b": "MongoDB",
                "context": "Service handles 1M users, needs complex queries with joins, read-heavy workload",
                "domain": "databases"
            }
        }


class Argument(BaseModel):
    """
    An argument made by an advocate for their position.

    Contains the main thesis, supporting points, evidence,
    and acknowledgment of limitations.
    """
    role: AgentRole = Field(..., description="Which advocate made this argument")
    position: str = Field(..., description="The option being argued for")
    thesis: str = Field(..., description="Main argument thesis (1-2 sentences)")
    supporting_points: List[str] = Field(..., description="Key supporting points")
    evidence: List[str] = Field(default_factory=list, description="Technical evidence or examples")
    trade_offs: List[str] = Field(default_factory=list, description="Acknowledged trade-offs")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in argument (0-1)")

    class Config:
        json_schema_extra = {
            "example": {
                "role": "advocate_a",
                "position": "PostgreSQL",
                "thesis": "PostgreSQL is the better choice because ACID compliance and complex queries are critical for user data integrity.",
                "supporting_points": [
                    "Full ACID compliance ensures data consistency",
                    "Mature ecosystem with extensive tooling",
                    "JOINs are native and optimized"
                ],
                "evidence": [
                    "PostgreSQL handles 10K TPS in benchmarks with proper indexing",
                    "Used by Stripe, Instagram for similar workloads"
                ],
                "trade_offs": [
                    "Horizontal scaling is more complex than MongoDB",
                    "Schema migrations require more planning"
                ],
                "confidence": 0.85
            }
        }


class Counterargument(BaseModel):
    """
    A counterargument responding to an opponent's point.
    """
    target_point: str = Field(..., description="The point being countered")
    counter: str = Field(..., description="The counterargument")
    strength: ArgumentStrength = Field(..., description="Strength of this counter")


class Rebuttal(BaseModel):
    """
    A rebuttal to counterarguments from the opponent.
    """
    role: AgentRole = Field(..., description="Which advocate made this rebuttal")
    counterarguments: List[Counterargument] = Field(..., description="Responses to opponent's points")
    strengthened_points: List[str] = Field(default_factory=list, description="Points strengthened after hearing opposition")
    concessions: List[str] = Field(default_factory=list, description="Points conceded to opponent")


class CritiqueFinding(BaseModel):
    """
    A single finding from the critic's analysis.
    """
    target: AgentRole = Field(..., description="Which advocate's argument this critiques")
    category: str = Field(..., description="Category: 'logical_flaw', 'missing_consideration', 'unsupported_claim', 'strength'")
    description: str = Field(..., description="Description of the finding")
    severity: str = Field(..., description="Severity: 'critical', 'moderate', 'minor', 'positive'")


class Critique(BaseModel):
    """
    The critic's analysis of both advocates' arguments.

    The critic is neutral and identifies flaws, gaps, and strengths
    in both positions to help the judge make an informed decision.
    """
    findings: List[CritiqueFinding] = Field(..., description="All critique findings")
    missing_considerations: List[str] = Field(default_factory=list, description="Important points neither side addressed")
    overall_assessment: str = Field(..., description="Summary assessment of the debate quality")

    def get_findings_for(self, role: AgentRole) -> List[CritiqueFinding]:
        """Get findings targeting a specific advocate."""
        return [f for f in self.findings if f.target == role]


class VerdictReasoning(BaseModel):
    """
    The judge's reasoning for their verdict.
    """
    key_factors: List[str] = Field(..., description="Key factors that influenced the decision")
    advocate_a_strengths: List[str] = Field(..., description="What Advocate A did well")
    advocate_a_weaknesses: List[str] = Field(..., description="Where Advocate A fell short")
    advocate_b_strengths: List[str] = Field(..., description="What Advocate B did well")
    advocate_b_weaknesses: List[str] = Field(..., description="Where Advocate B fell short")


class Verdict(BaseModel):
    """
    The judge's final verdict on the debate.

    Includes the winner, confidence, reasoning, and a synthesized
    recommendation that may combine the best of both positions.
    """
    winner: Optional[str] = Field(None, description="The winning option (or None if tie/nuanced)")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Confidence in verdict (0-1)")
    reasoning: VerdictReasoning = Field(..., description="Detailed reasoning")
    recommendation: str = Field(..., description="Final recommendation with nuance")
    conditions: List[str] = Field(default_factory=list, description="Conditions under which recommendation changes")
    dissent: Optional[str] = Field(None, description="Any dissenting view worth noting")


class DebateRound(BaseModel):
    """
    A single round of the debate.
    """
    round_number: int = Field(..., description="Round number (1-indexed)")
    advocate_a_argument: Optional[Argument] = None
    advocate_b_argument: Optional[Argument] = None
    advocate_a_rebuttal: Optional[Rebuttal] = None
    advocate_b_rebuttal: Optional[Rebuttal] = None
    timestamp: datetime = Field(default_factory=datetime.now)


class DebateResult(BaseModel):
    """
    Complete result of a debate including all rounds,
    critiques, and final verdict.
    """
    question: DebateQuestion = Field(..., description="The original question")
    rounds: List[DebateRound] = Field(..., description="All debate rounds")
    critique: Critique = Field(..., description="Critic's analysis")
    verdict: Verdict = Field(..., description="Judge's final verdict")
    total_duration_ms: float = Field(..., description="Total debate duration in milliseconds")
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")

    @property
    def summary(self) -> str:
        """Generate a brief summary of the debate result."""
        if self.verdict.winner:
            return f"Verdict: {self.verdict.winner} (confidence: {self.verdict.confidence:.0%})"
        return f"Nuanced verdict - see recommendation"

    def to_markdown(self) -> str:
        """Export debate result as formatted markdown."""
        lines = [
            f"# Debate: {self.question.question}",
            "",
            f"**Option A:** {self.question.option_a}",
            f"**Option B:** {self.question.option_b}",
            "",
        ]

        if self.question.context:
            lines.extend([f"**Context:** {self.question.context}", ""])

        lines.extend([
            "---",
            "",
            "## Verdict",
            "",
            f"**Winner:** {self.verdict.winner or 'Nuanced (see recommendation)'}",
            f"**Confidence:** {self.verdict.confidence:.0%}",
            "",
            f"### Recommendation",
            self.verdict.recommendation,
            "",
        ])

        if self.verdict.conditions:
            lines.extend([
                "### Conditions",
                "",
            ])
            for cond in self.verdict.conditions:
                lines.append(f"- {cond}")
            lines.append("")

        lines.extend([
            "---",
            "",
            "## Key Reasoning",
            "",
        ])

        for factor in self.verdict.reasoning.key_factors:
            lines.append(f"- {factor}")

        lines.extend([
            "",
            f"*Debate completed in {self.total_duration_ms/1000:.1f}s*",
        ])

        return "\n".join(lines)


class DebateConfig(BaseModel):
    """
    Configuration for a debate session.
    """
    num_rounds: int = Field(default=2, ge=1, le=5, description="Number of debate rounds")
    include_rebuttals: bool = Field(default=True, description="Include rebuttal phase")
    include_critique: bool = Field(default=True, description="Include critic analysis")
    max_points_per_argument: int = Field(default=5, description="Max supporting points per argument")
    temperature: float = Field(default=0.7, ge=0.0, le=2.0, description="LLM temperature for creativity")
