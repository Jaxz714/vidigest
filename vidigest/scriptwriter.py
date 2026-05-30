"""AI-powered video script generation using Claude."""

from __future__ import annotations

import json
from typing import Any

from anthropic import Anthropic
from rich.console import Console

from vidigest.models import ResearchResult, ScriptSection, SlideData, VideoScript

console = Console()

SCRIPT_SYSTEM_PROMPT = """You are an expert short-form video scriptwriter. You create engaging,
concise scripts for digest-style videos (30-60 seconds). Your scripts are:
- Information-dense but easy to follow
- Written in a conversational, engaging tone
- Structured with clear sections (intro, 3-5 key points, outro)
- Each section has a headline suitable for a slide and narration text

Output MUST be valid JSON matching this schema:
{
  "title": "Video title",
  "intro": "Opening narration text",
  "sections": [
    {
      "title": "Section headline (for slide)",
      "narration": "What the narrator says during this section",
      "bullets": ["Key point 1", "Key point 2"]
    }
  ],
  "outro": "Closing narration text"
}"""


def generate_script(
    topic: str,
    research: list[ResearchResult],
    target_duration: int = 45,
    language: str = "zh",
    config: dict[str, Any] | None = None,
) -> VideoScript:
    """Generate a video script using Claude based on research results."""
    config = config or {}
    console.print(f"[bold cyan]Generating script for:[/] {topic}")

    # Build research summary for the prompt
    research_text = "\n".join(
        f"- [{r.source}] {r.title}: {r.summary}" for r in research[:8]
    )

    lang_instruction = "Write the script in Chinese (Simplified)." if language == "zh" else "Write the script in English."

    prompt = f"""Topic: {topic}

Target duration: {target_duration} seconds
Language: {lang_instruction}

Research findings:
{research_text}

Create a short-form video script with 5-7 sections (including intro and outro).
Each section should be about {target_duration // 6}-{target_duration // 5} seconds of narration.
Keep narration concise — about 3-4 sentences per section.
Include 2-3 bullet points per section for the visual slides.

Return ONLY the JSON, no markdown fences."""

    client = Anthropic()
    model = config.get("claude_model", "claude-sonnet-4-20250514")

    message = client.messages.create(
        model=model,
        max_tokens=2000,
        system=SCRIPT_SYSTEM_PROMPT,
        messages=[{"role": "user", "content": prompt}],
    )

    raw_text = message.content[0].text.strip()
    # Strip markdown fences if present
    if raw_text.startswith("```"):
        raw_text = raw_text.split("\n", 1)[1]
        if raw_text.endswith("```"):
            raw_text = raw_text[:-3]

    data = json.loads(raw_text)
    return _parse_script(data, target_duration)


def generate_script_from_file(file_path: str) -> VideoScript:
    """Generate a script from an existing markdown file."""
    console.print(f"[bold cyan]Loading script from:[/] {file_path}")

    with open(file_path) as f:
        content = f.read()

    # Simple markdown parser — expects # for titles, - for bullets, plain text for narration
    sections: list[ScriptSection] = []
    title = "Video Digest"
    intro = ""
    outro = ""
    current_section_title = ""
    current_narration_lines: list[str] = []
    current_bullets: list[str] = []
    state = "title"  # title, intro, section, outro

    for line in content.split("\n"):
        stripped = line.strip()

        if stripped.startswith("# ") and state == "title":
            title = stripped[2:]
            state = "intro"
            continue

        if stripped.lower().startswith("## intro"):
            state = "intro"
            continue
        if stripped.lower().startswith("## outro"):
            # Save previous section
            if current_section_title:
                sections.append(ScriptSection(
                    title=current_section_title,
                    narration=" ".join(current_narration_lines),
                    slide=SlideData(headline=current_section_title, bullets=current_bullets),
                ))
            state = "outro"
            continue

        if stripped.startswith("## "):
            # Save previous section
            if current_section_title and state == "section":
                sections.append(ScriptSection(
                    title=current_section_title,
                    narration=" ".join(current_narration_lines),
                    slide=SlideData(headline=current_section_title, bullets=current_bullets),
                ))
            current_section_title = stripped[3:]
            current_narration_lines = []
            current_bullets = []
            state = "section"
            continue

        if stripped.startswith("- ") or stripped.startswith("* "):
            current_bullets.append(stripped[2:])
        elif stripped:
            if state == "intro":
                intro += stripped + " "
            elif state == "outro":
                outro += stripped + " "
            elif state == "section":
                current_narration_lines.append(stripped)

    # Save last section
    if current_section_title and state == "section":
        sections.append(ScriptSection(
            title=current_section_title,
            narration=" ".join(current_narration_lines),
            slide=SlideData(headline=current_section_title, bullets=current_bullets),
        ))

    return VideoScript(
        title=title,
        intro=intro.strip(),
        sections=sections,
        outro=outro.strip(),
        total_duration=len(sections) * 8,
    )


def _parse_script(data: dict, target_duration: int) -> VideoScript:
    """Parse JSON response into VideoScript."""
    sections = []
    for i, sec in enumerate(data.get("sections", [])):
        bullets = sec.get("bullets", [])
        # Assign gradient colors per section
        color_pairs = [
            ("#1a1a2e", "#16213e"),
            ("#0f3460", "#533483"),
            ("#2d132c", "#801336"),
            ("#1b262c", "#0f4c75"),
            ("#2b2e4a", "#e84545"),
            ("#020024", "#090979"),
        ]
        colors = color_pairs[i % len(color_pairs)]

        section = ScriptSection(
            title=sec.get("title", f"Section {i + 1}"),
            narration=sec.get("narration", ""),
            slide=SlideData(
                headline=sec.get("title", f"Section {i + 1}"),
                bullets=bullets,
                background_colors=colors,
                duration=target_duration / max(len(data.get("sections", [])), 1),
            ),
        )
        sections.append(section)

    return VideoScript(
        title=data.get("title", "Video Digest"),
        intro=data.get("intro", ""),
        sections=sections,
        outro=data.get("outro", ""),
        total_duration=target_duration,
    )
