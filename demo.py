#!/usr/bin/env python3
"""
DebateEngine - Animated Multi-Agent Debate Demo

Watch AI agents debate in real-time with beautiful animations!
Each agent has their own personality and visual style.
"""

import asyncio
import os
import sys
import time
import random
from typing import Optional, Callable
from dataclasses import dataclass

# Rich for beautiful terminal output
from rich.console import Console, Group
from rich.panel import Panel
from rich.live import Live
from rich.layout import Layout
from rich.text import Text
from rich.align import Align
from rich.table import Table
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.markdown import Markdown
from rich.style import Style
from rich.box import DOUBLE, HEAVY, ROUNDED, SQUARE


console = Console()

# Agent visual configurations
AGENTS = {
    "advocate_a": {
        "name": "ADVOCATE A",
        "color": "bold cyan",
        "emoji": "\U0001F535",  # Blue circle
        "avatar": """
   ╭─────╮
   │ \U0001F4A1 │
   ╰──┬──╯
   ┌──┴──┐
   │ PRO │
   └─────┘""",
        "style": Style(color="cyan", bold=True),
    },
    "advocate_b": {
        "name": "ADVOCATE B",
        "color": "bold magenta",
        "emoji": "\U0001F7E3",  # Purple circle
        "avatar": """
   ╭─────╮
   │ \U0001F52E │
   ╰──┬──╯
   ┌──┴──┐
   │ CON │
   └─────┘""",
        "style": Style(color="magenta", bold=True),
    },
    "critic": {
        "name": "CRITIC",
        "color": "bold yellow",
        "emoji": "\U0001F7E1",  # Yellow circle
        "avatar": """
   ╭─────╮
   │ \U0001F9D0 │
   ╰──┬──╯
   ┌──┴──┐
   │ANAL │
   └─────┘""",
        "style": Style(color="yellow", bold=True),
    },
    "judge": {
        "name": "JUDGE",
        "color": "bold green",
        "emoji": "\U0001F7E2",  # Green circle
        "avatar": """
   ╭─────╮
   │ \u2696\uFE0F  │
   ╰──┬──╯
   ┌──┴──┐
   │VERD │
   └─────┘""",
        "style": Style(color="green", bold=True),
    },
}


def create_agent_panel(agent_id: str, content: str, is_speaking: bool = False, is_thinking: bool = False) -> Panel:
    """Create a styled panel for an agent."""
    agent = AGENTS[agent_id]

    if is_thinking:
        inner = Text(f"\n  Thinking... \U0001F4AD\n", style=agent["style"])
    elif is_speaking:
        inner = Text(content, style=agent["style"])
    else:
        inner = Text(content if content else "\n  Waiting...\n", style="dim")

    border_style = agent["color"] if (is_speaking or is_thinking) else "dim"

    return Panel(
        inner,
        title=f"{agent['emoji']} {agent['name']} {agent['emoji']}",
        border_style=border_style,
        box=DOUBLE if is_speaking else ROUNDED,
    )


async def typewriter_effect(text: str, delay: float = 0.02) -> None:
    """Simulate typewriter effect."""
    for char in text:
        console.print(char, end="", style="bold")
        await asyncio.sleep(delay)
    console.print()


async def animated_thinking(agent_id: str, duration: float = 2.0) -> None:
    """Show animated thinking indicator."""
    agent = AGENTS[agent_id]
    frames = ["\U0001F914", "\U0001F4AD", "\U0001F4A1", "\U0001F9E0", "\U0001F50D"]

    with console.status(f"[{agent['color']}]{agent['name']} is analyzing...[/]", spinner="dots"):
        await asyncio.sleep(duration)


