"""Animation Video Creator — Automated 9:16 Short Video Generator (Open Source).

Generates all 3 publishing assets from one command:
  1. downloaded_videos/<slug>.mp4         (1080x1920, 30 fps, H.264 + AAC stereo)
  2. thumbnails/<slug>_thumbnail.jpg      (1080x1920 poster-grade JPG thumbnail)
  3. seo_metadata/<slug>_seo.txt          (titles, hooks, caption, tags, hashtags)

Example:
  python src/generate_short.py --title "How Bees Make Honey" --script "Did you know bees visit two million flowers to make one pound of honey? Follow for more science shorts!" --theme ocean --brand "MY CHANNEL"
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import re
import subprocess
import tempfile
import wave
from pathlib import Path

import edge_tts
import imageio_ffmpeg
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 30
SR = 44100

ROOT = Path(__file__).resolve().parent.parent
VID_DIR = ROOT / "downloaded_videos"
THUMB_DIR = ROOT / "thumbnails"
SEO_DIR = ROOT / "seo_metadata"

THEMES = {
    "ocean": {
        "top": (10, 56, 98),
        "bot": (3, 14, 28),
        "ray": (82, 208, 255),
        "accent": (255, 212, 71),
        "secondary": (72, 224, 255),
    },
    "jungle": {
        "top": (14, 62, 46),
        "bot": (4, 18, 14),
        "ray": (128, 232, 168),
        "accent": (255, 212, 71),
        "secondary": (92, 232, 174),
    },
    "cosmos": {
        "top": (26, 18, 68),
        "bot": (5, 7, 18),
        "ray": (162, 128, 255),
        "accent": (255, 212, 71),
        "secondary": (96, 222, 255),
    },
    "sunset": {
        "top": (78, 30, 34),
        "bot": (16, 8, 16),
        "ray": (255, 168, 92),
        "accent": (255, 212, 71),
        "secondary": (255, 118, 92),
    },
}


def slugify(text: str) -> str:
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    return s[:48] or "animated_short"


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates = (
        ["segoeuib.ttf", "arialbd.ttf", "DejaVuSans-Bold.ttf", "LiberationSans-Bold.ttf"]
        if bold
        else ["segoeui.ttf", "arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf"]
    )
    search_dirs = [
        Path(r"C:\Windows\Fonts"),
        Path("/usr/share/fonts/truetype/dejavu"),
        Path("/usr/share/fonts/truetype/liberation"),
        Path("/System/Library/Fonts/Supplemental"),
    ]
    for d in search_dirs:
        for name in candidates:
            p = d / name
            if p.exists():
                return ImageFont.truetype(str(p), size)
    return ImageFont.load_default()


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def smoothstep(t: float) -> float:
    t = clamp(t)
    return t * t * (3.0 - 2.0 * t)


def ease_out_back(t: float) -> float:
    t = clamp(t)
    c1 = 1.70158
    c3 = c1 + 1.0
    return 1.0 + c3 * (t - 1.0) ** 3 + c1 * (t - 1.0) ** 2


def rgba(c: tuple[int, int, int], a: float) -> tuple[int, int, int, int]:
    return (c[0], c[1], c[2], int(round(clamp(a) * 255)))


async def synthesize_voice(script: str, voice: str, rate: str, pitch: str, tmp_dir: Path, ffmpeg: str):
    mp3_path = tmp_dir / "vo.mp3"
    wav_path = tmp_dir / "vo.wav"
    words = []
    comm = edge_tts.Communicate(script, voice, rate=rate, pitch=pitch, boundary="WordBoundary")
    audio = bytearray()
    async for chunk in comm.stream():
        if chunk["type"] == "audio":
            audio.extend(chunk["data"])
        elif chunk["type"] == "WordBoundary":
            words.append({
                "text": chunk["text"],
                "offset": chunk["offset"] / 10_000_000.0,
                "duration": chunk["duration"] / 10_000_000.0,
            })
    mp3_path.write_bytes(audio)

    res = subprocess.run(
        [ffmpeg, "-v", "error", "-i", str(mp3_path), "-f", "f32le", "-ac", "2", "-ar", str(SR), "pipe:1"],
        capture_output=True,
        check=True,
    )
    pcm = np.frombuffer(res.stdout, dtype=np.float32).reshape(-1, 2)
    amp = np.abs(pcm.mean(axis=1))
    idx = np.where(amp > 0.01)[0]
    if len(idx):
        pad = int(0.05 * SR)
        i0 = max(0, int(idx[0]) - pad)
        i1 = min(len(pcm), int(idx[-1]) + pad)
    else:
        i0, i1 = 0, len(pcm)
    trimmed = pcm[i0:i1]
    trim_head = i0 / SR

    with wave.open(str(wav_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(trimmed, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes())

    shifted_words = [
        {"text": w["text"], "offset": max(0.0, w["offset"] - trim_head), "duration": w["duration"]}
        for w in words
    ]
    return wav_path, trimmed, shifted_words


def build_chunks(words: list[dict], lead: float, total_dur: float) -> list[dict]:
    chunks = []
    buf = []
    for i, w in enumerate(words):
        buf.append(w)
        end_p = w["text"].strip().endswith((".", "!", "?", ","))
        if len(buf) >= 3 or (len(buf) >= 2 and end_p) or i == len(words) - 1:
            chunks.append({
                "start": lead + buf[0]["offset"],
                "end": lead + buf[-1]["offset"] + max(0.22, buf[-1]["duration"]),
                "words": [x["text"] for x in buf],
            })
            buf = []
    for i in range(len(chunks) - 1):
        if chunks[i]["end"] < chunks[i + 1]["start"]:
            chunks[i]["end"] = min(chunks[i + 1]["start"] - 0.02, chunks[i]["end"] + 0.24)
    if chunks:
        chunks[-1]["end"] = min(total_dur - 0.15, chunks[-1]["end"] + 0.3)
    return chunks


def build_audio_mix(vo_pcm: np.ndarray, lead: float, total_dur: float, out_wav: Path) -> None:
    n = int(round(total_dur * SR))
    t = np.arange(n, dtype=np.float32) / SR
    rng = np.random.default_rng(42)

    # Ambient pad + subtle sub-pulse
    pad_l = np.zeros(n, dtype=np.float32)
    pad_r = np.zeros(n, dtype=np.float32)
    for fi, f in enumerate([65.41, 130.81, 196.0, 233.08, 293.66]):
        det = 1.0 + (fi - 2) * 0.0025
        pad_l += np.sin(2 * np.pi * f * t) * 0.20 + np.sin(2 * np.pi * f * 2 * det * t) * 0.06
        pad_r += np.sin(2 * np.pi * f * t) * 0.20 + np.sin(2 * np.pi * f * 2 / det * t) * 0.06

    amb = np.convolve(rng.standard_normal(n).astype(np.float32), np.ones(240, dtype=np.float32) / 240, mode="same") * 0.28
    bed_l = pad_l * 0.24 + amb
    bed_r = pad_r * 0.24 + np.roll(amb, 180)

    # Opening hook sub-drop
    dn = min(n, int(1.6 * SR))
    td = np.arange(dn, dtype=np.float32) / SR
    drop = np.tanh(np.sin(2 * np.pi * np.cumsum(36 + 88 * np.exp(-td * 4.0)) / SR) * 1.4) * np.exp(-td * 1.7) * 0.65
    bed_l[:dn] += drop
    bed_r[:dn] += drop

    # Align VO
    vo_full = np.zeros((n, 2), dtype=np.float32)
    i0 = int(lead * SR)
    i1 = min(n, i0 + len(vo_pcm))
    if i1 > i0:
        vo_full[i0:i1] = vo_pcm[: i1 - i0]

    vo_mono = vo_full.mean(axis=1)
    step = 256
    coarse = np.abs(vo_mono)[::step]
    k_sz = max(1, int(0.14 * SR) // step)
    env = np.clip(np.repeat(np.convolve(coarse, np.ones(k_sz, dtype=np.float32) / k_sz, mode="same"), step)[:n] * 8.0, 0.0, 1.0)
    duck = 0.72 - 0.38 * env

    ml = bed_l * duck + vo_full[:, 0] * 0.96
    mr = bed_r * duck + vo_full[:, 1] * 0.96
    fo = min(n, int(0.8 * SR))
    ml[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)
    mr[-fo:] *= np.linspace(1.0, 0.0, fo, dtype=np.float32)

    mix = np.stack([ml, mr], axis=1)
    peak = float(np.max(np.abs(mix))) or 1.0
    if peak > 0.95:
        mix = mix / peak * 0.95

    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((np.clip(mix, -1.0, 1.0) * 32767.0).astype(np.int16).tobytes())


def render_video(title: str, brand: str, chunks: list[dict], total_dur: float, wav_path: Path, out_mp4: Path, theme: dict, ffmpeg: str):
    font_sub = load_font(66, bold=True)
    font_hook = load_font(82, bold=True)
    font_brand = load_font(30, bold=True)

    bw, bh = W // 4, H // 4
    by, bx = np.mgrid[0:bh, 0:bw].astype(np.float32)
    bny = by / bh
    bnx = (bx / bw - 0.5) * 2.0
    top_col = np.array(theme["top"], dtype=np.float32)
    bot_col = np.array(theme["bot"], dtype=np.float32)
    ray_col = np.array(theme["ray"], dtype=np.float32)
    accent = theme["accent"]
    secondary = theme["secondary"]

    rng = np.random.default_rng(12)
    particles = [
        (float(rng.uniform(0, W)), float(rng.uniform(0, H)), float(rng.uniform(2, 6)), float(rng.uniform(20, 75)), float(rng.uniform(0, math.tau)))
        for _ in range(56)
    ]

    cmd = [
        ffmpeg, "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", f"{W}x{H}", "-r", str(FPS),
        "-i", "pipe:0",
        "-i", str(wav_path),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k",
        "-movflags", "+faststart",
        "-t", f"{total_dur:.2f}",
        str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.PIPE)
    assert proc.stdin is not None

    total_frames = int(round(total_dur * FPS))
    for f in range(total_frames):
        gt = f / FPS
        t_v = np.clip(bny ** 0.9, 0.0, 1.0)[:, :, None]
        arr = top_col[None, None, :] * (1.0 - t_v) + bot_col[None, None, :] * t_v
        ray_fade = np.clip(1.0 - bny * 1.15, 0.0, 1.0) ** 1.4
        rays = (np.sin(bnx * 4.0 + gt * 0.65 + bny * 1.5) * 0.5 + 0.5) * ray_fade * 0.30
        arr += ray_col[None, None, :] * rays[:, :, None]
        frame = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").resize((W, H), Image.Resampling.BILINEAR).convert("RGBA")

        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)

        # Animated orbital centerpiece (continuous 3D-inspired geometric motion)
        cx, cy = W / 2, 860 + math.sin(gt * 1.4) * 24
        for ri in range(3):
            rr = 160 + ri * 68 + math.sin(gt * 2.2 + ri) * 14
            sa = gt * (45 if ri % 2 == 0 else -32) + ri * 90
            d.arc([cx - rr, cy - rr, cx + rr, cy + rr], start=sa, end=sa + 205, fill=rgba(secondary if ri % 2 == 0 else accent, 0.72), width=6)
        core_r = 92 + math.sin(gt * 3.8) * 12
        d.ellipse([cx - core_r * 1.25, cy - core_r * 1.25, cx + core_r * 1.25, cy + core_r * 1.25], fill=rgba(secondary, 0.18))
        d.ellipse([cx - core_r, cy - core_r, cx + core_r, cy + core_r], fill=rgba(accent, 0.85), outline=(255, 255, 255, 220), width=5)

        # Floating depth particles
        for x0, y0, r, spd, ph in particles:
            px = (x0 + math.sin(gt * 0.8 + ph) * 28.0) % W
            py = (y0 - gt * spd) % H
            al = int(60 + 75 * (0.5 + 0.5 * math.sin(gt * 2.4 + ph)))
            d.ellipse([px - r, py - r, px + r, py + r], fill=(255, 240, 200, al))

        # Top brand pill
        brand_txt = brand.upper()
        bw_p = d.textlength(brand_txt, font=font_brand) + 54
        d.rounded_rectangle([W / 2 - bw_p / 2, 118, W / 2 + bw_p / 2, 174], radius=28, fill=(4, 14, 28, 195), outline=rgba(accent, 0.88), width=3)
        d.text((W / 2, 146), brand_txt, font=font_brand, fill=accent, anchor="mm")

        # Title hook (first 3.2s)
        if gt < 3.2:
            ha = smoothstep(gt / 0.3) * smoothstep((3.2 - gt) / 0.4)
            words_t = title.upper().split()
            lines_t = [" ".join(words_t[: len(words_t) // 2 + 1]), " ".join(words_t[len(words_t) // 2 + 1 :])] if len(words_t) > 3 else [title.upper()]
            ty = 310
            for li, lt_line in enumerate([x for x in lines_t if x]):
                d.text((W / 2 + 4, ty + li * 88 + 6), lt_line, font=font_hook, fill=(0, 0, 0, int(190 * ha)), anchor="mm")
                d.text((W / 2, ty + li * 88), lt_line, font=font_hook, fill=rgba(accent if li == 1 else (255, 255, 255), ha), anchor="mm", stroke_width=7, stroke_fill=(0, 0, 0, int(235 * ha)))

        # Word-synced captions
        for ch in chunks:
            if ch["start"] <= gt <= ch["end"]:
                lt_c = gt - ch["start"]
                pop = ease_out_back(clamp(lt_c / 0.14))
                txt = " ".join(w.upper() for w in ch["words"])
                d.text((W / 2 + 4, 1420 + 6), txt, font=font_sub, fill=(0, 0, 0, 195), anchor="mm")
                d.text((W / 2, 1420), txt, font=font_sub, fill=accent if len(ch["words"]) <= 2 else (255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0, 240))
                _ = pop
                break

        frame.alpha_composite(ov)
        rgb = frame.convert("RGB")
        ImageDraw.Draw(rgb).rectangle([0, H - 6, int(round((gt / total_dur) * W)), H], fill=accent)
        proc.stdin.write(rgb.tobytes())

    proc.stdin.close()
    err = proc.stderr.read().decode("utf-8", errors="ignore") if proc.stderr else ""
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg failed:\n{err[-1000:]}")


def generate_thumbnail(title: str, brand: str, out_jpg: Path, theme: dict) -> None:
    font_t = load_font(118, bold=True)
    font_b = load_font(30, bold=True)
    accent = theme["accent"]
    secondary = theme["secondary"]

    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    t_v = np.clip((yy / H) ** 0.9, 0.0, 1.0)[:, :, None]
    arr = np.array(theme["top"], dtype=np.float32)[None, None, :] * (1.0 - t_v) + np.array(theme["bot"], dtype=np.float32)[None, None, :] * t_v
    im = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8), mode="RGB").convert("RGBA")

    gl = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = ImageDraw.Draw(gl)
    gd.ellipse([W / 2 - 340, 620, W / 2 + 340, 1300], fill=rgba(secondary, 0.42))
    gd.ellipse([W / 2 - 190, 770, W / 2 + 190, 1150], fill=rgba(accent, 0.55))
    gl = gl.filter(ImageFilter.GaussianBlur(70))
    im.alpha_composite(gl)

    d = ImageDraw.Draw(im)
    badge = brand.upper()
    bw = d.textlength(badge, font=font_b) + 56
    d.rounded_rectangle([W / 2 - bw / 2, 128, W / 2 + bw / 2, 184], radius=28, fill=(4, 14, 28, 210), outline=accent, width=3)
    d.text((W / 2, 156), badge, font=font_b, fill=accent, anchor="mm")

    words = title.upper().split()
    mid = max(1, len(words) // 2)
    l1 = " ".join(words[:mid])
    l2 = " ".join(words[mid:])
    d.text((W / 2, 340), l1, font=font_t, fill=(255, 255, 255), anchor="mm", stroke_width=8, stroke_fill=(0, 0, 0))
    if l2:
        d.text((W / 2, 470), l2, font=font_t, fill=accent, anchor="mm", stroke_width=9, stroke_fill=(0, 0, 0))
    d.rectangle([14, 14, W - 14, H - 14], outline=rgba(accent, 0.65), width=5)
    im.convert("RGB").save(out_jpg, quality=94, optimize=True)


def generate_seo(title: str, script: str, slug: str, out_txt: Path) -> None:
    tags = [w.lower() for w in re.findall(r"[A-Za-z0-9]+", title) if len(w) > 2]
    base_tags = ["animation video creator", "animated shorts", "short form video", "shorts", "reels", "educational shorts", "explainer video"]
    all_tags = ", ".join(dict.fromkeys(tags + base_tags))
    hashtags = " ".join([f"#{w.capitalize()}" for w in tags[:4]] + ["#AnimatedShorts", "#ExplainerVideo", "#Shorts", "#Reels"])

    content = f"""# {title} — SEO & Publishing Pack
