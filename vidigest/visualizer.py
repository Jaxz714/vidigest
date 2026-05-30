"""Slide/image generation with Pillow for video visuals."""

from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont
from rich.console import Console

from vidigest.models import Orientation, SlideData, VideoScript

console = Console()

# Fallback font paths by platform
_FONT_SEARCH_PATHS = [
    "/System/Library/Fonts/PingFang.ttc",         # macOS Chinese
    "/System/Library/Fonts/STHeiti Medium.ttc",    # macOS Chinese fallback
    "/System/Library/Fonts/Helvetica.ttc",          # macOS Latin
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",  # Linux
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",        # Linux CJK
    "C:/Windows/Fonts/msyh.ttc",                    # Windows Chinese
    "C:/Windows/Fonts/arial.ttf",                    # Windows Latin
]


def generate_slides(
    script: VideoScript,
    output_dir: Path,
    orientation: Orientation = Orientation.HORIZONTAL,
    config: dict[str, Any] | None = None,
) -> list[Path]:
    """Generate slide images for the video script.

    Args:
        script: The video script with sections.
        output_dir: Directory to save slide images.
        orientation: Video orientation (vertical/horizontal).
        config: Optional configuration.

    Returns:
        List of paths to generated slide images.
    """
    config = config or {}
    output_dir.mkdir(parents=True, exist_ok=True)
    width = orientation.width
    height = orientation.height

    # Load font
    font_large = _load_font(config, int(height * 0.06))
    font_medium = _load_font(config, int(height * 0.04))
    font_small = _load_font(config, int(height * 0.03))

    slide_paths: list[Path] = []

    # Intro slide
    intro_path = _create_title_slide(
        output_dir / "slide_00_intro.png",
        script.title,
        width, height,
        font_large, font_medium,
    )
    slide_paths.append(intro_path)

    # Content slides
    for i, section in enumerate(script.sections):
        path = output_dir / f"slide_{i + 1:02d}_{_slugify(section.title)}.png"
        colors = section.slide.background_colors
        slide = _create_content_slide(
            path,
            section.slide,
            width, height,
            font_large, font_medium, font_small,
            colors,
        )
        slide_paths.append(slide)

    # Outro slide
    if script.outro:
        outro_path = _create_title_slide(
            output_dir / f"slide_{len(script.sections) + 1:02d}_outro.png",
            "Thank You",
            width, height,
            font_large, font_medium,
            subtitle="vidigest",
        )
        slide_paths.append(outro_path)

    console.print(f"[green]Generated {len(slide_paths)} slides[/]")
    return slide_paths


