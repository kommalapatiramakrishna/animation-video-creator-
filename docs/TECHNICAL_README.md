# Animation Video Creator — Technical Architecture Guide

This document explains the **technical components**, **how the automated video pipeline works**, and the **use case of each stage** in this open-source project.

---

## 1. Tech Stack Overview

| Component | Role / Use Case |
| --- | --- |
| **Python 3.10+** | Orchestrates TTS, audio mixing, frame rendering, FFmpeg encoding, thumbnail design, and SEO generation |
| **NumPy (`numpy`)** | Vectorized math for procedural sound synthesis (ambient pads, sub-bass drops), RMS ducking envelopes, and smooth banding-free gradients |
| **Pillow (`pillow`)** | Frame-by-frame motion graphics rendering, volumetric ray overlays, particle systems, outlined captions, and JPG poster thumbnails |
| **Edge TTS (`edge-tts`)** | Neural text-to-speech voiceover generation plus **word-level timestamps (`WordBoundary`)** for exact caption synchronization |
| **FFmpeg (`imageio-ffmpeg`)** | Encodes piped raw `RGB24` frames + stereo `44.1 kHz` WAV into **H.264 (`libx264`, `yuv420p`) + AAC (`192 kbps`)** MP4 with `+faststart` |

---

## 2. How the Pipeline Works

```mermaid
flowchart LR
    A["1. CLI Input (Title, Script, Theme, Brand)"] --> B["2. Neural TTS + Word Timings (edge-tts)"]
    B --> C["3. Audio Mix & Smart Ducking (NumPy)"]
    B --> D["4. Word-Synced Caption Chunks"]
    A --> E["5. Procedural Frame Renderer (Pillow, 30 FPS)"]
    D --> E
    C --> F["6. H.264 / AAC Pipe Encoder (FFmpeg)"]
    E --> F
    F --> G["downloaded_videos/<slug>.mp4"]
    A --> H["7. Poster Thumbnail Generator"]
    H --> I["thumbnails/<slug>_thumbnail.jpg"]
    A --> J["8. SEO / Hooks / Tags Pack"]
    J --> K["seo_metadata/<slug>_seo.txt"]
```

### Stage-by-Stage Breakdown
1. **Voiceover Synthesis & Silence Trimming**
   - Calls `edge-tts` with `boundary="WordBoundary"` to capture exact start time and duration for every spoken word.
   - Decodes audio to stereo float32 PCM (`44.1 kHz`), trims silent head/tail padding, and shifts all word offsets accordingly.
2. **Procedural Audio & Voice Ducking**
   - Synthesizes a smooth ambient chord bed and opening sub-bass impact drop using NumPy.
   - Computes a smoothed RMS amplitude envelope from the narrator track to automatically duck background audio while speech plays.
3. **Frame-by-Frame Video Rendering (`1080×1920`, `30 FPS`)**
   - Draws animated volumetric lighting, parallax particles, orbital geometric motion, custom brand badge, title hook, and word-synced bold outlined captions.
   - Supports 4 built-in color themes: `ocean`, `jungle`, `cosmos`, and `sunset`.
4. **Zero-Temp-File FFmpeg Encoding**
   - Pipes raw `RGB24` frames straight into FFmpeg via `stdin`, muxing the WAV mix into a mobile-compatible `yuv420p` H.264 + AAC MP4 with `-movflags +faststart`.
5. **Thumbnail & SEO Automation**
   - Exports a matching `1080×1920` JPG thumbnail to `thumbnails/`.
   - Generates a structured SEO text pack (title ideas, hooks, description/caption, pinned comment, YouTube tags, hashtags) in `seo_metadata/`.

---

## 3. Output Folders (Kept Local via `.gitignore`)

Generated assets stay in your local folders and are ignored by Git so personal channel media and third-party references are never accidentally pushed:

- `downloaded_videos/` — rendered `.mp4` videos
- `thumbnails/` — matching `.jpg` thumbnails
- `seo_metadata/` — copy-paste-ready `.txt` SEO packs
- `reference/` — optional local reference videos
