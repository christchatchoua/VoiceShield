import { useEffect, useRef, useState } from 'react'
import WaveSurfer from 'wavesurfer.js'
// @ts-ignore - plugin ships without bundled type declarations
import Spectrogram from 'wavesurfer.js/dist/plugins/spectrogram.esm.js'
import { Play, Pause } from 'lucide-react'
import { useTheme } from '../context/ThemeContext'

interface Props { file: File }

/** Scrubbable waveform + spectrogram via WaveSurfer.js (Playbook section 5). */
export default function AudioWaveform({ file }: Props) {
  const waveRef = useRef<HTMLDivElement>(null)
  const specRef = useRef<HTMLDivElement>(null)
  const wsRef = useRef<WaveSurfer | null>(null)
  const { theme } = useTheme()
  const [playing, setPlaying] = useState(false)
  const [time, setTime] = useState(0)
  const [duration, setDuration] = useState(0)

  useEffect(() => {
    if (!waveRef.current) return
    const url = URL.createObjectURL(file)

    const ws = WaveSurfer.create({
      container: waveRef.current,
      waveColor: theme === 'dark' ? '#3a4658' : '#bcd3e8',
      progressColor: '#00B4D8',
      cursorColor: '#0096C7',
      height: 96,
      barWidth: 2,
      barGap: 1,
      barRadius: 2,
      url,
    })

    if (specRef.current) {
      ws.registerPlugin(
        Spectrogram.create({
          container: specRef.current,
          labels: true,
          height: 160,
        })
      )
    }

    ws.on('ready', () => setDuration(ws.getDuration()))
    ws.on('timeupdate', (t: number) => setTime(t))
    ws.on('play', () => setPlaying(true))
    ws.on('pause', () => setPlaying(false))
    ws.on('finish', () => setPlaying(false))

    wsRef.current = ws
    return () => {
      ws.destroy()
      URL.revokeObjectURL(url)
    }
  }, [file, theme])

  const fmt = (s: number) =>
    `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`

  return (
    <div className="card p-5">
      <div className="mb-3 flex items-center justify-between">
        <div className="flex items-center gap-3">
          <button
            onClick={() => wsRef.current?.playPause()}
            className="btn-press flex h-10 w-10 items-center justify-center rounded-full bg-accent text-white shadow-soft">
            {playing ? <Pause size={18} /> : <Play size={18} />}
          </button>
          <span className="font-mono text-sm opacity-70">
            {fmt(time)} / {fmt(duration)}
          </span>
        </div>
        <span className="text-xs uppercase tracking-wide opacity-50">
          Time-domain waveform
        </span>
      </div>
      <div ref={waveRef} />
      <p className="mb-1 mt-5 text-xs uppercase tracking-wide opacity-50">
        Spectral frequency map
      </p>
      <div ref={specRef} />
      <p className="mt-3 text-xs opacity-60">
        Click anywhere on the waveform to scrub. Deepfakes often lack natural
        high-frequency detail or show banding artifacts in the spectrogram.
      </p>
    </div>
  )
}
