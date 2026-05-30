"""Main orchestration pipeline for vidigest."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

from rich.console import Console
from rich.panel import Panel

from vidigest.assembler import assemble_video
from vidigest.config import load_config
from vidigest.models import Orientation, PipelineResult, VideoScript
from vidigest.researcher import research_topic
from vidigest.scriptwriter import generate_script, generate_script_from_file
from vidigest.tts import generate_audio
from vidigest.visualizer import generate_slides

console = Console()


async def run_pipeline(
    topic: str | None = None,
    script_file: str | None = None,
    orientation: Orientation = Orientation.HORIZONTAL,
    duration: int = 45,
    language: str = "zh",
    output_dir: Path | None = None,
    config_path: Path | None = None,
    voice: str | None = None,
) -> PipelineResult:
    """Run the full vidigest pipeline.

    Steps:
    1. Research the topic (or load script from file)
    2. Generate a video script using Claude
    3. Generate slide images using Pillow
    4. Generate voiceover audio using edge-tts
    5. Assemble everything into a video using ffmpeg

    Args:
        topic: The topic to research and create a video about.
        script_file: Path to an existing script file (skips research + AI generation).
        orientation: Video orientation (vertical 9:16 or horizontal 16:9).
        duration: Target video duration in seconds.
        language: Language code ('zh' or 'en').
        output_dir: Output directory. Defaults to ./output/<topic_slug>.
        config_path: Optional path to config YAML file.
        voice: Optional TTS voice override.

    Returns:
        PipelineResult with all generated artifacts.
    """
    config = load_config(config_path)

    # Setup output directory
    if output_dir is None:
        slug = _slugify(topic or "video")
        output_dir = Path("output") / slug
    output_dir.mkdir(parents=True, exist_ok=True)

    console.print(Panel.fit(
        f"[bold]Vidigest Pipeline[/]\n"
        f"Topic: {topic or script_file}\n"
        f"Orientation: {orientation.ratio} ({orientation.width}x{orientation.height})\n"
        f"Duration: ~{duration}s | Language: {language}",
        border_style="cyan",
    ))

    # Step 1 & 2: Research + Script
    if script_file:
        script = generate_script_from_file(script_file)
    else:
        if not topic:
            raise ValueError("Either topic or script_file must be provided")
        research = await research_topic(topic, config)
        script = generate_script(topic, research, duration, language, config)

    console.print(f"\n[bold]Script:[/] {script.title}")
    console.print(f"  Sections: {len(script.sections)}")
    console.print(f"  Intro: {script.intro[:80]}...")

    # Step 3: Generate slides
    slide_paths = generate_slides(
        script,
        output_dir / "slides",
        orientation,
        config,
    )

    # Step 4: Generate audio
    audio_path = output_dir / "voiceover.mp3"
    await generate_audio(
        script.full_narration,
        audio_path,
        voice=voice,
        language=language,
        config=config,
    )

    # Step 5: Assemble video
    video_path = output_dir / f"vidigest_{_slugify(script.title)}.mp4"
    assemble_video(
        script,
        slide_paths,
        audio_path,
        video_path,
        orientation,
        config,
    )

    result = PipelineResult(
        topic=topic or script.title,
        script=script,
        audio_path=audio_path,
        slide_paths=slide_paths,
        video_path=video_path,
        orientation=orientation,
    )

    console.print(Panel.fit(
        f"[bold green]Pipeline Complete![/]\n"
        f"Video: {video_path}\n"
        f"Slides: {len(slide_paths)} images\n"
        f"Audio: {audio_path}",
        border_style="green",
    ))

    return result


def run_pipeline_sync(
    topic: str | None = None,
    script_file: str | None = None,
    orientation: Orientation = Orientation.HORIZONTAL,
    duration: int = 45,
    language: str = "zh",
    output_dir: Path | None = None,
    config_path: Path | None = None,
    voice: str | None = None,
) -> PipelineResult:
    """Synchronous wrapper for run_pipeline."""
    return asyncio.run(
        run_pipeline(
            topic=topic,
            script_file=script_file,
            orientation=orientation,
            duration=duration,
            language=language,
            output_dir=output_dir,
            config_path=config_path,
            voice=voice,
        )
    )


def _slugify(text: str) -> str:
    """Create a filesystem-safe slug from text."""
    import re
    slug = re.sub(r"[^\w一-鿿]", "_", text)
    return slug[:40].strip("_").lower() or "video"
