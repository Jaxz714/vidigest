"""Text-to-speech module using edge-tts."""

from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Any

import edge_tts
from rich.console import Console

console = Console()

# Default voices for common languages
DEFAULT_VOICES = {
    "zh": "zh-CN-YunxiNeural",
    "en": "en-US-GuyNeural",
    "ja": "ja-JP-KeitaNeural",
    "ko": "ko-KR-InJoonNeural",
}


async def generate_audio(
    text: str,
    output_path: Path,
    voice: str | None = None,
    language: str = "zh",
    rate: str = "+0%",
    config: dict[str, Any] | None = None,
) -> Path:
    """Generate speech audio from text using edge-tts.

    Args:
        text: The text to convert to speech.
        output_path: Where to save the audio file.
        voice: Edge TTS voice name. If None, uses default for language.
        language: Language code for default voice selection.
        rate: Speech rate adjustment (e.g. "+10%", "-5%").
        config: Optional configuration dict.

    Returns:
        Path to the generated audio file.
    """
    config = config or {}
    voice = voice or config.get("tts.voice") or DEFAULT_VOICES.get(language, "en-US-GuyNeural")

    console.print(f"[bold cyan]Generating voiceover[/] (voice: {voice})")

    communicate = edge_tts.Communicate(text, voice, rate=rate)
    await communicate.save(str(output_path))

    console.print(f"[green]Audio saved:[/] {output_path}")
    return output_path


async def list_voices(language: str | None = None) -> list[dict[str, str]]:
    """List available edge-tts voices, optionally filtered by language.

    Args:
        language: Optional language prefix to filter (e.g. 'zh', 'en').

    Returns:
        List of voice info dicts.
    """
    voices = await edge_tts.list_voices()
    if language:
        voices = [v for v in voices if v["Locale"].startswith(language)]
    return voices


def generate_audio_sync(
    text: str,
    output_path: Path,
    voice: str | None = None,
    language: str = "zh",
    rate: str = "+0%",
    config: dict[str, Any] | None = None,
) -> Path:
    """Synchronous wrapper for generate_audio."""
    return asyncio.run(
        generate_audio(text, output_path, voice, language, rate, config)
    )


def list_voices_sync(language: str | None = None) -> list[dict[str, str]]:
    """Synchronous wrapper for list_voices."""
    return asyncio.run(list_voices(language))
