"""
DebateEngine FastAPI Server

Provides a REST API and web UI for running technical debates.

Endpoints:
    GET  /           - Web UI
    POST /api/debate - Run a debate
    GET  /api/health - Health check
"""

import os
from typing import Optional, List
from pathlib import Path

from fastapi import FastAPI, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, FileResponse
from pydantic import BaseModel, Field

from .engine import DebateEngine
from .config import Config
from .models import DebateConfig, AgentRole


app = FastAPI(
    title="DebateEngine API",
    description="Multi-Agent Adversarial Debate for Technical Decisions",
    version="0.1.0",
)

# CORS for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Global engine instance (lazy init)
_engine: Optional[DebateEngine] = None


def get_engine() -> DebateEngine:
    """Get or create DebateEngine instance."""
    global _engine
    if _engine is None:
        config = Config()
        _engine = DebateEngine(config=config)
    return _engine


# Request/Response models
class DebateRequest(BaseModel):
    """Request model for running a debate."""
    question: str = Field(..., description="The technical question to debate")
    option_a: str = Field(..., description="First option to argue for")
    option_b: str = Field(..., description="Second option to argue for")
    context: Optional[str] = Field(None, description="Additional context")
    domain: Optional[str] = Field(None, description="Technical domain")
    num_rounds: int = Field(default=2, ge=1, le=5, description="Number of rounds")
    quick_mode: bool = Field(default=False, description="Quick mode (1 round)")


class ArgumentResponse(BaseModel):
    """Argument in API response."""
    position: str
    thesis: str
    supporting_points: List[str]
    evidence: List[str]
    trade_offs: List[str]
    confidence: float


class CritiqueResponse(BaseModel):
    """Critique finding in response."""
    target: str
    category: str
    description: str
    severity: str


class VerdictResponse(BaseModel):
    """Verdict in API response."""
    winner: Optional[str]
    confidence: float
    recommendation: str
    key_factors: List[str]
    conditions: List[str]


class RoundResponse(BaseModel):
    """A single debate round."""
    round_number: int
    advocate_a: Optional[ArgumentResponse]
    advocate_b: Optional[ArgumentResponse]


class DebateResponse(BaseModel):
    """Full debate response."""
    question: str
    option_a: str
    option_b: str
    rounds: List[RoundResponse]
    critique_findings: List[CritiqueResponse]
    missing_considerations: List[str]
    verdict: VerdictResponse
    duration_ms: float


@app.get("/", response_class=HTMLResponse)
async def serve_frontend():
    """Serve the web UI."""
    frontend_path = Path(__file__).parent.parent / "frontend" / "index.html"
    if frontend_path.exists():
        return HTMLResponse(content=frontend_path.read_text())
    return HTMLResponse(content="<h1>Frontend not found</h1>", status_code=404)


@app.get("/api/health")
async def health_check():
    """Health check endpoint."""
    config = Config()
    available = config.validate_api_keys()
    return {
        "status": "ok",
        "service": "debate-engine",
        "available_providers": available,
    }


@app.post("/api/debate", response_model=DebateResponse)
async def run_debate(request: DebateRequest):
    """
    Run a technical debate between AI agents.

    Args:
        request: Debate request with question and options

    Returns:
        Complete debate result with verdict
    """
    try:
        engine = get_engine()

        # Configure debate
        debate_config = DebateConfig(
            num_rounds=1 if request.quick_mode else request.num_rounds,
            include_rebuttals=not request.quick_mode,
            include_critique=True,
        )

        # Run debate
        result = await engine.debate(
            question=request.question,
            option_a=request.option_a,
            option_b=request.option_b,
            context=request.context,
            domain=request.domain,
            debate_config=debate_config,
        )

        # Convert to response format
        rounds = []
        for round_data in result.rounds:
            round_resp = RoundResponse(
                round_number=round_data.round_number,
                advocate_a=ArgumentResponse(
                    position=round_data.advocate_a_argument.position,
                    thesis=round_data.advocate_a_argument.thesis,
                    supporting_points=round_data.advocate_a_argument.supporting_points,
                    evidence=round_data.advocate_a_argument.evidence,
                    trade_offs=round_data.advocate_a_argument.trade_offs,
                    confidence=round_data.advocate_a_argument.confidence,
                ) if round_data.advocate_a_argument else None,
                advocate_b=ArgumentResponse(
                    position=round_data.advocate_b_argument.position,
                    thesis=round_data.advocate_b_argument.thesis,
                    supporting_points=round_data.advocate_b_argument.supporting_points,
                    evidence=round_data.advocate_b_argument.evidence,
                    trade_offs=round_data.advocate_b_argument.trade_offs,
                    confidence=round_data.advocate_b_argument.confidence,
                ) if round_data.advocate_b_argument else None,
            )
            rounds.append(round_resp)

        critique_findings = []
        missing = []
        if result.critique:
            for f in result.critique.findings:
                critique_findings.append(CritiqueResponse(
                    target=f.target.value,
                    category=f.category,
                    description=f.description,
                    severity=f.severity,
                ))
            missing = result.critique.missing_considerations

        return DebateResponse(
            question=result.question.question,
            option_a=result.question.option_a,
            option_b=result.question.option_b,
            rounds=rounds,
            critique_findings=critique_findings,
            missing_considerations=missing,
            verdict=VerdictResponse(
                winner=result.verdict.winner,
                confidence=result.verdict.confidence,
                recommendation=result.verdict.recommendation,
                key_factors=result.verdict.reasoning.key_factors,
                conditions=result.verdict.conditions,
            ),
            duration_ms=result.total_duration_ms,
        )

    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/examples")
async def get_examples():
    """Get example debate questions."""
    return {
        "examples": [
            {
                "question": "Which database should we use for our user service?",
                "option_a": "PostgreSQL",
                "option_b": "MongoDB",
                "context": "1M users, complex queries with joins, read-heavy workload",
                "domain": "databases",
            },
            {
                "question": "Should we use microservices or a monolith?",
                "option_a": "Microservices",
                "option_b": "Monolith",
                "context": "Early-stage startup, team of 5 engineers",
                "domain": "architecture",
            },
            {
                "question": "Which frontend framework should we use?",
                "option_a": "React",
                "option_b": "Vue",
                "context": "Enterprise dashboard application, team familiar with JavaScript",
                "domain": "frontend",
            },
            {
                "question": "How should we handle authentication?",
                "option_a": "JWT tokens",
                "option_b": "Session-based auth",
                "context": "Multi-platform (web + mobile), security is critical",
                "domain": "security",
            },
            {
                "question": "Which cloud provider should we use?",
                "option_a": "AWS",
                "option_b": "GCP",
                "context": "ML-heavy workloads, team has some AWS experience",
                "domain": "infrastructure",
            },
        ]
    }


def main():
    """Run the server."""
    import uvicorn
    uvicorn.run(
        "debate_engine.api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
    )


if __name__ == "__main__":
    main()
