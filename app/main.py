
import typer

from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt

from app.hardware.collector import get_hardware_snapshot
from app.llm.agent import HardwareMindSession, ask_hardwaremind


app = typer.Typer(
    help="HardwareMind - Local Linux Hardware Assistant",
    invoke_without_command=True,
    no_args_is_help=False,
)

console = Console()


def display_banner() -> None:
    """Display the HardwareMind welcome banner."""

    console.print(
        Panel(
            "[bold cyan]HardwareMind[/bold cyan]\n"
            "[dim]Your Local Linux Hardware Assistant[/dim]\n\n"
            "[green]Powered by Qwen3 and Ollama[/green]",
            border_style="cyan",
            padding=(1, 2),
        )
    )


def format_bytes(value: int | None) -> str:
    """Convert bytes into a human-readable GiB value."""

    if value is None:
        return "Unavailable"

    gib = value / (1024 ** 3)
    return f"{gib:.2f} GiB"


def add_hardware_section(console, title: str, fields: dict[str, str | int],) -> None:
    """Display one hardware component as a Rich table."""

    table = Table(
        title=f"[bold cyan]{title}[/bold cyan]",
        show_header=True,
        header_style="bold magenta",
        expand=True,
    )

    table.add_column("Property", style="cyan")
    table.add_column("Value", style="white")

    for key, value in fields.items():
        table.add_row(str(key), str(value))

    console.print(table)
    console.print()


def interactive_mode() -> None:
    """Start an interactive hardware Q&A session."""

    display_banner()

    console.print(
        "\n[dim]Ask questions about your hardware.[/dim]"
    )
    console.print(
        "[dim]Type 'exit' or 'quit' to close HardwareMind.[/dim]\n"
    )

    session = HardwareMindSession()

    while True:
        try:
            question = Prompt.ask("[bold cyan]HardwareMind[/bold cyan]")

            if question.strip().lower() in {"exit", "quit"}:
                console.print(
                    "\n[green]Thank you for using HardwareMind![/green]"
                )
                break

            if not question.strip():
                continue

            with console.status(
                "[cyan]HardwareMind is thinking...[/cyan]",
                spinner="dots",
            ):
                answer = session.ask(question)

            console.print(
                Panel(
                    Markdown(answer),
                    title="[bold green]HardwareMind[/bold green]",
                    border_style="green",
                    padding=(1, 2),
                )
            )

        except (KeyboardInterrupt, EOFError):
            console.print("\n[yellow]Session closed.[/yellow]")
            break

        except Exception as exc:
            console.print(
                f"\n[bold red]Error:[/bold red] {exc}\n"
            )


@app.callback()
def main(ctx: typer.Context) -> None:
    """Launch HardwareMind interactive mode."""

    if ctx.invoked_subcommand is None:
        interactive_mode()


@app.command()
def ask(
    question: str = typer.Argument(
        ...,
        help="Ask a question about your computer hardware.",
    )
) -> None:
    """Ask HardwareMind a single question."""

    display_banner()

    try:
        with console.status(
            "[cyan]HardwareMind is thinking...[/cyan]",
            spinner="dots",
        ):
            answer = ask_hardwaremind(question)

        console.print(
            Panel(
                Markdown(answer),
                title="[bold green]HardwareMind[/bold green]",
                border_style="green",
                padding=(1, 2),
            )
        )

    except Exception as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=1)

@app.command()
def hardware() -> None:
    """Display a complete hardware snapshot."""

    display_banner()

    try:
        with console.status(
            "[cyan]Collecting hardware information...[/cyan]",
            spinner="dots",
        ):
            snapshot = get_hardware_snapshot()

        # CPU
        if snapshot.cpu.available:
            cpu = snapshot.cpu

            add_hardware_section(
                console,
                "CPU",
                {
                    "Processor": cpu.model or "Unavailable",
                    "Architecture": cpu.architecture or "Unavailable",
                    "Cores": cpu.cores if cpu.cores is not None else "Unavailable",
                    "Threads": cpu.threads if cpu.threads is not None else "Unavailable",
                    "Threads per Core": (
                        cpu.threads_per_core
                        if cpu.threads_per_core is not None
                        else "Unavailable"
                    ),
                    "Maximum Frequency": (
                        f"{cpu.max_frequency:.2f} MHz"
                        if cpu.max_frequency is not None
                        else "Unavailable"
                    ),
                    "Cache": cpu.cache or "Unavailable",
                },
            )
        else:
            console.print(
                f"[red]CPU unavailable:[/red] {snapshot.cpu.error or 'Unknown error'}"
            )

        # Memory
        if snapshot.memory.available:
            memory = snapshot.memory

            add_hardware_section(
                console,
                "MEMORY",
                {
                    "Total": format_bytes(memory.total_bytes),
                    "Used": format_bytes(memory.used_bytes),
                    "Free": format_bytes(memory.free_bytes),
                    "Available": format_bytes(memory.available_bytes),
                },
            )
        else:
            console.print(
                f"[red]Memory unavailable:[/red] {snapshot.memory.error or 'Unknown error'}"
            )

        # Storage
        if snapshot.storage.available:
            physical_devices = [
                device
                for device in snapshot.storage.devices
                if device.type == "disk"
            ]

            if physical_devices:
                storage_table = Table(
                    title="[bold cyan]PHYSICAL STORAGE[/bold cyan]",
                    header_style="bold magenta",
                    expand=True,
                )

                storage_table.add_column("Device", style="cyan")
                storage_table.add_column("Model")
                storage_table.add_column("Capacity")
                storage_table.add_column("Interface")

                for device in physical_devices:
                    storage_table.add_row(
                        device.name,
                        device.model or "Unknown",
                        device.size,
                        device.tran or "Unknown",
                    )

                console.print(storage_table)
                console.print()

            else:
                console.print(
                    "[yellow]No physical storage devices detected.[/yellow]\n"
                )

        else:
            console.print(
                f"[red]Storage unavailable:[/red] "
                f"{snapshot.storage.error or 'Unknown error'}"
            )

        # GPU
        if snapshot.gpu.available:
            gpu = snapshot.gpu

            add_hardware_section(
                console,
                "GPU",
                {
                    "Graphics Card": gpu.name or "Unavailable",
                    "Total VRAM": (
                        f"{gpu.memory_total_mb} MiB"
                        if gpu.memory_total_mb is not None
                        else "Unavailable"
                    ),
                    "Used VRAM": (
                        f"{gpu.memory_used_mb} MiB"
                        if gpu.memory_used_mb is not None
                        else "Unavailable"
                    ),
                    "Free VRAM": (
                        f"{gpu.memory_free_mb} MiB"
                        if gpu.memory_free_mb is not None
                        else "Unavailable"
                    ),
                    "Driver Version": gpu.driver_version or "Unavailable",
                    "Temperature": (
                        f"{gpu.temperature_c:.1f} °C"
                        if gpu.temperature_c is not None
                        else "Unavailable"
                    ),
                    "Utilization": (
                        f"{gpu.utilization_percent}%"
                        if gpu.utilization_percent is not None
                        else "Unavailable"
                    ),
                },

            )
        else:
            console.print(
                f"[red]GPU unavailable:[/red] {snapshot.gpu.error or 'Unknown error'}"
            )

    except Exception as exc:
        console.print(f"[bold red]Error:[/bold red] {exc}")
        raise typer.Exit(code=1)



if __name__ == "__main__":
    app()