Video: downloaded_videos/{slug}.mp4
Thumbnail: thumbnails/{slug}_thumbnail.jpg

## 1. High-CTR Titles
1. {title}!
2. The Shocking Truth About {title}
3. Most People Don't Know This: {title}

## 2. Viral Hook Lines (First 3 Seconds)
- {script.split('.')[0].strip()}.
- Wait until you hear what happens next in {title}.

## 3. Caption / Description
{script}

Follow for more animated explainer shorts!

## 4. Pinned Comment
What topic should we cover next? Comment below!

## 5. YouTube SEO Tags
{all_tags}

## 6. Hashtags
{hashtags}
"""
    out_txt.write_text(content, encoding="utf-8")


async def run_pipeline(args: argparse.Namespace) -> None:
    VID_DIR.mkdir(parents=True, exist_ok=True)
    THUMB_DIR.mkdir(parents=True, exist_ok=True)
    SEO_DIR.mkdir(parents=True, exist_ok=True)

    slug = slugify(args.slug or args.title)
    theme = THEMES[args.theme]
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()

    out_mp4 = VID_DIR / f"{slug}.mp4"
    out_thumb = THUMB_DIR / f"{slug}_thumbnail.jpg"
    out_seo = SEO_DIR / f"{slug}_seo.txt"

    with tempfile.TemporaryDirectory() as td:
        tmp_dir = Path(td)
        print("1/4 Synthesizing narration & word timings...")
        _, vo_pcm, words = await synthesize_voice(args.script, args.voice, args.rate, args.pitch, tmp_dir, ffmpeg)
        lead = 0.30
        vo_dur = len(vo_pcm) / SR
        total_dur = max(6.0, lead + vo_dur + 1.20)
        chunks = build_chunks(words, lead, total_dur)

        print("2/4 Mixing soundtrack & voice ducking...")
        mix_wav = tmp_dir / "mix.wav"
        build_audio_mix(vo_pcm, lead, total_dur, mix_wav)

        print(f"3/4 Rendering {total_dur:.2f}s 1080x1920 MP4 -> {out_mp4}")
        render_video(args.title, args.brand, chunks, total_dur, mix_wav, out_mp4, theme, ffmpeg)

    print(f"4/4 Saving thumbnail & SEO pack...")
    generate_thumbnail(args.title, args.brand, out_thumb, theme)
    generate_seo(args.title, args.script, slug, out_seo)
    print(f"\nDONE!\n  Video:     {out_mp4}\n  Thumbnail: {out_thumb}\n  SEO Pack:  {out_seo}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Automated 9:16 Animation Video Creator")
    parser.add_argument("--title", required=True, help="Short headline / title")
    parser.add_argument("--script", required=True, help="Narration script text")
    parser.add_argument("--brand", default="ANIMATION STUDIO", help="Optional top badge / brand text")
    parser.add_argument("--theme", choices=sorted(THEMES.keys()), default="ocean", help="Visual color theme")
    parser.add_argument("--voice", default="en-US-ChristopherNeural", help="edge-tts voice name")
    parser.add_argument("--rate", default="+2%", help="Speech rate (e.g. +0%%, +6%%, -4%%)")
    parser.add_argument("--pitch", default="-5Hz", help="Speech pitch (e.g. -5Hz)")
    parser.add_argument("--slug", default="", help="Optional output filename slug")
    args = parser.parse_args()
    asyncio.run(run_pipeline(args))


if __name__ == "__main__":
    main()
