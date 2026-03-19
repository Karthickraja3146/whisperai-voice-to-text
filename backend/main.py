"""
Whisper Transcription & Translation — FastAPI Backend
Loads medium.pt from the local directory (no ~/.cache/whisper caching).
"""

import os
import glob
import json
import time
import uuid
import shutil
import tempfile
from pathlib import Path
from typing import Optional

import torch
import whisper
import imageio_ffmpeg                          # bundles ffmpeg binary — no system install
from fastapi import FastAPI, File, UploadFile, Form, HTTPException, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from deep_translator import GoogleTranslator
import numpy as np

# ── Locate the bundled ffmpeg binary (may be named ffmpeg-macos-arm64-vX.Y) ──
FFMPEG_EXE = imageio_ffmpeg.get_ffmpeg_exe()
print(f"✅ ffmpeg binary  : {FFMPEG_EXE}")

# ── Monkey-patch whisper.load_audio to use our explicit ffmpeg path ────────────
# whisper internally calls subprocess with "ffmpeg" which fails if not on PATH.
# We replace the function to pass the full executable path instead.
import subprocess
import whisper.audio as _wa

def _load_audio_patched(file: str, sr: int = _wa.SAMPLE_RATE):
    cmd = [
        FFMPEG_EXE,
        "-nostdin", "-threads", "0",
        "-i", file,
        "-f", "s16le", "-ac", "1",
        "-acodec", "pcm_s16le",
        "-ar", str(sr), "-",
    ]
    try:
        out = subprocess.run(cmd, capture_output=True, check=True)
    except subprocess.CalledProcessError as e:
        raise RuntimeError(f"ffmpeg failed: {e.stderr.decode()}") from e
    return np.frombuffer(out.stdout, np.int16).flatten().astype(np.float32) / 32768.0

_wa.load_audio = _load_audio_patched
whisper.load_audio = _load_audio_patched
print("✅ whisper.load_audio patched to use bundled ffmpeg")


# ── Paths ──────────────────────────────────────────────────────────
BASE_DIR   = Path(__file__).parent.parent      # /Downloads/Whisper
MODEL_PATH = BASE_DIR / "medium.pt"
UPLOADS    = BASE_DIR / "backend" / "uploads"
RESULTS    = BASE_DIR / "backend" / "results"
UPLOADS.mkdir(exist_ok=True)
RESULTS.mkdir(exist_ok=True)

# ── Load Whisper model once at startup ─────────────────────────────
print("⏳ Loading Whisper medium model from local file...")
print(f"   Model path : {MODEL_PATH}")
if not MODEL_PATH.exists():
    raise FileNotFoundError(f"medium.pt not found at {MODEL_PATH}")

# download_root points to BASE_DIR so Whisper finds medium.pt there
# in_memory=False avoids re-writing to ~/.cache
model = whisper.load_model(
    "medium",
    download_root=str(BASE_DIR),   # loads from existing medium.pt, no download
    in_memory=False,
)
device = "GPU (CUDA)" if next(model.parameters()).is_cuda else "CPU"
print(f"✅ Whisper model loaded on {device}")