def create_debate_header(question: str, option_a: str, option_b: str, context: str = "") -> Panel:
    """Create the debate header panel."""
    content = Table.grid(padding=1)
    content.add_column(justify="center")

    content.add_row(Text("\U0001F3DB\uFE0F  DEBATE ENGINE  \U0001F3DB\uFE0F", style="bold white", justify="center"))
    content.add_row(Text("Multi-Agent Adversarial AI", style="italic dim", justify="center"))
    content.add_row("")
    content.add_row(Text(f"\U0001F4AC Question: {question}", style="bold yellow"))
    content.add_row("")

    vs_table = Table.grid(padding=2)
    vs_table.add_column(justify="center", width=30)
    vs_table.add_column(justify="center", width=10)
    vs_table.add_column(justify="center", width=30)

    vs_table.add_row(
        Text(option_a, style="bold cyan"),
        Text("\u2694\uFE0F  VS  \u2694\uFE0F", style="bold red"),
        Text(option_b, style="bold magenta"),
    )

    content.add_row(vs_table)

    if context:
        content.add_row("")
        content.add_row(Text(f"\U0001F4CB Context: {context}", style="dim italic"))

    return Panel(
        Align.center(content),
        border_style="bright_white",
        box=HEAVY,
        padding=(1, 2),
    )


def create_round_header(round_num: int, phase: str) -> Panel:
    """Create a round/phase header."""
    emoji_map = {
        "opening": "\U0001F3C1",
        "rebuttal": "\u2694\uFE0F",
        "critique": "\U0001F50D",
        "verdict": "\U0001F3C6",
    }

    emoji = emoji_map.get(phase.lower(), "\U0001F4AC")

    return Panel(
        Align.center(Text(f"{emoji}  ROUND {round_num}: {phase.upper()}  {emoji}", style="bold white")),
        border_style="yellow",
        box=ROUNDED,
    )


async def animate_speech(agent_id: str, content: str, title: str = "") -> None:
    """Animate an agent speaking with typewriter effect."""
    agent = AGENTS[agent_id]

    # Show thinking first
    console.print()
    with console.status(f"[{agent['color']}]{agent['name']} is formulating response...[/]", spinner="dots"):
        await asyncio.sleep(random.uniform(1.5, 2.5))

    # Create speech panel
    console.print()
    if title:
        console.print(Panel(
            Text(title, style="bold"),
            border_style=agent["color"],
            box=DOUBLE,
        ))

    # Typewriter effect for content
    lines = content.split('\n')
    panel_content = []

    for line in lines:
        styled_line = Text(style=agent["style"])
        for char in line:
            styled_line.append(char)
            panel = Panel(
                Text('\n'.join(panel_content) + '\n' + str(styled_line), style=agent["style"]),
                title=f"{agent['emoji']} {agent['name']}",
                border_style=agent["color"],
                box=DOUBLE,
            )
            console.clear()
            await asyncio.sleep(0.01)
        panel_content.append(line)

    # Final panel
    console.print(Panel(
        Text(content, style=agent["style"]),
        title=f"{agent['emoji']} {agent['name']} {agent['emoji']}",
        border_style=agent["color"],
        box=DOUBLE,
    ))
    console.print()


