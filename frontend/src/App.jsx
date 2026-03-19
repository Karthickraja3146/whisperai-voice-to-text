import { useState, useRef, useEffect } from 'react'
import {
  Mic, Upload, Youtube, Square, Copy, Check, CheckCircle, AlertTriangle,
  Languages, FileText, Subtitles, FileJson,
  Trash2, Package, Globe, BarChart2, Clock
} from 'lucide-react'

const API = 'http://localhost:8000'

// ── Helper: format seconds ───────────────────────────────────
function fmtTime(s) {
  const m = Math.floor(s / 60), sec = Math.floor(s % 60)
  return `${String(m).padStart(2,'0')}:${String(sec).padStart(2,'0')}`
}

// ── CopyButton ───────────────────────────────────────────────
function CopyButton({ text }) {
  const [copied, setCopied] = useState(false)
  const copy = async () => {
    await navigator.clipboard.writeText(text)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }
  return (
    <button className={`copy-btn ${copied ? 'copied' : ''}`} onClick={copy} title="Copy to clipboard">
      {copied ? <Check size={14} /> : <Copy size={14} />}
      {copied ? 'Copied!' : 'Copy'}
    </button>
  )
}

// ── RecordPanel ──────────────────────────────────────────────
function RecordPanel({ onAudioReady }) {
  const [recording, setRecording] = useState(false)
  const [elapsed, setElapsed]     = useState(0)
  const [audioUrl, setAudioUrl]   = useState(null)
  const [audioBlob, setAudioBlob] = useState(null)
  const mediaRef   = useRef(null)
  const chunksRef  = useRef([])
  const timerRef   = useRef(null)

  const startRecording = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      mediaRef.current = recorder
      chunksRef.current = []
      recorder.ondataavailable = e => { if (e.data.size > 0) chunksRef.current.push(e.data) }
      recorder.onstop = () => {
        stream.getTracks().forEach(t => t.stop())
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' })
        const url  = URL.createObjectURL(blob)
        setAudioUrl(url)
        setAudioBlob(blob)
        onAudioReady(blob, 'recording.webm')
      }
      recorder.start()
      setRecording(true)
      setElapsed(0)
      timerRef.current = setInterval(() => setElapsed(p => p + 1), 1000)
    } catch (e) {
      alert('Microphone access denied: ' + e.message)
    }
  }

  const stopRecording = () => {
    clearInterval(timerRef.current)
    mediaRef.current?.stop()
    setRecording(false)
  }

  return (
    <div className="record-area glass">
      <div className="record-btn-wrap">
        {recording && <div className="record-ring" />}
        {recording && <div className="record-ring" style={{ animationDelay: '0.5s' }} />}
        <button
          id="record-btn"
          className={`record-main-btn ${recording ? 'recording' : ''}`}
          onClick={recording ? stopRecording : startRecording}
          title={recording ? 'Stop recording' : 'Start recording'}
        >
          {recording ? <Square size={32} /> : <Mic size={32} />}
        </button>
      </div>

      {recording ? (
        <div>
          <div className="record-label">Recording… tap stop when done</div>
          <div className="record-timer">{fmtTime(elapsed)}</div>
          <div className="audio-waves">
            {[12,20,10,26,8,18,14].map((h,i) => (
              <div key={i} className="wave-bar" style={{ height: `${h}px` }} />
            ))}
          </div>
        </div>
      ) : (
        <div className="record-label">
          {audioUrl
            ? <span style={{display:'flex',alignItems:'center',gap:6,justifyContent:'center',color:'var(--accent)'}}><CheckCircle size={18}/>Recording ready — hit Transcribe below</span>
            : 'Click to start recording'}
        </div>
      )}

      {audioUrl && !recording && (
        <div className="audio-preview">
          <audio controls src={audioUrl} />
        </div>
      )}
    </div>
  )
}

