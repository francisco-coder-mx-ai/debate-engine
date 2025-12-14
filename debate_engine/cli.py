"""
Command-line interface for DebateEngine.

Provides an interactive way to run technical debates from the terminal.
"""

import asyncio
import sys
from typing import Optional

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.table import Table
from rich.markdown import Markdown
from rich import box

from .engine import DebateEngine
from .config import Config
from .models import DebateConfig

app = typer.Typer(
    name="debate-engine",
    help="Multi-Agent Adversarial Debate for Technical Decisions",
    add_completion=False,
)
console = Console()


def print_header():
    """Print the application header."""
    console.print()
    console.print(Panel.fit(
        "[bold blue]DebateEngine[/bold blue]\n"
        "[dim]Multi-Agent Adversarial Debate for Technical Decisions[/dim]",
        border_style="blue",
    ))
    console.print()


def print_verdict(result):
    """Print the debate verdict in a nice format."""
    verdict = result.verdict

    # Winner section
    if verdict.winner:
        console.print(Panel(
            f"[bold green]{verdict.winner}[/bold green]\n"
            f"[dim]Confidence: {verdict.confidence:.0%}[/dim]",
            title="[bold]Winner[/bold]",
            border_style="green",
        ))
    else:
        console.print(Panel(
            "[yellow]Nuanced - See Recommendation[/yellow]",
            title="[bold]Verdict[/bold]",
            border_style="yellow",
        ))

    console.print()

    # Recommendation
    console.print(Panel(
        verdict.recommendation,
        title="[bold]Recommendation[/bold]",
        border_style="blue",
    ))

    console.print()

    # Key factors
    console.print("[bold]Key Factors:[/bold]")
    for factor in verdict.reasoning.key_factors:
        console.print(f"  [cyan]•[/cyan] {factor}")

    console.print()

    # Conditions
    if verdict.conditions:
        console.print("[bold]Conditions:[/bold]")
        for cond in verdict.conditions:
            console.print(f"  [yellow]•[/yellow] {cond}")
        console.print()

    # Timing
    console.print(f"[dim]Debate completed in {result.total_duration_ms/1000:.1f} seconds[/dim]")


def print_full_debate(result):
    """Print the full debate transcript."""
    console.print()
    console.print("[bold underline]Full Debate Transcript[/bold underline]")
    console.print()

    for round_data in result.rounds:
        console.print(f"[bold cyan]━━━ Round {round_data.round_number} ━━━[/bold cyan]")
        console.print()

        # Advocate A
        if round_data.advocate_a_argument:
            arg = round_data.advocate_a_argument
            console.print(Panel(
                f"[bold]Thesis:[/bold] {arg.thesis}\n\n"
                f"[bold]Supporting Points:[/bold]\n" +
                "\n".join(f"  • {p}" for p in arg.supporting_points) +
                (f"\n\n[bold]Evidence:[/bold]\n" +
                 "\n".join(f"  • {e}" for e in arg.evidence) if arg.evidence else "") +
                (f"\n\n[bold]Trade-offs:[/bold]\n" +
                 "\n".join(f"  • {t}" for t in arg.trade_offs) if arg.trade_offs else "") +
                f"\n\n[dim]Confidence: {arg.confidence:.0%}[/dim]",
                title=f"[bold blue]Advocate A ({arg.position})[/bold blue]",
                border_style="blue",
            ))

        # Advocate B
        if round_data.advocate_b_argument:
            arg = round_data.advocate_b_argument
            console.print(Panel(
                f"[bold]Thesis:[/bold] {arg.thesis}\n\n"
                f"[bold]Supporting Points:[/bold]\n" +
                "\n".join(f"  • {p}" for p in arg.supporting_points) +
                (f"\n\n[bold]Evidence:[/bold]\n" +
                 "\n".join(f"  • {e}" for e in arg.evidence) if arg.evidence else "") +
                (f"\n\n[bold]Trade-offs:[/bold]\n" +
                 "\n".join(f"  • {t}" for t in arg.trade_offs) if arg.trade_offs else "") +
                f"\n\n[dim]Confidence: {arg.confidence:.0%}[/dim]",
                title=f"[bold magenta]Advocate B ({arg.position})[/bold magenta]",
                border_style="magenta",
            ))

        console.print()

    # Critique
    if result.critique:
        console.print("[bold cyan]━━━ Critic's Analysis ━━━[/bold cyan]")
        console.print()

        table = Table(box=box.ROUNDED)
        table.add_column("Target", style="cyan")
        table.add_column("Category", style="yellow")
        table.add_column("Finding", style="white")
        table.add_column("Severity", style="red")

        for finding in result.critique.findings:
            severity_color = {
                "critical": "red",
                "moderate": "yellow",
                "minor": "white",
                "positive": "green",
            }.get(finding.severity, "white")

            table.add_row(
                finding.target.value.replace("_", " ").title(),
                finding.category.replace("_", " ").title(),
                finding.description[:60] + "..." if len(finding.description) > 60 else finding.description,
                f"[{severity_color}]{finding.severity}[/{severity_color}]",
            )

        console.print(table)

        if result.critique.missing_considerations:
            console.print()
            console.print("[bold]Missing Considerations:[/bold]")
            for mc in result.critique.missing_considerations:
                console.print(f"  [yellow]•[/yellow] {mc}")

        console.print()