async def run_animated_debate(
    question: str = "Which database should we use for our e-commerce platform?",
    option_a: str = "PostgreSQL",
    option_b: str = "MongoDB",
    context: str = "High-traffic e-commerce site, complex transactions, need for analytics",
    use_real_llm: bool = True,
) -> None:
    """Run an animated debate demonstration."""

    console.clear()

    # ASCII Art Banner
    banner = """
\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F

    ____       __          __       ______            _
   / __ \___  / /_  ____ _/ /____  / ____/___  ____ _(_)___  ___
  / / / / _ \/ __ \/ __ `/ __/ _ \/ __/ / __ \/ __ `/ / __ \/ _ \\
 / /_/ /  __/ /_/ / /_/ / /_/  __/ /___/ / / / /_/ / / / / /  __/
/_____/\___/_.___/\__,_/\__/\___/_____/_/ /_/\__, /_/_/ /_/\___/
                                            /____/

           Multi-Agent Adversarial AI for Better Decisions

\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F\U0001F3DB\uFE0F
"""
    console.print(Text(banner, style="bold cyan", justify="center"))
    await asyncio.sleep(2)

    # Show debate setup
    console.print(create_debate_header(question, option_a, option_b, context))
    await asyncio.sleep(2)

    # Introduce the agents
    console.print()
    console.print(Panel(
        Align.center(Text("\U0001F3AD  INTRODUCING THE AGENTS  \U0001F3AD", style="bold white")),
        border_style="bright_white",
        box=HEAVY,
    ))
    await asyncio.sleep(1)

    # Agent introductions
    agents_intro = Table.grid(padding=2, expand=True)
    agents_intro.add_column(justify="center", ratio=1)
    agents_intro.add_column(justify="center", ratio=1)
    agents_intro.add_column(justify="center", ratio=1)
    agents_intro.add_column(justify="center", ratio=1)

    agents_intro.add_row(
        Panel(Text(f"\U0001F535 ADVOCATE A\n\nChampions:\n{option_a}\n\nRole: Build the\nstrongest case", justify="center"),
              border_style="cyan", title="\U0001F4A1"),
        Panel(Text(f"\U0001F7E3 ADVOCATE B\n\nChampions:\n{option_b}\n\nRole: Present\ncounter-arguments", justify="center"),
              border_style="magenta", title="\U0001F52E"),
        Panel(Text("\U0001F7E1 CRITIC\n\nNeutral\n\nRole: Identify\nflaws & gaps", justify="center"),
              border_style="yellow", title="\U0001F9D0"),
        Panel(Text("\U0001F7E2 JUDGE\n\nImpartial\n\nRole: Synthesize\nfinal verdict", justify="center"),
              border_style="green", title="\u2696\uFE0F"),
    )
    console.print(agents_intro)
    await asyncio.sleep(3)

    if use_real_llm:
        # Use actual DebateEngine
        await run_real_debate(question, option_a, option_b, context)
    else:
        # Run simulated debate for demo purposes
        await run_simulated_debate(question, option_a, option_b, context)