// ── UploadPanel ──────────────────────────────────────────────
function UploadPanel({ onFileReady }) {
  const [dragging, setDragging] = useState(false)
  const [fileName, setFileName] = useState(null)

  const handleFile = f => {
    if (!f) return
    setFileName(f.name)
    onFileReady(f, f.name)
  }

  return (
    <div className="upload-area glass">
      <div
        className={`drop-zone ${dragging ? 'drag-over' : ''}`}
        onDragOver={e => { e.preventDefault(); setDragging(true) }}
        onDragLeave={() => setDragging(false)}
        onDrop={e => { e.preventDefault(); setDragging(false); handleFile(e.dataTransfer.files[0]) }}
      >
        <input
          id="file-input"
          type="file"
          accept="audio/*,video/*,.mp3,.wav,.m4a,.flac,.ogg,.webm,.mp4,.mkv"
          onChange={e => handleFile(e.target.files[0])}
        />
        <div className="drop-icon"><Upload size={40} strokeWidth={1.5} /></div>
        <div className="drop-text">Drop audio / video file here</div>
        <div className="drop-sub">MP3, WAV, M4A, FLAC, OGG, WEBM, MP4, MKV</div>
      </div>
      {fileName && (
        <div className="file-chosen">
          <Upload size={15} /> {fileName}
        </div>
      )}
    </div>
  )
}

// ── YouTubePanel ─────────────────────────────────────────────
function YouTubePanel({ onSubmit, loading }) {
  const [url, setUrl] = useState('')
  return (
    <div className="youtube-area glass">
      <div className="yt-header">
        <span className="yt-icon" style={{color:'#ff0000'}}><Youtube size={32} /></span>
        <div>
          <div style={{ fontWeight: 600 }}>YouTube Audio</div>
          <div style={{ fontSize: '0.8rem', color: 'var(--text-muted)' }}>
            Paste any YouTube video URL
          </div>
        </div>
      </div>
      <div className="yt-form">
        <input
          id="yt-url-input"
          className="yt-input"
          type="url"
          placeholder="https://www.youtube.com/watch?v=..."
          value={url}
          onChange={e => setUrl(e.target.value)}
          onKeyDown={e => e.key === 'Enter' && url && onSubmit(url)}
        />
        <button
          id="yt-go-btn"
          className="btn btn-danger"
          disabled={!url || loading}
          onClick={() => onSubmit(url)}
        >
          {loading ? <span className="spinner" /> : <Youtube size={16} />}
          {loading ? 'Processing…' : 'Fetch & Transcribe'}
        </button>
      </div>
    </div>
  )
}

// ── TranslateSection ─────────────────────────────────────────
function TranslateSection({ englishText, languages, onTranslate, translating, translation }) {
  const [targetLang, setTargetLang] = useState('ta')

  return (
    <div className="translate-section glass">
      <div className="translate-header">
        <Languages size={20} />
        <h3>Translate to Any Language</h3>
      </div>
      <div className="lang-selector-row">
        <select
          id="lang-select"
          className="lang-select"
          value={targetLang}
          onChange={e => setTargetLang(e.target.value)}
        >
          {Object.entries(languages).map(([code, name]) => (
            <option key={code} value={code}>{name} ({code})</option>
          ))}
        </select>
        <button
          id="translate-btn"
          className="btn btn-secondary"
          onClick={() => onTranslate(englishText, targetLang)}
          disabled={translating || !englishText}
        >
          {translating ? <span className="spinner" /> : <Globe size={16} />}
          {translating ? 'Translating…' : 'Translate'}
        </button>
      </div>

      {translation && (
        <div style={{ marginTop: '1.2rem' }}>
          <div className="result-card-header">
            <div className="result-card-title">
              <span className="badge badge-cyan">{languages[translation.target_lang] || translation.target_lang}</span>
              Translation
            </div>
            <CopyButton text={translation.translated} />
          </div>
          <div className="result-text">{translation.translated}</div>
        </div>
      )}
    </div>
  )
}