@app.command()
def debate(
    question: str = typer.Argument(..., help="The technical question to debate"),
    option_a: str = typer.Argument(..., help="First option to argue for"),
    option_b: str = typer.Argument(..., help="Second option to argue for"),
    context: Optional[str] = typer.Option(None, "--context", "-c", help="Additional context"),
    domain: Optional[str] = typer.Option(None, "--domain", "-d", help="Technical domain"),
    rounds: int = typer.Option(2, "--rounds", "-r", help="Number of debate rounds"),
    quick: bool = typer.Option(False, "--quick", "-q", help="Quick mode (1 round, no rebuttals)"),
    full: bool = typer.Option(False, "--full", "-f", help="Show full debate transcript"),
    export: Optional[str] = typer.Option(None, "--export", "-e", help="Export to markdown file"),
):
    """
    Run a technical debate between AI agents.

    Example:
        debate-engine "Which database should we use?" PostgreSQL MongoDB \\
            --context "User service, 1M users, read-heavy"
    """
    print_header()

    # Load config from environment
    config = Config()

    # Check API keys
    available = config.validate_api_keys()
    if not available:
        console.print("[red]Error: No API keys configured.[/red]")
        console.print("Set GOOGLE_API_KEY, OPENAI_API_KEY, or ANTHROPIC_API_KEY")
        raise typer.Exit(1)

    console.print(f"[bold]Question:[/bold] {question}")
    console.print(f"[bold]Option A:[/bold] {option_a}")
    console.print(f"[bold]Option B:[/bold] {option_b}")
    if context:
        console.print(f"[bold]Context:[/bold] {context}")
    console.print()

    # Create engine
    engine = DebateEngine(config=config)

    # Progress callback
    def on_progress(event: str, data):
        if event == "round_start":
            console.print(f"[cyan]Starting Round {data['round']}/{data['total']}...[/cyan]")
        elif event == "argument":
            console.print(f"  [dim]{data['agent']} {data['action']}[/dim]")
        elif event == "rebuttal":
            console.print(f"  [dim]{data['agent']} {data['action']}[/dim]")
        elif event == "critique_start":
            console.print(f"[cyan]{data['message']}[/cyan]")
        elif event == "verdict_start":
            console.print(f"[cyan]{data['message']}[/cyan]")

    engine.set_progress_callback(on_progress)

    # Configure debate
    debate_config = DebateConfig(
        num_rounds=1 if quick else rounds,
        include_rebuttals=not quick,
        include_critique=True,
    )

    # Run debate
    async def run():
        return await engine.debate(
            question=question,
            option_a=option_a,
            option_b=option_b,
            context=context,
            domain=domain,
            debate_config=debate_config,
        )

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        task = progress.add_task("Running debate...", total=None)
        result = asyncio.run(run())
        progress.remove_task(task)

    console.print()

    # Show full transcript if requested
    if full:
        print_full_debate(result)

    # Show verdict
    print_verdict(result)

    # Export if requested
    if export:
        markdown = result.to_markdown()
        with open(export, "w") as f:
            f.write(markdown)
        console.print(f"\n[green]Exported to {export}[/green]")


@app.command()
def interactive():
    """
    Interactive mode - enter debate questions conversationally.
    """
    print_header()

    config = Config()
    available = config.validate_api_keys()
    if not available:
        console.print("[red]Error: No API keys configured.[/red]")
        raise typer.Exit(1)

    console.print("[bold]Interactive Debate Mode[/bold]")
    console.print("[dim]Enter your debate questions or 'quit' to exit[/dim]\n")

    engine = DebateEngine(config=config)

    while True:
        try:
            question = console.input("[bold cyan]Question:[/bold cyan] ")
            if question.lower() in ("quit", "exit", "q"):
                break

            option_a = console.input("[bold blue]Option A:[/bold blue] ")
            option_b = console.input("[bold magenta]Option B:[/bold magenta] ")
            context = console.input("[dim]Context (optional):[/dim] ") or None

            console.print()
            console.print("[cyan]Running debate...[/cyan]")

            result = asyncio.run(engine.quick_debate(
                question=question,
                option_a=option_a,
                option_b=option_b,
                context=context,
            ))

            console.print()
            print_verdict(result)
            console.print()

        except KeyboardInterrupt:
            break
        except Exception as e:
            console.print(f"[red]Error: {e}[/red]")

    console.print("\n[dim]Goodbye![/dim]")


@app.command()
def version():
    """Show version information."""
    from . import __version__
    console.print(f"DebateEngine v{__version__}")


def main():
    """Entry point for the CLI."""
    app()


if __name__ == "__main__":
    main()