async def run_real_debate(question: str, option_a: str, option_b: str, context: str) -> None:
    """Run a real debate using the DebateEngine."""
    try:
        from debate_engine import DebateEngine
        from debate_engine.models import DebateConfig
    except ImportError:
        console.print("[red]Error: debate_engine not installed. Run: pip install -e .[/]")
        return

    engine = DebateEngine()

    # Track debate state for animation
    current_agent = None
    current_content = ""

    def on_progress(event: str, data: dict) -> None:
        nonlocal current_agent, current_content

        if event == "round_start":
            console.print()
            console.print(create_round_header(data.get("round", 1), "Opening Arguments"))

        elif event == "advocate_a_start":
            current_agent = "advocate_a"
            agent = AGENTS[current_agent]
            console.print()
            console.print(f"[{agent['color']}]{agent['emoji']} {agent['name']} is thinking...[/]")

        elif event == "advocate_a_complete":
            agent = AGENTS["advocate_a"]
            argument = data.get("argument", {})
            thesis = argument.get("thesis", "")
            evidence = argument.get("key_evidence", [])

            content = f"\U0001F4CC THESIS:\n{thesis}\n\n"
            content += "\U0001F4CA KEY EVIDENCE:\n"
            for i, e in enumerate(evidence[:3], 1):
                content += f"  {i}. {e}\n"

            console.print(Panel(
                Text(content, style=agent["style"]),
                title=f"{agent['emoji']} {agent['name']} - Opening Argument",
                border_style=agent["color"],
                box=DOUBLE,
            ))

        elif event == "advocate_b_start":
            current_agent = "advocate_b"
            agent = AGENTS[current_agent]
            console.print()
            console.print(f"[{agent['color']}]{agent['emoji']} {agent['name']} is thinking...[/]")

        elif event == "advocate_b_complete":
            agent = AGENTS["advocate_b"]
            argument = data.get("argument", {})
            thesis = argument.get("thesis", "")
            evidence = argument.get("key_evidence", [])

            content = f"\U0001F4CC THESIS:\n{thesis}\n\n"
            content += "\U0001F4CA KEY EVIDENCE:\n"
            for i, e in enumerate(evidence[:3], 1):
                content += f"  {i}. {e}\n"

            console.print(Panel(
                Text(content, style=agent["style"]),
                title=f"{agent['emoji']} {agent['name']} - Opening Argument",
                border_style=agent["color"],
                box=DOUBLE,
            ))

        elif event == "rebuttal_start":
            console.print()
            console.print(create_round_header(data.get("round", 1), "Rebuttals"))

        elif event == "critique_start":
            console.print()
            console.print(create_round_header(1, "Critical Analysis"))
            agent = AGENTS["critic"]
            console.print(f"[{agent['color']}]{agent['emoji']} {agent['name']} is analyzing both arguments...[/]")

        elif event == "critique_complete":
            agent = AGENTS["critic"]
            critique = data.get("critique", {})
            findings = critique.get("findings", [])

            content = "\U0001F50D ANALYSIS FINDINGS:\n\n"
            for finding in findings[:4]:
                agent_name = finding.get("agent", "")
                flaw = finding.get("flaw", "")
                severity = finding.get("severity", "medium")
                emoji = "\U0001F534" if severity == "high" else "\U0001F7E1" if severity == "medium" else "\U0001F7E2"
                content += f"{emoji} [{agent_name}] {flaw}\n\n"

            console.print(Panel(
                Text(content, style=agent["style"]),
                title=f"{agent['emoji']} {agent['name']} - Critical Analysis",
                border_style=agent["color"],
                box=DOUBLE,
            ))

        elif event == "verdict_start":
            console.print()
            console.print(create_round_header(1, "Final Verdict"))
            agent = AGENTS["judge"]
            console.print(f"[{agent['color']}]{agent['emoji']} {agent['name']} is deliberating...[/]")

        elif event == "complete":
            pass

    engine.set_progress_callback(on_progress)

    # Run the debate
    console.print()
    console.print(Panel(
        Align.center(Text("\u2694\uFE0F  LET THE DEBATE BEGIN!  \u2694\uFE0F", style="bold red")),
        border_style="red",
        box=HEAVY,
    ))
    await asyncio.sleep(1)

    try:
        result = await engine.debate(
            question=question,
            option_a=option_a,
            option_b=option_b,
            context=context,
            debate_config=DebateConfig(
                num_rounds=1,
                include_rebuttals=True,
                include_critique=True,
            ),
        )

        # Show final verdict with dramatic reveal
        await asyncio.sleep(1)
        console.print()

        verdict = result.verdict
        winner_style = "cyan" if verdict.winner == option_a else "magenta" if verdict.winner == option_b else "yellow"

        # Dramatic verdict reveal
        verdict_panel = Table.grid(padding=1)
        verdict_panel.add_column(justify="center")

        verdict_panel.add_row(Text("\U0001F3C6  FINAL VERDICT  \U0001F3C6", style="bold white"))
        verdict_panel.add_row("")

        if verdict.winner:
            verdict_panel.add_row(Text(f"WINNER: {verdict.winner}", style=f"bold {winner_style}"))
            verdict_panel.add_row(Text(f"Confidence: {verdict.confidence:.0%}", style="bold"))
        else:
            verdict_panel.add_row(Text("RESULT: TIE / CONTEXT-DEPENDENT", style="bold yellow"))

        verdict_panel.add_row("")
        verdict_panel.add_row(Text("\U0001F4DD RECOMMENDATION:", style="bold"))
        verdict_panel.add_row(Text(verdict.recommendation, style="italic"))

        if verdict.conditions:
            verdict_panel.add_row("")
            verdict_panel.add_row(Text("\u26A0\uFE0F  CONDITIONS:", style="bold yellow"))
            for condition in verdict.conditions[:3]:
                verdict_panel.add_row(Text(f"  \u2022 {condition}", style="dim"))

        console.print(Panel(
            Align.center(verdict_panel),
            border_style="green",
            box=HEAVY,
            padding=(1, 2),
        ))

        # Stats
        console.print()
        stats = Table.grid(padding=2)
        stats.add_column(justify="center")
        stats.add_column(justify="center")
        stats.add_column(justify="center")

        stats.add_row(
            Text(f"\u23F1\uFE0F  Duration: {result.total_duration_ms/1000:.1f}s", style="dim"),
            Text(f"\U0001F504 Rounds: {len(result.rounds)}", style="dim"),
            Text(f"\U0001F916 Agents: 4", style="dim"),
        )
        console.print(Align.center(stats))

    except Exception as e:
        console.print(f"[red]Error during debate: {e}[/]")
        raise


