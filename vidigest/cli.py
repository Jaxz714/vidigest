"""CLI interface for vidigest using Click."""

from __future__ import annotations

import sys
from pathlib import Path

import click
from rich.console import Console
from rich.table import Table

from vidigest import __version__
from vidigest.models import Orientation

console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="vidigest")
def cli() -> None:
    """Vidigest — Topic-to-video digest agent.

    Research any topic, auto-generate a script, and produce a short-form
    video with voiceover in minutes.
    """


@cli.command()
@click.argument("topic", required=False)
@click.option("--file", "script_file", type=click.Path(exists=True), help="Use an existing script file instead of researching.")
@click.option("--vertical", "orientation_v", is_flag=True, help="Generate 9:16 vertical video (Douyin/TikTok/XHS).")
@click.option("--horizontal", "orientation_h", is_flag=True, help="Generate 16:9 horizontal video (YouTube/Bilibili). Default.")
@click.option("--duration", type=int, default=45, help="Target video duration in seconds.")
@click.option("--language", type=click.Choice(["zh", "en"]), default="zh", help="Script language.")
@click.option("--output", "output_dir", type=click.Path(), help="Output directory.")
@click.option("--config", "config_path", type=click.Path(exists=True), help="Path to config YAML file.")
@click.option("--voice", type=str, help="TTS voice name override.")
def create(
    topic: str | None,
    script_file: str | None,
    orientation_v: bool,
    orientation_h: bool,
    duration: int,
    language: str,
    output_dir: str | None,
    config_path: str | None,
    voice: str | None,
) -> None:
    """Create a video digest from a topic or script file.

    Examples:

        vidigest create "AI最新进展"

        vidigest create "AI最新进展" --vertical

        vidigest create --file my_script.md --duration 60
    """
    if not topic and not script_file:
        console.print("[red]Error:[/] Please provide a TOPIC or --file argument.")
        sys.exit(1)

    # Determine orientation
    if orientation_v:
        orientation = Orientation.VERTICAL
    else:
        orientation = Orientation.HORIZONTAL

    from vidigest.pipeline import run_pipeline_sync

    result = run_pipeline_sync(
        topic=topic,
        script_file=script_file,
        orientation=orientation,
        duration=duration,
        language=language,
        output_dir=Path(output_dir) if output_dir else None,
        config_path=Path(config_path) if config_path else None,
        voice=voice,
    )

    console.print(f"\n[bold green]Done![/] Your video is at: [cyan]{result.video_path}[/]")


@cli.command()
@click.option("--language", type=str, default=None, help="Filter voices by language prefix (e.g. 'zh', 'en').")
def voices(language: str | None) -> None:
    """List available TTS voices.

    Examples:

        vidigest voices

        vidigest voices --language zh
    """
    from vidigest.tts import list_voices_sync

    voice_list = list_voices_sync(language)

    if not voice_list:
        console.print("[yellow]No voices found.[/]")
        return

    table = Table(title=f"Available TTS Voices ({len(voice_list)})")
    table.add_column("Name", style="cyan")
    table.add_column("Locale", style="green")
    table.add_column("Gender", style="magenta")

    for v in voice_list:
        table.add_row(
            v.get("ShortName", ""),
            v.get("Locale", ""),
            v.get("Gender", ""),
        )

    console.print(table)


def main() -> None:
    """Entry point for the CLI."""
    cli()


if __name__ == "__main__":
    main()
