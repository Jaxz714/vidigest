"""Data models for vidigest pipeline."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from pathlib import Path


class Orientation(Enum):
    """Video orientation presets."""

    VERTICAL = "vertical"    # 9:16  (Douyin / TikTok / XHS)
    HORIZONTAL = "horizontal"  # 16:9 (YouTube / Bilibili)

    @property
    def width(self) -> int:
        return 1080 if self is Orientation.VERTICAL else 1920

    @property
    def height(self) -> int:
        return 1920 if self is Orientation.VERTICAL else 1080

    @property
    def ratio(self) -> str:
        return "9:16" if self is Orientation.VERTICAL else "16:9"


@dataclass
class ResearchResult:
    """A single piece of research data."""

    source: str
    title: str
    summary: str
    url: str = ""
    relevance: float = 0.0


@dataclass
class SlideData:
    """Data for a single slide in the video."""

    headline: str
    bullets: list[str] = field(default_factory=list)
    background_colors: tuple[str, str] = ("#1a1a2e", "#16213e")
    duration: float = 5.0  # seconds


@dataclass
class ScriptSection:
    """A section of the video script."""

    title: str
    narration: str
    slide: SlideData


@dataclass
class VideoScript:
    """Complete video script with sections."""

    title: str
    intro: str
    sections: list[ScriptSection] = field(default_factory=list)
    outro: str = ""
    total_duration: float = 0.0

    @property
    def full_narration(self) -> str:
        """Full narration text for TTS."""
        parts = [self.intro]
        for section in self.sections:
            parts.append(section.narration)
        if self.outro:
            parts.append(self.outro)
        return "\n\n".join(parts)


@dataclass
class PipelineResult:
    """Final result of the vidigest pipeline."""

    topic: str
    script: VideoScript
    audio_path: Path
    slide_paths: list[Path]
    video_path: Path
    orientation: Orientation
