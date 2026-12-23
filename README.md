# Animation Video Creator

An open-source **Animation Video Creator** that lets **anyone** generate animated videos in **any aspect ratio (`9:16`, `16:9`, `1:1`, `4:5`, `4:3`)** along with **exact matching-size poster thumbnails** and ready-to-paste SEO packs—either **directly in the browser (no install)** or **via the Python CLI** with neural voiceover narration and H.264 `.mp4` export.

![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)
![Python 3.10+](https://img.shields.io/badge/Python-3.10%2B-blue.svg)
![Open Source](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)

---

## Use It Directly in Your Browser (Open Link)

Once GitHub Pages is enabled in repository **Settings → Pages → Branch: `main` / Folder: `/docs`**, anyone can open and use the tool with zero installation:

**Live Web App:** `https://kommalapatiramakrishna.github.io/animation-video-creator-/`

The web app lets users:
- Customize **Title/Hook**, **Narration Script**, **Brand Badge**, **Color Theme**, and **Duration**
- Preview animated 9:16 visuals with built-in Web Audio synth music
- Download **Video (`.webm`)**, **Clean Thumbnail (`.png`)**, and **SEO Pack (`.txt`)** with one click

---

## Tech Stack & Technologies Used

| Technology | Where Used | Purpose |
| --- | --- | --- |
| **Python 3.10+** | CLI Pipeline | Core automation, orchestration, and asset generation |
| **NumPy (`numpy`)** | CLI Pipeline | Procedural audio synthesis (ambient pads, sub-bass drops), RMS voice ducking, and smooth gradients |
| **Pillow (`PIL`)** | CLI Pipeline | Frame-by-frame motion graphics, glowing lighting, outlined captions, and JPG poster thumbnails |
| **Edge TTS (`edge-tts`)** | CLI Pipeline | Natural neural text-to-speech voiceover with **word-level timestamps (`WordBoundary`)** for exact caption sync |
| **FFmpeg (`imageio-ffmpeg`)** | CLI Pipeline | Encodes piped raw `RGB24` frames + stereo `44.1 kHz` WAV into **H.264 (`yuv420p`) + AAC (`192 kbps`)** MP4 with `+faststart` |
| **HTML5 Canvas + Web Audio + MediaRecorder** | Web App (`docs/index.html`) | Zero-install browser rendering, audio synthesis, and one-click `.webm` / `.png` / `.txt` downloads |

---

## Python CLI Quick Start (Neural Voiceover + MP4)

```bash
# 1. Clone the repository
git clone https://github.com/kommalapatiramakrishna/animation-video-creator-.git
cd animation-video-creator-

# 2. Install dependencies
pip install -r requirements.txt

# 3a. AUTO mode: pass ONLY a topic/prompt (auto-generates title, script & theme!)
python src/generate_short.py --topic "How Black Holes Work" --ratio 9:16

# 3b. CUSTOM mode: pass your own title & script (supports 9:16, 16:9, 1:1, 4:5, 4:3)
python src/generate_short.py \
  --title "How Bees Make Honey" \
  --script "Did you know bees visit two million flowers just to make one pound of honey? Follow for more amazing science shorts!" \
  --ratio 16:9 \
  --theme ocean \
  --brand "ANIMATION STUDIO"
```

### Supported Aspect Ratios (Video & Thumbnail Always Match)

| Ratio | Resolution | Best For |
| --- | --- | --- |
| `9:16` | `1080×1920` | YouTube Shorts, Instagram Reels, TikTok |
| `16:9` | `1920×1080` | YouTube Videos, Presentations, Web |
| `1:1` | `1080×1080` | Square Social Posts |
| `4:5` | `1080×1350` | Instagram Portrait Feed |
| `4:3` | `1440×1080` | Classic Landscape & Slides |

### CLI Options

| Flag | Required | Default | Description |
| --- | --- | --- | --- |
| `--topic` | No* | — | Topic or prompt to **auto-generate** title, script, and theme |
| `--title` | No* | Auto | Video headline displayed in the hook & thumbnail |
| `--script` | No* | Auto | Narration script (optional when `--topic` is given) |
| `--ratio` | No | `9:16` | Aspect ratio: `9:16`, `16:9`, `1:1`, `4:5`, `4:3` |
| `--brand` | No | `ANIMATION STUDIO` | Custom top badge / brand text |
| `--theme` | No | `ocean` | Color theme: `ocean`, `jungle`, `cosmos`, `sunset` |
| `--voice` | No | `en-US-ChristopherNeural` | Any `edge-tts` neural voice |
| `--rate` | No | `+2%` | Speech speed (e.g. `+0%`, `+6%`, `-4%`) |
| `--pitch` | No | `-5Hz` | Speech pitch adjustment |
| `--slug` | No | Auto from title | Custom output filename slug |

### Automated Output Folders

Every CLI run creates 3 matching files:
- `downloaded_videos/<slug>.mp4` — vertical `1080×1920`, `30 FPS` H.264 + AAC video
- `thumbnails/<slug>_thumbnail.jpg` — clean, zero-caption poster thumbnail
- `seo_metadata/<slug>_seo.txt` — high-CTR titles, hooks, description, pinned comment, SEO tags & hashtags

---

## Project Structure

```text
├── src/
│   └── generate_short.py     # Python CLI generator (MP4 + Thumbnail + SEO)
├── docs/
│   ├── index.html            # Browser-based open web app (GitHub Pages ready)
│   └── TECHNICAL_README.md   # Deep-dive technical architecture & pipeline guide
├── downloaded_videos/        # Generated local MP4 outputs (gitignored)
├── thumbnails/               # Generated local thumbnails (gitignored)
├── seo_metadata/             # Generated local SEO packs (gitignored)
├── reference/                # Local style reference videos (gitignored)
├── CONTRIBUTING.md
├── requirements.txt
├── .gitignore
└── LICENSE                   # MIT Open Source License
```

---

## Troubleshooting

- **`edge-tts` fails with connection error**: The neural voiceover requires internet access to reach the TTS service.
- **No sound in browser export**: Click **Play Preview** or **Record** in Chrome/Edge (required by browser autoplay policy) and ensure **Sound On** is selected.
- **Missing Python packages**: Re-run `pip install -r requirements.txt` inside your active Python environment.

---

## Contributing & License

Contributions are welcome—see [CONTRIBUTING.md](CONTRIBUTING.md).
Released under the [MIT License](LICENSE) — free for anyone to use, modify, and share.