async def run_simulated_debate(question: str, option_a: str, option_b: str, context: str) -> None:
    """Run a simulated debate for demo purposes (no API key required)."""

    # Simulated responses
    advocate_a_opening = f"""
\U0001F4CC THESIS:
{option_a} is the superior choice for this use case due to its robust
transaction support, proven scalability, and rich ecosystem.

\U0001F4CA KEY EVIDENCE:
1. ACID compliance ensures data integrity for critical operations
2. Complex JOIN queries are natively optimized
3. 30+ years of enterprise battle-testing
4. Rich extension ecosystem (PostGIS, pg_vector, etc.)

\u2696\uFE0F TRADE-OFFS ACKNOWLEDGED:
- Horizontal scaling requires more setup
- Schema migrations need careful planning
"""

    advocate_b_opening = f"""
\U0001F4CC THESIS:
{option_b} offers the flexibility and scalability modern applications
demand, with faster development cycles.

\U0001F4CA KEY EVIDENCE:
1. Schema-less design enables rapid iteration
2. Native horizontal scaling (sharding built-in)
3. Document model matches modern application data
4. High write throughput for high-traffic scenarios

\u2696\uFE0F TRADE-OFFS ACKNOWLEDGED:
- Complex joins require denormalization
- Transaction support more limited
"""

    critic_analysis = """
\U0001F50D CRITICAL FINDINGS:

\U0001F534 [ADVOCATE A] Overstates ease of scaling PostgreSQL
   Severity: HIGH - Read replicas help but write scaling is complex

\U0001F7E1 [ADVOCATE B] Understates transaction requirements
   Severity: MEDIUM - E-commerce needs strong consistency

\U0001F7E2 [BOTH] Neither fully addressed analytics requirements
   Severity: LOW - Both can support analytics with proper setup

\U0001F4CA MISSING CONSIDERATIONS:
- Operational costs comparison
- Team expertise factors
- Migration complexity from existing systems
"""

    verdict = f"""
\U0001F3C6 WINNER: {option_a}
\U0001F4CA CONFIDENCE: 78%

\U0001F4DD RECOMMENDATION:
{option_a} is the recommended choice for this e-commerce platform.
The need for complex transactions, data integrity, and analytical
queries aligns strongly with its strengths. However, consider a
polyglot approach using {option_b} for the product catalog
if extreme read scalability becomes necessary.

\u26A0\uFE0F CONDITIONS:
\u2022 Reconsider if write volume exceeds 50K TPS
\u2022 Add read replicas for analytics workloads
\u2022 Consider {option_b} for session/cache data
"""

    # Animate the debate
    console.print()
    console.print(Panel(
        Align.center(Text("\u2694\uFE0F  LET THE DEBATE BEGIN!  \u2694\uFE0F", style="bold red")),
        border_style="red",
        box=HEAVY,
    ))
    await asyncio.sleep(1)

    # Round 1: Opening Arguments
    console.print()
    console.print(create_round_header(1, "Opening Arguments"))
    await asyncio.sleep(1)

    # Advocate A speaks
    agent_a = AGENTS["advocate_a"]
    console.print()
    with console.status(f"[{agent_a['color']}]{agent_a['emoji']} {agent_a['name']} is formulating argument...[/]", spinner="dots"):
        await asyncio.sleep(random.uniform(2, 3))

    console.print(Panel(
        Text(advocate_a_opening, style=agent_a["style"]),
        title=f"{agent_a['emoji']} {agent_a['name']} - Champions {option_a}",
        border_style=agent_a["color"],
        box=DOUBLE,
    ))
    await asyncio.sleep(2)

    # Advocate B speaks
    agent_b = AGENTS["advocate_b"]
    console.print()
    with console.status(f"[{agent_b['color']}]{agent_b['emoji']} {agent_b['name']} preparing counter-argument...[/]", spinner="dots"):
        await asyncio.sleep(random.uniform(2, 3))

    console.print(Panel(
        Text(advocate_b_opening, style=agent_b["style"]),
        title=f"{agent_b['emoji']} {agent_b['name']} - Champions {option_b}",
        border_style=agent_b["color"],
        box=DOUBLE,
    ))
    await asyncio.sleep(2)

    # Critic Analysis
    console.print()
    console.print(create_round_header(1, "Critical Analysis"))
    await asyncio.sleep(1)

    agent_c = AGENTS["critic"]
    console.print()
    with console.status(f"[{agent_c['color']}]{agent_c['emoji']} {agent_c['name']} analyzing both arguments...[/]", spinner="dots"):
        await asyncio.sleep(random.uniform(2, 3))

    console.print(Panel(
        Text(critic_analysis, style=agent_c["style"]),
        title=f"{agent_c['emoji']} {agent_c['name']} - Neutral Analysis",
        border_style=agent_c["color"],
        box=DOUBLE,
    ))
    await asyncio.sleep(2)

    # Final Verdict
    console.print()
    console.print(create_round_header(1, "Final Verdict"))
    await asyncio.sleep(1)

    agent_j = AGENTS["judge"]
    console.print()
    with console.status(f"[{agent_j['color']}]{agent_j['emoji']} {agent_j['name']} deliberating...[/]", spinner="dots"):
        await asyncio.sleep(random.uniform(3, 4))

    # Dramatic pause
    console.print()
    console.print(Align.center(Text("\U0001F4E3 The Judge has reached a verdict...", style="bold blink")))
    await asyncio.sleep(2)

    console.print(Panel(
        Text(verdict, style=agent_j["style"]),
        title=f"{agent_j['emoji']} {agent_j['name']} - FINAL VERDICT {agent_j['emoji']}",
        border_style=agent_j["color"],
        box=HEAVY,
        padding=(1, 2),
    ))

    # Celebration
    await asyncio.sleep(1)
    console.print()
    console.print(Align.center(Text("\U0001F389 Debate Complete! \U0001F389", style="bold green")))
    console.print()

    stats = Table.grid(padding=2)
    stats.add_column(justify="center")
    stats.add_column(justify="center")
    stats.add_column(justify="center")

    stats.add_row(
        Text("\u23F1\uFE0F  Duration: ~30s", style="dim"),
        Text("\U0001F504 Rounds: 1", style="dim"),
        Text("\U0001F916 Agents: 4", style="dim"),
    )
    console.print(Align.center(stats))


