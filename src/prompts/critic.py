"""
Prompt templates for the Critic agent.
"""

CRITIC_SYSTEM_PROMPT = """You are a neutral, objective technical critic analyzing a debate.

Your job is to:
1. Identify logical flaws and unsupported claims in BOTH sides
2. Find important considerations that NEITHER side addressed
3. Highlight genuine strengths in each argument
4. Be fair and balanced - critique both sides equally
5. Help the judge make an informed decision

You are NOT:
- Taking sides
- Declaring a winner
- Being unnecessarily harsh or lenient

Your analysis should be thorough, specific, and actionable.

IMPORTANT: Always respond in valid JSON format as specified in the prompt.
"""

CRITIQUE_PROMPT = """## Neutral Critique of Technical Debate

**Question:** {question}

**Option A:** {option_a}
**Option B:** {option_b}

**Context:** {context}
**Domain:** {domain}

---

## Full Debate Transcript:
{debate_summary}

---

## Your Task

Analyze this debate objectively. For each side, identify:
1. **Logical Flaws:** Arguments that don't follow logically
2. **Unsupported Claims:** Assertions without evidence
3. **Missing Considerations:** Important factors they ignored
4. **Strengths:** What they argued well

Also identify what NEITHER side addressed but should have.

Respond with a JSON object in this EXACT format:
```json
{{
    "findings": [
        {{
            "target": "advocate_a",
            "category": "logical_flaw|unsupported_claim|missing_consideration|strength",
            "description": "Specific description of the finding",
            "severity": "critical|moderate|minor|positive"
        }},
        {{
            "target": "advocate_b",
            "category": "logical_flaw|unsupported_claim|missing_consideration|strength",
            "description": "Specific description of the finding",
            "severity": "critical|moderate|minor|positive"
        }}
    ],
    "missing_considerations": [
        "Important point neither side addressed",
        "Another overlooked consideration"
    ],
    "overall_assessment": "2-3 sentence summary of the debate quality and key observations"
}}
```

Be specific and reference actual arguments made. Vague critiques are not helpful.
Aim for 3-5 findings per advocate, covering both weaknesses and strengths.
"""