// ── ResultsPanel ─────────────────────────────────────────────
function ResultsPanel({ result, languages, exportLinks, onExport, exporting }) {
  if (!result) return null
  const { transcript, language, language_conf, top5_languages = [], segments = [], elapsed_seconds, title } = result

  return (
    <div className="results-section">
      {/* Stats */}
      <div className="stats-row">
        {language && (
          <div className="stat-chip">
            <Globe size={14} /> Detected: <strong style={{ marginLeft: 4 }}>{language.toUpperCase()}</strong>
            {language_conf && <span style={{ color: 'var(--accent2)', marginLeft: 4 }}>{language_conf}%</span>}
          </div>
        )}
        {elapsed_seconds && (
          <div className="stat-chip"><Clock size={14} /> Processed in <strong style={{ marginLeft: 4 }}>{elapsed_seconds}s</strong></div>
        )}
        {segments.length > 0 && (
          <div className="stat-chip"><FileText size={14} /> <strong style={{ marginLeft: 4 }}>{segments.length}</strong> segments</div>
        )}
        {title && (
          <div className="stat-chip">🎬 <strong style={{ marginLeft: 4 }}>{title.slice(0, 40)}{title.length > 40 ? '…' : ''}</strong></div>
        )}
      </div>

      {/* Language confidence */}
      {top5_languages.length > 0 && (
        <div className="result-card glass">
          <div className="result-card-title" style={{ marginBottom: '0.5rem' }}>
            <BarChart2 size={18} /> Language Detection
          </div>
          <div className="lang-bars">
            {top5_languages.map(({ lang, prob }) => (
              <div key={lang} className="lang-bar-row">
                <span className="lang-bar-label">{lang}</span>
                <div className="lang-bar-track">
                  <div className="lang-bar-fill" style={{ width: `${prob}%` }} />
                </div>
                <span className="lang-bar-pct">{prob}%</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Transcript */}
      <div className="result-card glass">
        <div className="result-card-header">
          <div className="result-card-title">
            <FileText size={18} />
            <span className="badge badge-purple">Transcript</span>
            Original Speech
          </div>
          <CopyButton text={transcript} />
        </div>
        <div className="result-text">{transcript}</div>
      </div>

      {/* Segments */}
      {segments.length > 0 && (
        <div className="result-card glass">
          <div className="result-card-header">
            <div className="result-card-title">
              <Clock size={18} />
              <span className="badge badge-amber">Timestamps</span>
              Segment Timeline
            </div>
          </div>
          <div className="segments-list">
            {segments.map(seg => (
              <div key={seg.id} className="segment-item">
                <span className="segment-time">{fmtTime(seg.start)} → {fmtTime(seg.end)}</span>
                <span className="segment-text">{seg.text}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Export */}
      <div className="export-section glass">
        <div className="result-card-title" style={{ marginBottom: '0.3rem' }}>
          <Package size={18} /> Export Results
        </div>
        <div style={{ fontSize: '0.82rem', color: 'var(--text-muted)', marginBottom: '0.8rem' }}>
          Download your transcript as TXT, SRT subtitles, or full JSON
        </div>
        {!exportLinks ? (
          <button
            id="export-btn"
            className="btn btn-ghost"
            onClick={onExport}
            disabled={exporting}
          >
            {exporting ? <span className="spinner" /> : <Package size={16} />}
            {exporting ? 'Preparing…' : 'Prepare Downloads'}
          </button>
        ) : (
          <div className="export-btns">
            <a className="export-btn txt" href={`${API}${exportLinks.txt}`} download><FileText size={15}/> TXT</a>
            <a className="export-btn srt" href={`${API}${exportLinks.srt}`} download><Subtitles size={15}/> SRT</a>
            <a className="export-btn json" href={`${API}${exportLinks.json}`} download><FileJson size={15}/> JSON</a>
          </div>
        )}
      </div>
    </div>
  )
}

// ── Main App ─────────────────────────────────────────────────
export default function App() {
  const [mode, setMode]               = useState('record')   // 'record' | 'upload' | 'youtube'
  const [audioBlob, setAudioBlob]     = useState(null)
  const [audioName, setAudioName]     = useState(null)
  const [languages, setLanguages]     = useState({})
  const [langsLoaded, setLangsLoaded] = useState(false)
  const [result, setResult]           = useState(null)
  const [translation, setTranslation] = useState(null)
  const [exportLinks, setExportLinks] = useState(null)
  const [loading, setLoading]         = useState(false)
  const [translating, setTranslating] = useState(false)
  const [exporting, setExporting]     = useState(false)
  const [progress, setProgress]       = useState(0)
  const [progressMsg, setProgressMsg] = useState('')
  const [error, setError]             = useState(null)
  const [serverOk, setServerOk]       = useState('checking')

  // Load languages on first render
  useEffect(() => {
    fetch(`${API}/api/languages`)
      .then(r => r.json())
      .then(data => { setLanguages(data); setLangsLoaded(true); setServerOk('ok') })
      .catch(() => setServerOk('error'))
  }, [])

  const handleAudioReady = (blob, name) => {
    setAudioBlob(blob)
    setAudioName(name)
    setResult(null)
    setTranslation(null)
    setExportLinks(null)
    setError(null)
  }

  const transcribe = async () => {
    if (!audioBlob) return
    setLoading(true)
    setError(null)
    setResult(null)
    setTranslation(null)
    setExportLinks(null)
    setProgress(15)
    setProgressMsg('Uploading audio…')

    const form = new FormData()
    form.append('file', audioBlob, audioName)

    try {
      setProgress(40)
      setProgressMsg('Transcribing with Whisper…')
      const res = await fetch(`${API}/api/transcribe`, { method: 'POST', body: form })
      if (!res.ok) { const j = await res.json(); throw new Error(j.detail || 'Transcription failed') }
      const data = await res.json()
      setProgress(100)
      setProgressMsg('Done!')
      setResult(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
      setTimeout(() => setProgress(0), 1200)
    }
  }

  const handleYoutube = async (url) => {
    setLoading(true)
    setError(null)
    setResult(null)
    setTranslation(null)
    setExportLinks(null)
    setProgress(20)
    setProgressMsg('Downloading from YouTube…')

    const form = new FormData()
    form.append('url', url)

    try {
      setProgress(50)
      setProgressMsg('Transcribing audio…')
      const res = await fetch(`${API}/api/youtube`, { method: 'POST', body: form })
      if (!res.ok) { const j = await res.json(); throw new Error(j.detail || 'YouTube transcription failed') }
      const data = await res.json()
      setProgress(100)
      setProgressMsg('Done!')
      setResult(data)
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
      setTimeout(() => setProgress(0), 1200)
    }
  }

  const handleTranslate = async (text, targetLang) => {
    setTranslating(true)
    const form = new FormData()
    form.append('text', text)
    form.append('target_lang', targetLang)
    try {
      const res = await fetch(`${API}/api/translate`, { method: 'POST', body: form })
      if (!res.ok) { const j = await res.json(); throw new Error(j.detail) }
      setTranslation(await res.json())
    } catch (e) {
      setError(e.message)
    } finally {
      setTranslating(false)
    }
  }

  const handleExport = async () => {
    if (!result) return
    setExporting(true)
    const form = new FormData()
    form.append('transcript', result.transcript)
    form.append('segments_json', JSON.stringify(result.segments))
    if (translation) {
      form.append('target_lang', translation.target_lang)
      form.append('target_text', translation.translated)
    }
    try {
      const res = await fetch(`${API}/api/export`, { method: 'POST', body: form })
      if (!res.ok) throw new Error('Export failed')
      setExportLinks(await res.json())
    } catch (e) {
      setError(e.message)
    } finally {
      setExporting(false)
    }
  }

  const canTranscribe = mode !== 'youtube' && audioBlob
  const statusLabel = serverOk === 'ok' ? 'Backend Connected' : serverOk === 'error' ? 'Backend Offline' : 'Connecting…'

  return (
    <div className="app">
      {/* Navbar */}
      <nav className="navbar">
        <div className="nav-brand">
          <div className="nav-logo">🎙️</div>
          <div>
            <div className="nav-title">Whisper AI</div>
            <div className="nav-subtitle">OpenAI Medium Model</div>
          </div>
        </div>
        <div className="nav-status">
          <div className={`status-dot ${serverOk === 'ok' ? '' : serverOk === 'error' ? 'error' : 'loading'}`} />
          {statusLabel}
        </div>
      </nav>

      {/* Main */}
      <main className="main">
        {/* Hero */}
        <div className="hero">
          <h1>Transcribe & <span>Translate</span><br />Any Audio or Video</h1>
          <p>Powered by OpenAI Whisper Medium — record live, upload a file, or paste a YouTube link.</p>
        </div>

        {/* Mode Tabs */}
        <div className="input-modes">
          <button id="tab-record"  className={`mode-tab ${mode === 'record'  ? 'active' : ''}`} onClick={() => setMode('record')}>
            <Mic size={17}/> Live Record
          </button>
          <button id="tab-upload"  className={`mode-tab ${mode === 'upload'  ? 'active' : ''}`} onClick={() => setMode('upload')}>
            <Upload size={17}/> Upload File
          </button>
          <button id="tab-youtube" className={`mode-tab ${mode === 'youtube' ? 'active' : ''}`} onClick={() => setMode('youtube')}>
            <Youtube size={17}/> YouTube URL
          </button>
        </div>

        {/* Input Panel */}
        <div className="input-panel">
          {mode === 'record'  && <RecordPanel  onAudioReady={handleAudioReady} />}
          {mode === 'upload'  && <UploadPanel  onFileReady={handleAudioReady} />}
          {mode === 'youtube' && <YouTubePanel onSubmit={handleYoutube} loading={loading} />}
        </div>

        {/* Actions (for record + upload modes) */}
        {mode !== 'youtube' && (
          <div className="actions">
            <button
              id="transcribe-btn"
              className="btn btn-primary"
              onClick={transcribe}
              disabled={loading || !canTranscribe}
            >
              {loading ? <span className="spinner" /> : <FileText size={16}/>}
              {loading ? 'Transcribing…' : 'Transcribe'}
            </button>
            {result && (
              <button className="btn btn-ghost" onClick={() => { setResult(null); setTranslation(null); setExportLinks(null) }}>
                <Trash2 size={16}/> Clear
              </button>
            )}
          </div>
        )}

        {/* Progress Bar */}
        {progress > 0 && (
          <div className="progress-bar-wrap">
            <div className="progress-label">
              <span>{progressMsg}</span>
              <span>{progress}%</span>
            </div>
            <div className="progress-bar-bg">
              <div className="progress-bar-fill" style={{ width: `${progress}%` }} />
            </div>
          </div>
        )}

        {/* Error */}
        {error && (
          <div className="error-banner">
            <AlertTriangle size={18} style={{flexShrink:0}} />
            <div><strong>Error:</strong> {error}</div>
          </div>
        )}

        {/* Results */}
        <ResultsPanel
          result={result}
          languages={languages}
          exportLinks={exportLinks}
          onExport={handleExport}
          exporting={exporting}
        />

        {/* Translation */}
        {result?.transcript && langsLoaded && (
          <>
            <div className="divider" />
            <TranslateSection
              englishText={result.transcript}
              languages={languages}
              onTranslate={handleTranslate}
              translating={translating}
              translation={translation}
            />
          </>
        )}
      </main>
    </div>
  )
}
