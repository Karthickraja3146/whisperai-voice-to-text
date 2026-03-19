# ╔══════════════════════════════════════════════════════════════════╗
# ║        WHISPER MEDIUM — FULL PIPELINE (Google Colab)            ║
# ║  Transcription · Translation · Mic Input · Export · Download    ║
# ╚══════════════════════════════════════════════════════════════════╝
# Runtime: Runtime → Change runtime type → T4 GPU  ← DO THIS FIRST!


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 1 ── Install Dependencies
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

!pip install -U openai-whisper -q
!pip install deep-translator yt-dlp -q
!apt install -y ffmpeg -q

import whisper
import torch
import os, json, time

print("=" * 50)
print(f"✅ Whisper  : {whisper.__version__}")
print(f"✅ PyTorch  : {torch.__version__}")
print(f"✅ GPU      : {torch.cuda.is_available()}")
if torch.cuda.is_available():
    print(f"✅ GPU Name : {torch.cuda.get_device_name(0)}")
    print(f"✅ VRAM     : {torch.cuda.get_device_properties(0).total_memory / 1e9:.1f} GB")
print("=" * 50)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 2 ── Load Whisper Medium Model
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("⏳ Loading Whisper Medium model (~1.5 GB download on first run)...")
model = whisper.load_model("medium")

