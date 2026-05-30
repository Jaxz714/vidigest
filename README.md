# Vidigest

Topic-to-video digest agent — research any topic, auto-generate script, produce short-form video with voiceover.

## Features

- **Multi-source research**: Web search, RSS feeds, GitHub trending
- **AI script generation**: Claude writes engaging 30-60 second video scripts
- **Text-to-speech**: Free voiceover via edge-tts (no API key needed)
- **Visual slides**: Clean, modern slides with gradient backgrounds via Pillow
- **Video assembly**: FFmpeg combines slides + audio into MP4
- **Multi-format**: Vertical (9:16) for Douyin/TikTok/XHS, horizontal (16:9) for YouTube/Bilibili

## Install

```bash
pip install -e .
```

### Prerequisites

- Python 3.10+
- ffmpeg (`brew install ffmpeg` or `apt install ffmpeg`)
- Anthropic API key (`export ANTHROPIC_API_KEY=sk-...`)

## Usage

```bash
# Research topic + generate video (Chinese by default)
vidigest create "AI最新进展"

# Vertical video for Douyin/TikTok
vidigest create "AI最新进展" --vertical

# Horizontal video for YouTube/Bilibili
vidigest create "AI最新进展" --horizontal

# Use existing script file (skip research)
vidigest create --file my_script.md

# Target 60 seconds
vidigest create "AI最新进展" --duration 60

# English language
vidigest create "Latest AI breakthroughs" --language en

# List available TTS voices
vidigest voices

# List Chinese voices
vidigest voices --language zh
```

## Pipeline

1. **Research**: Gathers 5-10 key points from web search + RSS feeds + GitHub
2. **Script**: Claude writes a concise, engaging video script with sections
3. **Slides**: Pillow generates 5-10 slide images with text overlays
4. **Audio**: edge-tts converts script to speech (free, no API key)
5. **Video**: FFmpeg combines slides + audio into MP4

## Configuration

Edit `config/default.yaml` or pass `--config` to customize:

```yaml
claude_model: "claude-sonnet-4-20250514"
tts:
  voice: null        # Uses language default
  rate: "+0%"
visualizer:
  font_path: null    # Auto-detect
ffmpeg_path: "ffmpeg"
```

## License

MIT - Copyright (c) 2026 Jaxz714
