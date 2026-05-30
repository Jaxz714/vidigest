"""FFmpeg-based video assembly module."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path
from typing import Any

from rich.console import Console

from vidigest.models import Orientation, SlideData, VideoScript

console = Console()


def assemble_video(
    script: VideoScript,
    slide_paths: list[Path],
    audio_path: Path,
    output_path: Path,
    orientation: Orientation = Orientation.HORIZONTAL,
    config: dict[str, Any] | None = None,
) -> Path:
    """Combine slides and audio into a final video using ffmpeg.

    Args:
        script: The video script (used for slide durations).
        slide_paths: Paths to slide images.
        audio_path: Path to the voiceover audio file.
        output_path: Where to save the final video.
        orientation: Video orientation.
        config: Optional configuration.

    Returns:
        Path to the final video file.
    """
    config = config or {}
    ffmpeg = config.get("ffmpeg_path", "ffmpeg")

    # Verify ffmpeg is available
    if not shutil.which(ffmpeg):
        raise RuntimeError(
            "ffmpeg not found. Install it with: brew install ffmpeg (macOS) "
            "or apt install ffmpeg (Linux)"
        )

    console.print("[bold cyan]Assembling video...[/]")

    # Get audio duration to distribute across slides
    audio_duration = _get_audio_duration(audio_path, ffmpeg)
    num_slides = len(slide_paths)
    if num_slides == 0:
        raise ValueError("No slides to assemble")

    # Distribute duration across slides
    slide_durations = _calculate_durations(script, num_slides, audio_duration)

    # Build the ffmpeg command
    width = orientation.width
    height = orientation.height

    # Create a temporary file list for ffmpeg concat
    output_path.parent.mkdir(parents=True, exist_ok=True)
    concat_file = output_path.parent / ".concat_list.txt"

    # Method: create individual video clips from each slide, then concat
    temp_clips: list[Path] = []
    for i, (slide_path, duration) in enumerate(zip(slide_paths, slide_durations)):
        clip_path = output_path.parent / f".clip_{i:02d}.mp4"
        temp_clips.append(clip_path)

        cmd = [
            ffmpeg, "-y",
            "-loop", "1",
            "-i", str(slide_path),
            "-c:v", "libx264",
            "-t", str(duration),
            "-pix_fmt", "yuv420p",
            "-vf", f"scale={width}:{height}:force_original_aspect_ratio=decrease,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
            "-r", "30",
            str(clip_path),
        ]
        _run_ffmpeg(cmd, ffmpeg)

    # Write concat file
    with open(concat_file, "w") as f:
        for clip in temp_clips:
            f.write(f"file '{clip.resolve()}'\n")

    # Concat clips + add audio
    video_no_audio = output_path.parent / ".video_no_audio.mp4"
    cmd_concat = [
        ffmpeg, "-y",
        "-f", "concat",
        "-safe", "0",
        "-i", str(concat_file),
        "-c:v", "libx264",
        "-pix_fmt", "yuv420p",
        str(video_no_audio),
    ]
    _run_ffmpeg(cmd_concat, ffmpeg)

    # Mux audio
    cmd_final = [
        ffmpeg, "-y",
        "-i", str(video_no_audio),
        "-i", str(audio_path),
        "-c:v", "copy",
        "-c:a", "aac",
        "-b:a", "192k",
        "-shortest",
        str(output_path),
    ]
    _run_ffmpeg(cmd_final, ffmpeg)

    # Cleanup temp files
    for clip in temp_clips:
        clip.unlink(missing_ok=True)
    concat_file.unlink(missing_ok=True)
    video_no_audio.unlink(missing_ok=True)

    size_mb = output_path.stat().st_size / (1024 * 1024)
    console.print(f"[green]Video saved:[/] {output_path} ({size_mb:.1f} MB)")
    return output_path


def _get_audio_duration(audio_path: Path, ffmpeg: str) -> float:
    """Get audio file duration in seconds using ffprobe."""
    ffprobe = ffmpeg.replace("ffmpeg", "ffprobe")
    cmd = [
        ffprobe,
        "-v", "quiet",
        "-print_format", "json",
        "-show_format",
        str(audio_path),
    ]
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode != 0:
        # Fallback: estimate from file size (rough)
        console.print("[yellow]Could not determine audio duration, using estimate[/]")
        return 45.0

    data = json.loads(result.stdout)
    return float(data.get("format", {}).get("duration", 45.0))


def _calculate_durations(
    script: VideoScript,
    num_slides: int,
    audio_duration: float,
) -> list[float]:
    """Calculate per-slide durations to match audio length."""
    # Use section durations from script if available
    durations: list[float] = []

    # Intro slide
    intro_dur = max(3.0, min(5.0, audio_duration * 0.1))
    durations.append(intro_dur)

    # Content slides
    remaining = audio_duration - intro_dur
    if script.outro:
        outro_dur = max(2.0, min(4.0, audio_duration * 0.08))
        remaining -= outro_dur

    content_slides = num_slides - (2 if script.outro else 1)
    if content_slides > 0:
        base_dur = remaining / content_slides
        for _ in range(content_slides):
            durations.append(max(3.0, base_dur))

    # Outro slide
    if script.outro and num_slides > len(durations):
        durations.append(max(2.0, min(4.0, audio_duration * 0.08)))

    # Ensure we have exactly num_slides durations
    while len(durations) < num_slides:
        durations.append(5.0)

    return durations[:num_slides]


def _run_ffmpeg(cmd: list[str], ffmpeg: str) -> None:
    """Run an ffmpeg command and check for errors."""
    result = subprocess.run(
        cmd,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        # Show last few lines of stderr for debugging
        stderr_lines = result.stderr.strip().split("\n")[-5:]
        console.print(f"[red]ffmpeg error:[/] {' '.join(stderr_lines)}")
        raise RuntimeError(f"ffmpeg failed with exit code {result.returncode}")
