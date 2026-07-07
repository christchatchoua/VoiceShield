import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { AudioLines, Image as ImageIcon, Video, FileText, ScanSearch } from 'lucide-react'
import UploadZone from '../components/UploadZone'
import AudioWaveform from '../components/AudioWaveform'
import ResultCard from '../components/ResultCard'
import AuditTable from '../components/AuditTable'
import { analyzeFile, analyzeText, type AnalysisResult } from '../api/client'

type Tab = 'audio' | 'image' | 'video' | 'text'
const TABS: { id: Tab; label: string; icon: any }[] = [
  { id: 'audio', label: 'Audio', icon: AudioLines },
  { id: 'image', label: 'Image', icon: ImageIcon },
  { id: 'video', label: 'Video', icon: Video },
  { id: 'text', label: 'Text', icon: FileText },
]

export default function Analyze() {
  const [tab, setTab] = useState<Tab>('audio')
  const [file, setFile] = useState<File | null>(null)
  const [imgUrl, setImgUrl] = useState<string | null>(null)
  const [text, setText] = useState('')
  const [result, setResult] = useState<AnalysisResult | null>(null)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState<string | null>(null)

  const reset = () => { setFile(null); setImgUrl(null); setResult(null); setError(null) }

  const run = async (fn: () => Promise<AnalysisResult>) => {
    setBusy(true); setError(null); setResult(null)
    try { setResult(await fn()) }
    catch (e: any) {
      setError(e?.response?.data?.detail || 'Analysis failed. Is the backend running on :8000?')
    } finally { setBusy(false) }
  }

  const onFile = (f: File) => {
    setFile(f); setResult(null); setError(null)
    if (tab === 'image') setImgUrl(URL.createObjectURL(f))
    if (tab === 'audio') run(() => analyzeFile('audio', f))
    if (tab === 'image') run(() => analyzeFile('image', f))
    if (tab === 'video') run(() => analyzeFile('video', f))
  }

  return (
    <div className="mx-auto max-w-6xl px-6 py-8">
      {/* Tabs */}
      <div className="mb-8 flex flex-wrap gap-2">
        {TABS.map(({ id, label, icon: Icon }) => (
          <button key={id}
            onClick={() => { setTab(id); reset() }}
            className={`btn-press flex items-center gap-2 rounded-full px-4 py-2 text-sm font-medium ${
              tab === id ? 'bg-accent text-white shadow-soft' : 'border border-black/10 dark:border-white/10'
            }`}>
            <Icon size={16} /> {label}
          </button>
        ))}
      </div>

      <div className="grid gap-8 lg:grid-cols-2">
        {/* Left: input */}
        <div className="space-y-6">
          <AnimatePresence mode="wait">
            <motion.div key={tab}
              initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0 }}>
              {tab === 'audio' && (
                <UploadZone accept="audio/*" label="Drop an audio file"
                  hint="WAV, MP3, FLAC, OGG" onFile={onFile} disabled={busy} />
              )}
              {tab === 'image' && (
                <UploadZone accept="image/*" label="Drop an image"
                  hint="JPG, PNG, WEBP" onFile={onFile} disabled={busy} />
              )}
              {tab === 'video' && (
                <UploadZone accept="video/*" label="Drop a video"
                  hint="MP4, MOV, AVI, WEBM" onFile={onFile} disabled={busy} />
              )}
              {tab === 'text' && (
                <div className="card p-5">
                  <textarea value={text} onChange={(e) => setText(e.target.value)}
                    placeholder="Paste text to assess for AI generation (min ~20 characters)…"
                    className="h-48 w-full resize-none rounded-lg border border-black/10 bg-transparent p-3 text-sm outline-none focus:border-accent dark:border-white/10" />
                  <button disabled={busy || text.trim().length < 20}
                    onClick={() => run(() => analyzeText(text))}
                    className="btn-press mt-3 flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white disabled:opacity-50">
                    <ScanSearch size={16} /> Analyze text
                  </button>
                </div>
              )}
            </motion.div>
          </AnimatePresence>

          {tab === 'audio' && file && <AudioWaveform file={file} />}
          {tab === 'image' && imgUrl && (
            <div className="card overflow-hidden">
              <img src={imgUrl} alt="preview" className="max-h-80 w-full object-contain" />
            </div>
          )}
        </div>

        {/* Right: result */}
        <div>
          {busy && (
            <motion.div className="card flex h-64 items-center justify-center"
              animate={{ opacity: [0.5, 1, 0.5] }} transition={{ repeat: Infinity, duration: 1.4 }}>
              <p className="opacity-60">Analyzing…</p>
            </motion.div>
          )}
          {error && !busy && (
            <div className="card border-danger/30 p-6 text-sm text-danger">{error}</div>
          )}
          {result && !busy && (
            <ResultCard result={result} filename={file?.name || (tab === 'text' ? 'text input' : '')} />
          )}
          {!busy && !result && !error && (
            <div className="card flex h-64 items-center justify-center p-6 text-center text-sm opacity-50">
              Upload {tab === 'text' ? 'or paste text' : `a ${tab} file`} to see the authenticity verdict.
            </div>
          )}
        </div>
      </div>

      <div className="mt-10">
        <AuditTable />
      </div>
    </div>
  )
}