device = "GPU (CUDA)" if next(model.parameters()).is_cuda else "CPU"
print(f"✅ Model loaded on {device}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 3 ── 🎙️ Record from Microphone
#            (Replace with Cell 3B or 3C if you prefer file/YouTube)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from IPython.display import display, Javascript
from google.colab.output import eval_js
from base64 import b64decode

RECORD_SECONDS = 15   # ⬅️ Change this to record longer

RECORD_JS = f"""
async function recordAudio(seconds) {{
  const stream = await navigator.mediaDevices.getUserMedia({{ audio: true }});
  const recorder = new MediaRecorder(stream);
  const chunks = [];
  recorder.ondataavailable = e => chunks.push(e.data);
  recorder.start();

  for (let i = seconds; i > 0; i--) {{
    document.title = `🎙️ Recording... ${{i}}s left`;
    await new Promise(r => setTimeout(r, 1000));
  }}

  recorder.stop();
  await new Promise(r => recorder.onstop = r);
  stream.getTracks().forEach(t => t.stop());

  const blob = new Blob(chunks, {{ type: 'audio/webm' }});
  const reader = new FileReader();
  return new Promise(resolve => {{
    reader.onloadend = () => resolve(reader.result);
    reader.readAsDataURL(blob);
  }});
}}

console.log("🎙️ Microphone access requested — allow it in your browser!");
const data = await recordAudio({RECORD_SECONDS});
google.colab.kernel.invokeFunction('notebook.save_audio', [data], {{}});
console.log("✅ Recording done! Processing...");
"""

audio_b64 = None

def save_audio(data):
    global audio_b64
    audio_b64 = data

import google.colab.output as colab_output
colab_output.register_callback('notebook.save_audio', save_audio)

print(f"🎙️ Starting {RECORD_SECONDS}-second recording...")
print("   ⚠️  Allow microphone access when the browser prompts!")
display(Javascript(RECORD_JS))
time.sleep(RECORD_SECONDS + 3)

# Save the recorded audio
audio_path = "recorded_audio.webm"
audio_bytes = b64decode(audio_b64.split(',')[1])
with open(audio_path, "wb") as f:
    f.write(audio_bytes)

print(f"✅ Audio saved: {audio_path}  ({os.path.getsize(audio_path) / 1024:.1f} KB)")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 3B ── 📂 Upload Audio File (alternative to mic)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

# from google.colab import files
# print("📂 Upload your audio file (mp3, wav, m4a, flac, ogg...)")
# uploaded = files.upload()
# audio_path = list(uploaded.keys())[0]
# print(f"✅ Uploaded: {audio_path}  ({os.path.getsize(audio_path)/1024:.1f} KB)")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 3C ── 🎬 Download audio from YouTube (alternative)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

import os, glob

youtube_url = "https://www.youtube.com/watch?v=YOUR_VIDEO_ID"  # ⬅️ Paste new URL here

# Delete any old mp3 files before downloading
for f in glob.glob("*.mp3"):
    os.remove(f)
    print(f"🗑️ Deleted old file: {f}")

# Download fresh every time
!yt-dlp -x --audio-format mp3 -o "%(title)s.%(ext)s" "{youtube_url}"

# Auto-detect the newly downloaded file
mp3_files = sorted(glob.glob("*.mp3"), key=os.path.getmtime, reverse=True)

if mp3_files:
    audio_path = mp3_files[0]
    print(f"\n✅ Downloaded : {audio_path}")
    print(f"📦 Size        : {os.path.getsize(audio_path)/1024:.1f} KB")
    from IPython.display import Audio, display
    display(Audio(audio_path, autoplay=False))
else:
    print("❌ Download failed — check the URL and try again")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 4 ── 🔍 Detect Language
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

audio_array = whisper.load_audio(audio_path)
audio_trim  = whisper.pad_or_trim(audio_array)
mel = whisper.log_mel_spectrogram(audio_trim, n_mels=model.dims.n_mels).to(model.device)

_, probs = model.detect_language(mel)
detected_lang = max(probs, key=probs.get)
confidence    = probs[detected_lang] * 100

print("=" * 50)
print(f"🌐 Detected Language : {detected_lang.upper()}")
print(f"📊 Confidence        : {confidence:.2f}%")
print("\n📋 Top 5 Languages:")
for lang, prob in sorted(probs.items(), key=lambda x: x[1], reverse=True)[:5]:
    bar = "█" * int(prob * 40)
    print(f"   {lang:12s} {bar} {prob*100:.1f}%")
print("=" * 50)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 5 ── 📝 Transcribe (Audio → Text, original language)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("⏳ Transcribing audio...\n")
start = time.time()

result_transcribe = model.transcribe(
    audio_path,
    task            = "transcribe",   # keeps original language
    word_timestamps = True,           # word-level timing
    verbose         = False,
)

elapsed = time.time() - start
print("=" * 60)
print("📝  TRANSCRIPTION")
print("=" * 60)
print(result_transcribe["text"].strip())
print(f"\n⏱️  Done in {elapsed:.1f}s  |  Language: {result_transcribe['language'].upper()}  |  Segments: {len(result_transcribe['segments'])}")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 6 ── 🌐 Translate to English (Whisper built-in, best quality)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("⏳ Translating to English...\n")

result_translate = model.transcribe(
    audio_path,
    task    = "translate",   # always outputs English
    verbose = False,
)

print("=" * 60)
print("🌐  ENGLISH TRANSLATION  (Whisper built-in)")
print("=" * 60)
print(result_translate["text"].strip())


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 7 ── 🌍 Translate to ANY Language (deep-translator)
#            Works on top of the Whisper English output
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from deep_translator import GoogleTranslator

# ── Supported target language codes (common examples) ──────────────
# "ta" = Tamil  |  "hi" = Hindi  |  "fr" = French  |  "de" = German
# "es" = Spanish | "zh-CN" = Chinese | "ar" = Arabic | "ja" = Japanese
# Full list: https://py-googletrans.readthedocs.io/en/latest/

TARGET_LANG = "ta"   # ⬅️ Change this to any language code

english_text = result_translate["text"].strip()

# Split into chunks if text is long (GoogleTranslator has 5000 char limit)
def translate_long_text(text, target):
    MAX_CHARS = 4500
    chunks = [text[i:i+MAX_CHARS] for i in range(0, len(text), MAX_CHARS)]
    translated_chunks = []
    for chunk in chunks:
        t = GoogleTranslator(source="en", target=target).translate(chunk)
        translated_chunks.append(t)
    return " ".join(translated_chunks)

translated_text = translate_long_text(english_text, TARGET_LANG)

print("=" * 60)
print(f"🌍  TRANSLATED TEXT  (→ {TARGET_LANG.upper()})")
print("=" * 60)
print(translated_text)


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 8 ── ⏱️  Timestamped Segments + Word-level Timestamps
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

print("=" * 60)
print("⏱️  SEGMENT-LEVEL TIMESTAMPS")
print("=" * 60)

for seg in result_transcribe["segments"]:
    start_t = seg["start"]
    end_t   = seg["end"]
    text    = seg["text"].strip()
    mins_s, secs_s = divmod(int(start_t), 60)
    mins_e, secs_e = divmod(int(end_t),   60)
    print(f"[{mins_s:02d}:{secs_s:02d} → {mins_e:02d}:{secs_e:02d}]  {text}")

print("\n" + "=" * 60)
print("🔤  WORD-LEVEL TIMESTAMPS  (first 30 words)")
print("=" * 60)

count = 0
for seg in result_transcribe["segments"]:
    words = seg.get("words", [])
    for w in words:
        t   = w.get("start", 0)
        mm, ss = divmod(int(t), 60)
        prob = w.get("probability", 0)
        print(f"  [{mm:02d}:{ss:02d}]  {w['word']:20s}  confidence: {prob:.2f}")
        count += 1
        if count >= 30:
            break
    if count >= 30:
        break


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 9 ── 💾 Export All Formats (.txt, .srt, .json)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

BASE_NAME = "whisper_output"

# ── 1. Plain Text ──────────────────────────────────────────────────
txt_path = f"{BASE_NAME}.txt"
with open(txt_path, "w", encoding="utf-8") as f:
    f.write("=== ORIGINAL TRANSCRIPT ===\n\n")
    f.write(result_transcribe["text"].strip())
    f.write("\n\n=== ENGLISH TRANSLATION ===\n\n")
    f.write(result_translate["text"].strip())
    f.write(f"\n\n=== TRANSLATED ({TARGET_LANG.upper()}) ===\n\n")
    f.write(translated_text)
print(f"✅ Saved: {txt_path}")

# ── 2. SRT Subtitles ───────────────────────────────────────────────
def seconds_to_srt_time(s):
    ms  = int((s % 1) * 1000)
    s   = int(s)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

srt_path = f"{BASE_NAME}.srt"
with open(srt_path, "w", encoding="utf-8") as f:
    for i, seg in enumerate(result_transcribe["segments"], 1):
        f.write(f"{i}\n")
        f.write(f"{seconds_to_srt_time(seg['start'])} --> {seconds_to_srt_time(seg['end'])}\n")
        f.write(f"{seg['text'].strip()}\n\n")
print(f"✅ Saved: {srt_path}")

# ── 3. JSON (full data) ────────────────────────────────────────────
json_path = f"{BASE_NAME}.json"
export_data = {
    "language"         : result_transcribe["language"],
    "transcript"       : result_transcribe["text"].strip(),
    "english_translation": result_translate["text"].strip(),
    f"translation_{TARGET_LANG}": translated_text,
    "segments"         : [
        {
            "id"    : seg["id"],
            "start" : seg["start"],
            "end"   : seg["end"],
            "text"  : seg["text"].strip(),
            "words" : seg.get("words", []),
        }
        for seg in result_transcribe["segments"]
    ],
}
with open(json_path, "w", encoding="utf-8") as f:
    json.dump(export_data, f, ensure_ascii=False, indent=2)
print(f"✅ Saved: {json_path}")

print(f"\n📦 All files saved:")
for p in [txt_path, srt_path, json_path]:
    print(f"   {p}  ({os.path.getsize(p)/1024:.1f} KB)")


# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
# CELL 10 ── ⬇️  Download Everything (output files + Whisper model)
# ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

from google.colab import files
import shutil, glob

# ── Download transcript files ──────────────────────────────────────
print("📥 Downloading transcript files...")
for p in [txt_path, srt_path, json_path]:
    files.download(p)
    print(f"   ⬇️  {p}")

# ── Download the Whisper model weights ────────────────────────────
# Whisper stores models in ~/.cache/whisper/
print("\n📥 Preparing Whisper model for download...")

MODEL_CACHE = os.path.expanduser("~/.cache/whisper")
model_files = glob.glob(os.path.join(MODEL_CACHE, "medium*"))

if model_files:
    # Zip them all
    zip_path = "whisper_medium_model"
    shutil.make_archive(zip_path, "zip", MODEL_CACHE)
    zip_file = zip_path + ".zip"
    print(f"   📦 Model zip: {zip_file}  ({os.path.getsize(zip_file)/1e6:.1f} MB)")
    files.download(zip_file)
    print(f"   ⬇️  {zip_file}")
else:
    print("   ⚠️  Model cache not found. Run Cell 2 first.")

print("\n✅ All downloads complete!")
print("💡 To reuse the model locally without re-downloading:")
print("   Place the .pt files in ~/.cache/whisper/")
print("   Then whisper.load_model('medium') will load from cache.")