# ── FastAPI App ────────────────────────────────────────────────────
app = FastAPI(title="Whisper API", version="1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Supported languages (deep-translator / Google Translate codes) ─
LANGUAGES = {
    "af": "Afrikaans", "sq": "Albanian", "am": "Amharic", "ar": "Arabic",
    "hy": "Armenian", "az": "Azerbaijani", "eu": "Basque", "be": "Belarusian",
    "bn": "Bengali", "bs": "Bosnian", "bg": "Bulgarian", "ca": "Catalan",
    "ceb": "Cebuano", "ny": "Chichewa", "zh-CN": "Chinese (Simplified)",
    "zh-TW": "Chinese (Traditional)", "co": "Corsican", "hr": "Croatian",
    "cs": "Czech", "da": "Danish", "nl": "Dutch", "en": "English",
    "eo": "Esperanto", "et": "Estonian", "tl": "Filipino", "fi": "Finnish",
    "fr": "French", "fy": "Frisian", "gl": "Galician", "ka": "Georgian",
    "de": "German", "el": "Greek", "gu": "Gujarati", "ht": "Haitian Creole",
    "ha": "Hausa", "haw": "Hawaiian", "iw": "Hebrew", "hi": "Hindi",
    "hmn": "Hmong", "hu": "Hungarian", "is": "Icelandic", "ig": "Igbo",
    "id": "Indonesian", "ga": "Irish", "it": "Italian", "ja": "Japanese",
    "jw": "Javanese", "kn": "Kannada", "kk": "Kazakh", "km": "Khmer",
    "ko": "Korean", "ku": "Kurdish (Kurmanji)", "ky": "Kyrgyz", "lo": "Lao",
    "la": "Latin", "lv": "Latvian", "lt": "Lithuanian", "lb": "Luxembourgish",
    "mk": "Macedonian", "mg": "Malagasy", "ms": "Malay", "ml": "Malayalam",
    "mt": "Maltese", "mi": "Maori", "mr": "Marathi", "mn": "Mongolian",
    "my": "Myanmar (Burmese)", "ne": "Nepali", "no": "Norwegian", "ps": "Pashto",
    "fa": "Persian", "pl": "Polish", "pt": "Portuguese", "pa": "Punjabi",
    "ro": "Romanian", "ru": "Russian", "sm": "Samoan", "gd": "Scots Gaelic",
    "sr": "Serbian", "st": "Sesotho", "sn": "Shona", "sd": "Sindhi",
    "si": "Sinhala", "sk": "Slovak", "sl": "Slovenian", "so": "Somali",
    "es": "Spanish", "su": "Sundanese", "sw": "Swahili", "sv": "Swedish",
    "tg": "Tajik", "ta": "Tamil", "te": "Telugu", "th": "Thai", "tr": "Turkish",
    "uk": "Ukrainian", "ur": "Urdu", "uz": "Uzbek", "vi": "Vietnamese",
    "cy": "Welsh", "xh": "Xhosa", "yi": "Yiddish", "yo": "Yoruba", "zu": "Zulu",
}

# ── Helpers ────────────────────────────────────────────────────────
def seconds_to_srt(s: float) -> str:
    ms = int((s % 1) * 1000)
    s  = int(s)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def translate_long_text(text: str, target: str) -> str:
    MAX_CHARS = 4500
    chunks = [text[i:i+MAX_CHARS] for i in range(0, len(text), MAX_CHARS)]
    parts  = []
    for chunk in chunks:
        t = GoogleTranslator(source="en", target=target).translate(chunk)
        parts.append(t)
    return " ".join(parts)


def build_srt(segments) -> str:
    lines = []
    for i, seg in enumerate(segments, 1):
        lines.append(str(i))
        lines.append(f"{seconds_to_srt(seg['start'])} --> {seconds_to_srt(seg['end'])}")
        lines.append(seg["text"].strip())
        lines.append("")
    return "\n".join(lines)


def cleanup_file(path: str):
    try:
        os.remove(path)
    except Exception:
        pass


# ── Routes ─────────────────────────────────────────────────────────

@app.get("/api/languages")
def get_languages():
    return LANGUAGES


@app.post("/api/transcribe")
async def transcribe(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
):
    """Transcribe uploaded audio file (keeps original language)."""
    suffix = Path(file.filename).suffix or ".webm"
    tmp_path = UPLOADS / f"{uuid.uuid4()}{suffix}"

    with open(tmp_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    try:
        start = time.time()
        result = model.transcribe(
            str(tmp_path),
            task="transcribe",
            word_timestamps=True,
            verbose=False,
        )
        elapsed = round(time.time() - start, 2)

        segments = [
            {
                "id":    seg["id"],
                "start": round(seg["start"], 2),
                "end":   round(seg["end"],   2),
                "text":  seg["text"].strip(),
            }
            for seg in result["segments"]
        ]

        # Detect language info
        audio_array = whisper.load_audio(str(tmp_path))
        audio_trim  = whisper.pad_or_trim(audio_array)
        mel = whisper.log_mel_spectrogram(
            audio_trim, n_mels=model.dims.n_mels
        ).to(model.device)
        _, probs = model.detect_language(mel)
        top5 = sorted(probs.items(), key=lambda x: x[1], reverse=True)[:5]

        return {
            "transcript":      result["text"].strip(),
            "language":        result["language"],
            "language_conf":   round(probs.get(result["language"], 0) * 100, 1),
            "top5_languages":  [{"lang": k, "prob": round(v * 100, 1)} for k, v in top5],
            "segments":        segments,
            "elapsed_seconds": elapsed,
            "audio_file":      tmp_path.name,
        }
    except Exception as e:
        background_tasks.add_task(cleanup_file, str(tmp_path))
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/translate")
async def translate(
    text:        str = Form(...),
    target_lang: str = Form(...),
):
    """Translate English text to any target language."""
    if target_lang not in LANGUAGES:
        raise HTTPException(status_code=400, detail=f"Unknown language code: {target_lang}")
    try:
        translated = translate_long_text(text, target_lang)
        return {"translated": translated, "target_lang": target_lang, "target_name": LANGUAGES[target_lang]}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/youtube")
async def youtube_transcribe(
    background_tasks: BackgroundTasks,
    url: str = Form(...),
):
    """Download audio from YouTube URL then transcribe it.
    Uses native webm/m4a/opus format — NO ffmpeg post-processing required.
    Uses node as JS runtime for yt-dlp.
    """
    import subprocess, glob as glib, shutil as sh

    tmp_dir = UPLOADS / uuid.uuid4().hex
    tmp_dir.mkdir(parents=True, exist_ok=True)

    try:
        # Use node as JS runtime (already installed with npm/frontend)
        # Download best native audio without any post-processing conversion
        # Preferred order: webm(opus) → m4a → best available → no ffmpeg needed
        cmd = [
            "yt-dlp",
            "--js-runtimes", "node",           # use Node.js as JS runtime
            "--no-cache-dir",
            "--ffmpeg-location", FFMPEG_EXE,   # explicit bundled ffmpeg path
            "-f", "bestaudio[ext=webm]/bestaudio[ext=m4a]/bestaudio",
            "--no-post-overwrites",
            "-o", str(tmp_dir / "%(title)s.%(ext)s"),
            url,
        ]
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=300)


        # Collect any audio file downloaded (webm, m4a, opus, ogg, etc.)
        audio_files = []
        for ext in ["webm", "m4a", "opus", "ogg", "mp4", "mp3"]:
            audio_files += glib.glob(str(tmp_dir / f"*.{ext}"))

        audio_files.sort(key=os.path.getmtime, reverse=True)

        if not audio_files:
            stderr_msg = proc.stderr[-600:] if proc.stderr else "No output"
            raise HTTPException(
                status_code=400,
                detail=f"No audio downloaded. yt-dlp output: {stderr_msg}"
            )

        audio_path = audio_files[0]
        title = Path(audio_path).stem

        start = time.time()
        result = model.transcribe(audio_path, task="transcribe", word_timestamps=True, verbose=False)
        elapsed = round(time.time() - start, 2)

        segments = [
            {
                "id":    seg["id"],
                "start": round(seg["start"], 2),
                "end":   round(seg["end"],   2),
                "text":  seg["text"].strip(),
            }
            for seg in result["segments"]
        ]

        return {
            "transcript":      result["text"].strip(),
            "language":        result["language"],
            "segments":        segments,
            "elapsed_seconds": elapsed,
            "title":           title,
        }
    finally:
        background_tasks.add_task(sh.rmtree, str(tmp_dir), True)


@app.post("/api/export")
async def export_result(
    transcript:   str = Form(...),
    english_text: str = Form(""),
    segments_json: str = Form("[]"),
    target_lang:  str = Form("en"),
    target_text:  str = Form(""),
):
    """Save transcript to TXT, SRT, JSON and return download links."""
    base = f"whisper_{uuid.uuid4().hex[:8]}"
    segments = json.loads(segments_json)

    txt_path  = RESULTS / f"{base}.txt"
    srt_path  = RESULTS / f"{base}.srt"
    json_path = RESULTS / f"{base}.json"

    # TXT
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("=== ORIGINAL TRANSCRIPT ===\n\n")
        f.write(transcript)
        if english_text:
            f.write("\n\n=== ENGLISH TRANSLATION ===\n\n")
            f.write(english_text)
        if target_text:
            f.write(f"\n\n=== {LANGUAGES.get(target_lang, target_lang).upper()} TRANSLATION ===\n\n")
            f.write(target_text)

    # SRT
    with open(srt_path, "w", encoding="utf-8") as f:
        f.write(build_srt(segments))

    # JSON
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "transcript": transcript,
            "english_translation": english_text,
            f"translation_{target_lang}": target_text,
            "segments": segments,
        }, f, ensure_ascii=False, indent=2)

    return {
        "txt":  f"/api/download/{txt_path.name}",
        "srt":  f"/api/download/{srt_path.name}",
        "json": f"/api/download/{json_path.name}",
    }


@app.get("/api/download/{filename}")
async def download_file(filename: str, background_tasks: BackgroundTasks):
    file_path = RESULTS / filename
    if not file_path.exists():
        raise HTTPException(status_code=404, detail="File not found")
    background_tasks.add_task(cleanup_file, str(file_path))
    return FileResponse(str(file_path), filename=filename)
