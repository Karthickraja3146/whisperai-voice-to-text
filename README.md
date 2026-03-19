# whisperai-voice-to-text

A full-stack web application for transcribing and translating audio in 90+ languages, powered by OpenAI Whisper Medium.

---

## Tech Stack

| Layer | Technology |
|---|---|
| Speech-to-Text | OpenAI Whisper Medium |
| Translation | Deep Translator (Google Translate API) |
| YouTube Audio Extraction | yt-dlp |
| Backend | FastAPI with Uvicorn |
| Frontend | React with Vite |

---

## Features

- Live microphone recording with real-time waveform animation
- Upload audio or video files (MP3, WAV, M4A, FLAC, OGG, WEBM, MP4, MKV)
- Transcribe from a YouTube URL — audio is downloaded and processed automatically
- Transcription in the original language with timestamped segment breakdown
- Translation to 90+ languages
- Language detection with confidence scores
- Export results as TXT, SRT subtitles, or JSON

---

## Project Structure

```
Whisper/
├── medium.pt                  # Whisper model (download separately)
├── backend/
│   ├── main.py                # FastAPI server
│   ├── requirements.txt       # Python dependencies
│   └── start.sh               # Backend startup script
└── frontend/
    ├── src/
    │   ├── App.jsx            # React application
    │   └── index.css          # Styles
    ├── index.html
    └── vite.config.js
```

---

## Getting Started

### Prerequisites

- Python 3.10+
- Node.js 18+
- `medium.pt` model file — place in the root `Whisper/` folder

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

Open **http://localhost:5173**