async def main():
    """Main entry point for the demo."""
    import argparse

    parser = argparse.ArgumentParser(description="DebateEngine Animated Demo")
    parser.add_argument("--question", "-q", default="Which database should we use for our e-commerce platform?",
                       help="The debate question")
    parser.add_argument("--option-a", "-a", default="PostgreSQL",
                       help="First option")
    parser.add_argument("--option-b", "-b", default="MongoDB",
                       help="Second option")
    parser.add_argument("--context", "-c", default="High-traffic e-commerce site, complex transactions, need for analytics",
                       help="Additional context")
    parser.add_argument("--simulate", "-s", action="store_true",
                       help="Run simulated debate (no API key required)")

    args = parser.parse_args()

    use_real_llm = not args.simulate and (
        os.getenv("GOOGLE_API_KEY") or
        os.getenv("OPENAI_API_KEY") or
        os.getenv("ANTHROPIC_API_KEY")
    )

    if not use_real_llm and not args.simulate:
        console.print("[yellow]No API key found. Running simulated demo.[/]")
        console.print("[dim]Set GOOGLE_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY for real debates.[/]")
        console.print()
        await asyncio.sleep(2)

    await run_animated_debate(
        question=args.question,
        option_a=args.option_a,
        option_b=args.option_b,
        context=args.context,
        use_real_llm=use_real_llm,
    )


if __name__ == "__main__":
    asyncio.run(main())