def _create_title_slide(
    path: Path,
    title: str,
    width: int,
    height: int,
    font_large: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    font_medium: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    subtitle: str = "",
) -> Path:
    """Create a title/intro/outro slide."""
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    # Gradient background
    _draw_gradient(draw, width, height, "#0f0c29", "#302b63", "#24243e")

    # Title text — wrap if needed
    title_lines = _wrap_text(title, font_large, int(width * 0.85))
    y_offset = height // 3
    for line in title_lines:
        bbox = draw.textbbox((0, 0), line, font=font_large)
        text_w = bbox[2] - bbox[0]
        x = (width - text_w) // 2
        # Shadow
        draw.text((x + 2, y_offset + 2), line, fill="#000000", font=font_large)
        draw.text((x, y_offset), line, fill="#ffffff", font=font_large)
        y_offset += (bbox[3] - bbox[1]) + 10

    # Subtitle
    if subtitle:
        bbox = draw.textbbox((0, 0), subtitle, font=font_medium)
        text_w = bbox[2] - bbox[0]
        x = (width - text_w) // 2
        draw.text((x, y_offset + 30), subtitle, fill="#aaaaaa", font=font_medium)

    # Decorative line
    line_y = height // 3 - 20
    line_w = int(width * 0.3)
    draw.rectangle(
        [(width // 2 - line_w // 2, line_y), (width // 2 + line_w // 2, line_y + 4)],
        fill="#6c63ff",
    )

    img.save(str(path), quality=95)
    return path


def _create_content_slide(
    path: Path,
    slide: SlideData,
    width: int,
    height: int,
    font_large: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    font_medium: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    font_small: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    colors: tuple[str, str],
) -> Path:
    """Create a content slide with headline and bullets."""
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)

    # Gradient background
    _draw_gradient(draw, width, height, colors[0], colors[1])

    padding = int(width * 0.08)
    y = int(height * 0.15)

    # Accent bar
    draw.rectangle(
        [(padding, y - 5), (padding + 6, y + int(height * 0.08))],
        fill="#6c63ff",
    )

    # Headline
    headline_lines = _wrap_text(slide.headline, font_large, int(width * 0.8))
    for line in headline_lines:
        bbox = draw.textbbox((0, 0), line, font=font_large)
        draw.text((padding + 20, y), line, fill="#ffffff", font=font_large)
        y += (bbox[3] - bbox[1]) + 15

    y += 30

    # Bullets
    for bullet in slide.bullets[:5]:
        bullet_lines = _wrap_text(bullet, font_medium, int(width * 0.75))
        # Bullet dot
        draw.ellipse(
            [(padding + 20, y + 8), (padding + 30, y + 18)],
            fill="#6c63ff",
        )
        for j, line in enumerate(bullet_lines):
            draw.text((padding + 45, y), line, fill="#e0e0e0", font=font_medium)
            bbox = draw.textbbox((0, 0), line, font=font_medium)
            y += (bbox[3] - bbox[1]) + 8
        y += 15

    # Bottom decoration
    draw.rectangle(
        [(0, height - 6), (width, height)],
        fill="#6c63ff",
    )

    img.save(str(path), quality=95)
    return path


def _draw_gradient(
    draw: ImageDraw.ImageDraw,
    width: int,
    height: int,
    *colors: str,
) -> None:
    """Draw a vertical gradient background."""
    if len(colors) < 2:
        colors = (colors[0], colors[0])

    rgb_colors = [_hex_to_rgb(c) for c in colors]
    segments = len(rgb_colors) - 1
    segment_height = height / segments

    for y in range(height):
        seg = min(int(y / segment_height), segments - 1)
        local_y = y - seg * segment_height
        t = local_y / segment_height

        r = int(rgb_colors[seg][0] + (rgb_colors[seg + 1][0] - rgb_colors[seg][0]) * t)
        g = int(rgb_colors[seg][1] + (rgb_colors[seg + 1][1] - rgb_colors[seg][1]) * t)
        b = int(rgb_colors[seg][2] + (rgb_colors[seg + 1][2] - rgb_colors[seg][2]) * t)

        draw.line([(0, y), (width, y)], fill=(r, g, b))


def _hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    """Convert hex color string to RGB tuple."""
    hex_color = hex_color.lstrip("#")
    return tuple(int(hex_color[i:i + 2], 16) for i in (0, 2, 4))  # type: ignore[return-value]


def _wrap_text(
    text: str,
    font: ImageFont.FreeTypeFont | ImageFont.ImageFont,
    max_width: int,
) -> list[str]:
    """Wrap text to fit within max_width pixels."""
    words = text.split()
    lines: list[str] = []
    current = ""

    # Create a temporary image for measuring text
    tmp_img = Image.new("RGB", (1, 1))
    tmp_draw = ImageDraw.Draw(tmp_img)

    for word in words:
        test = f"{current} {word}".strip()
        bbox = tmp_draw.textbbox((0, 0), test, font=font)
        if bbox[2] - bbox[0] <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)

    return lines or [text]


def _load_font(
    config: dict[str, Any],
    size: int,
) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    """Load a font, trying configured path then system defaults."""
    font_path = config.get("visualizer.font_path")
    if font_path and Path(font_path).exists():
        return ImageFont.truetype(font_path, size)

    for path in _FONT_SEARCH_PATHS:
        if Path(path).exists():
            try:
                return ImageFont.truetype(path, size)
            except Exception:
                continue

    # Ultimate fallback
    try:
        return ImageFont.truetype("DejaVuSans-Bold.ttf", size)
    except Exception:
        return ImageFont.load_default()


def _slugify(text: str) -> str:
    """Create a filesystem-safe slug from text."""
    import re
    # Keep Chinese characters and alphanumeric
    slug = re.sub(r"[^\w一-鿿]", "_", text)
    return slug[:30].strip("_").lower()
