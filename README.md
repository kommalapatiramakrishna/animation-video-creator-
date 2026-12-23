# Animation Video Creator

An open-source Python pipeline that turns any **title + narration script** into a complete, upload-ready vertical **9:16 (`1080×1920`, `30 FPS`)** animated short video—automatically generating:

1. **Animated MP4 video** → `downloaded_videos/`
2. **Matching poster-style thumbnail (`.jpg`)** → `thumbnails/`
3. **SEO & publishing pack (titles, viral hooks, captions, pinned comment, tags & hashtags)** → `seo_metadata/`

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)

---

## Tech Stack & Technologies Used

| Technology | Purpose |
| --- | --- |
| **Python 3.10+** | Core CLI automation, orchestration, and pipeline logic |
| **NumPy (`numpy`)** | Procedural audio synthesis (ambient pads, sub-bass drops), RMS voice ducking envelopes, and smooth banding-free gradients |
| **Pillow (`PIL`)** | Frame-by-frame 2D/3D-inspired animation rendering, glowing lighting effects, outlined captions, and poster thumbnail generation |
| **Edge TTS (`edge-tts`)** | Natural neural text-to-speech voiceover generation with **word-level timestamps (`WordBoundary`)** for exact caption sync |
| **FFmpeg (`imageio-ffmpeg`)** | Direct raw `RGB24` frame streaming + stereo WAV muxing into universally compatible **H.264 (`yuv420p`) + AAC (`192 kbps`, `44.1 kHz`)** MP4 files with `+faststart` |

---

## Key Features

- **One-Command Automation**: Generates the video, thumbnail, and SEO text pack together.
- **Word-Synced Captions**: Punchy bold outlined subtitles aligned directly to neural TTS word boundaries.
- **Procedural Sound Design & Smart Ducking**: Synthesizes an ambient pad and opening bass drop, automatically lowering background audio while the narrator speaks.
- **Customizable Brand & Themes**: Pass any `--brand` name and pick from built-in color themes (`ocean`, `jungle`, `cosmos`, `sunset`).
- **Zero Temp Frame Clutter**: Streams raw frames straight into FFmpeg via `stdin` pipe without saving hundreds of temporary PNG files.

---

## Quick Start

```bash
# 1. Clone the repository
git clone https://github.com/kommalapatiramakrishna/animation-video-creator-.git
cd animation-video-creator-

# 2. Install dependencies
pip install -r requirements.txt

# 3. Generate a complete Short + Thumbnail + SEO Pack
python src/generate_short.py \
  --title "How Bees Make Honey" \
  --script "Did you know bees visit two million flowers just to make one pound of honey? Follow for more amazing science shorts!" \
  --theme ocean \
  --brand "ANIMATION STUDIO"
```

### CLI Options

| Flag | Required | Default | Description |
| --- | --- | --- | --- |
| `--title` | Yes | — | Short headline displayed in the hook & thumbnail |
| `--script` | Yes | — | Narration script converted to speech & synced captions |
| `--brand` | No | `ANIMATION STUDIO` | Custom top badge / brand text |
| `--theme` | No | `ocean` | Color theme: `ocean`, `jungle`, `cosmos`, `sunset` |
| `--voice` | No | `en-US-ChristopherNeural` | Any `edge-tts` neural voice |
| `--rate` | No | `+2%` | Speech speed adjustment (e.g. `+0%`, `+6%`, `-4%`) |
| `--pitch` | No | `-5Hz` | Speech pitch adjustment |
| `--slug` | No | Auto from title | Custom output filename slug |

---

## Project Structure

```text
├── src/
│   └── generate_short.py     # Main CLI generator (Video + Thumbnail + SEO)
├── downloaded_videos/        # Generated MP4 outputs (gitignored locally)
├── thumbnails/               # Generated JPG thumbnails (gitignored locally)
├── seo_metadata/             # Generated SEO packs (gitignored locally)
├── reference/                # Local style reference videos (gitignored)
├── docs/
│   └── TECHNICAL_README.md   # Deep-dive technical architecture & pipeline guide
├── requirements.txt
├── .gitignore
└── LICENSE                   # MIT Open Source License
```

---

## License

MIT License — free for anyone to use, modify, and share. See [LICENSE](LICENSE).
