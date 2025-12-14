# DebateEngine

**Multi-Agent Adversarial AI for Better Technical Decisions**

DebateEngine uses multiple AI agents to debate technical questions from opposing perspectives, producing more well-reasoned decisions than asking a single AI.

## Why Multi-Agent Debate?

When you ask a single AI "PostgreSQL vs MongoDB?", you often get:
- Generic pros/cons lists
- Popularity bias toward common choices
- Wishy-washy "it depends" answers

With DebateEngine:
- **Advocate A** argues strongly for PostgreSQL with evidence
- **Advocate B** argues strongly for MongoDB, countering A's points
- **Critic** identifies flaws and gaps in both arguments
- **Judge** synthesizes a nuanced, actionable verdict

The result: deeper analysis, explicit trade-offs, and better decisions.

## Features

- **Adversarial Debate**: Multiple agents argue from opposing positions
- **Structured Reasoning**: Arguments include thesis, evidence, and trade-offs
- **Neutral Analysis**: Critic identifies logical flaws and unsupported claims
- **Actionable Verdicts**: Judge provides specific recommendations with conditions
- **Multi-LLM Support**: Use GPT-4, Claude, Gemini, or mix models for diversity
- **Web UI**: Beautiful real-time debate visualization
- **CLI**: Quick debates from the command line
- **API**: REST endpoints for integration

## Installation

```bash
# Clone the repository
git clone https://github.com/akercito-AIcoder/debate-engine.git
cd debate-engine

# Install dependencies
pip install -e .

# Or with dev dependencies
pip install -e ".[dev]"
```

## Quick Start

### Python API

```python
import asyncio
from debate_engine import DebateEngine

async def main():
    engine = DebateEngine(
        google_api_key="your-key",  # Or set GOOGLE_API_KEY env var
    )

    result = await engine.debate(
        question="Which database should we use for our user service?",
        option_a="PostgreSQL",
        option_b="MongoDB",
        context="1M users, complex queries with joins, read-heavy workload",
    )

    print(f"Winner: {result.verdict.winner}")
    print(f"Confidence: {result.verdict.confidence:.0%}")
    print(f"Recommendation: {result.verdict.recommendation}")

asyncio.run(main())
```

### Command Line

```bash
# Set API key
export GOOGLE_API_KEY=your-key

# Run a debate
debate-engine "Which database?" PostgreSQL MongoDB --context "User service, complex queries"

# Quick mode (faster, single round)
debate-engine "Redis vs Memcached?" Redis Memcached --quick

# Interactive mode
debate-engine interactive
```

### Web UI

```bash
# Start the server
export GOOGLE_API_KEY=your-key
python -m uvicorn debate_engine.api:app --host 0.0.0.0 --port 8000

# Open http://localhost:8000 in your browser
```

## Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    DebateEngine                         │
├─────────────────────────────────────────────────────────┤
│                                                         │
│  ┌──────────────┐              ┌──────────────┐        │
│  │  ADVOCATE A  │     VS       │  ADVOCATE B  │        │
│  │  (Option A)  │              │  (Option B)  │        │
│  └──────────────┘              └──────────────┘        │
│         │                             │                │
│         └─────────────┬───────────────┘                │
│                       ▼                                │
│               ┌──────────────┐                         │
│               │    CRITIC    │                         │
│               │  (Neutral)   │                         │
│               └──────────────┘                         │
│                       │                                │
│                       ▼                                │
│               ┌──────────────┐                         │
│               │    JUDGE     │                         │
│               │  (Verdict)   │                         │
│               └──────────────┘                         │
│                                                         │
└─────────────────────────────────────────────────────────┘
```

## Debate Flow

1. **Opening Arguments**: Both advocates present their case
2. **Rebuttals**: Advocates counter opponent's points
3. **Critic Analysis**: Neutral review of both arguments
4. **Verdict**: Judge synthesizes final recommendation

## Example Output

```
Question: Which database for our user service?
Context: 1M users, complex queries, read-heavy

═══════════════════════════════════════════════════════
                      VERDICT
═══════════════════════════════════════════════════════

Winner: PostgreSQL
Confidence: 85%

Recommendation:
PostgreSQL is the better choice for this use case. The need
for complex queries with JOINs and ACID compliance for user
data integrity aligns strongly with PostgreSQL's strengths.
However, consider MongoDB for the activity feed subdomain
if eventual consistency is acceptable there.

Key Factors:
→ Complex queries with JOINs favor relational databases
→ ACID compliance critical for user data integrity
→ Read replicas can handle the read-heavy workload

Conditions:
• Reconsider if horizontal scaling needs exceed 10M users
• MongoDB may be better for unstructured activity logs
```

## API Keys

DebateEngine supports multiple LLM providers:

| Provider | Environment Variable | Models |
|----------|---------------------|--------|
| Google AI | `GOOGLE_API_KEY` | gemini-2.0-flash, gemini-pro |
| OpenAI | `OPENAI_API_KEY` | gpt-4, gpt-3.5-turbo |
| Anthropic | `ANTHROPIC_API_KEY` | claude-3-opus, claude-3-sonnet |

Get your API keys:
- **Google AI**: https://makersuite.google.com/app/apikey
- **OpenAI**: https://platform.openai.com/api-keys
- **Anthropic**: https://console.anthropic.com/

## Multi-LLM Configuration

Use different models for different agents to increase perspective diversity:

```python
from debate_engine import DebateEngine, Config

config = Config(
    google_api_key="...",
    openai_api_key="...",
    anthropic_api_key="...",

    advocate_a_model="gpt-4",        # OpenAI
    advocate_b_model="claude-3-opus", # Anthropic
    critic_model="gemini-pro",        # Google
    judge_model="gpt-4",              # OpenAI
)

engine = DebateEngine(config=config)
```

## Documentation

Open `docs/index.html` in your browser for comprehensive documentation including:
- System architecture diagrams
- Multi-agent AI concepts
- Prompt engineering techniques
- 30+ interview questions with answers

## Testing

```bash
# Run unit tests
pytest tests/

# Run with coverage
pytest tests/ --cov=debate_engine

# Run integration tests (requires API key)
GOOGLE_API_KEY=your-key pytest tests/test_engine.py
```

## Use Cases

- **Technology Decisions**: Database, framework, architecture choices
- **Design Reviews**: Evaluate trade-offs in system designs
- **Team Decisions**: Get balanced perspective on technical debates
- **Learning**: Understand both sides of technical topics
- **Interview Prep**: Practice evaluating technical arguments

## Limitations

- Requires API keys (not free)
- Slower than single-agent queries (~30-60 seconds)
- Quality depends on LLM capabilities
- May have LLM biases (mitigated but not eliminated)

## License

MIT

## Disclaimer

This tool provides AI-generated technical analysis. While multi-agent debate improves reasoning quality, it should complement—not replace—expert human judgment for critical decisions.
