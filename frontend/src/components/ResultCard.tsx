import { motion } from 'framer-motion'
import { Download } from 'lucide-react'
import ConfidenceGauge from './ConfidenceGauge'
import type { AnalysisResult } from '../api/client'

interface Props { result: AnalysisResult; filename: string }

export default function ResultCard({ result, filename }: Props) {
  const downloadReport = () => {
    const report = { filename, generated_at: new Date().toISOString(), ...result }
    const blob = new Blob([JSON.stringify(report, null, 2)], { type: 'application/json' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = `voiceshield_report_${filename || 'analysis'}.json`
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <motion.div
      className="card p-6"
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.4 }}
    >
      <div className="mb-4 flex items-start justify-between">
        <div>
          <p className="text-xs uppercase tracking-wide opacity-50">Verdict</p>
          <p className="truncate text-sm opacity-70" title={filename}>{filename}</p>
        </div>
        <button onClick={downloadReport}
          className="btn-press flex items-center gap-1 rounded-lg border border-black/10 px-3 py-1.5 text-xs dark:border-white/10">
          <Download size={14} /> JSON
        </button>
      </div>

      <ConfidenceGauge result={result.result} confidence={result.confidence} />

      <dl className="mt-6 grid grid-cols-2 gap-3 text-sm">
        <Stat label="Processing" value={`${result.processing_time_ms.toFixed(0)} ms`} />
        <Stat label="Model" value={result.model_version} />
        {result.perplexity !== undefined && result.perplexity >= 0 && (
          <Stat label="Perplexity" value={result.perplexity.toFixed(1)} />
        )}
        {result.burstiness !== undefined && (
          <Stat label="Burstiness" value={result.burstiness.toFixed(2)} />
        )}
        {result.frame_count !== undefined && result.frame_count > 0 && (
          <Stat label="Frames" value={`${result.sampled_frames}/${result.frame_count}`} />
        )}
        {result.metadata?.duration_seconds !== undefined && (
          <Stat label="Duration" value={`${result.metadata.duration_seconds as number}s`} />
        )}
        {result.metadata?.sample_rate !== undefined && (
          <Stat label="Sample rate" value={`${((result.metadata.sample_rate as number) / 1000).toFixed(1)} kHz`} />
        )}
      </dl>

      {(result.model_version || '').includes('untrained') && (
        <p className="mt-4 rounded-lg bg-warning/10 p-3 text-xs text-warning">
          This modality is running an untrained baseline. Train a model in the
          Admin console for reliable verdicts — the score above is illustrative.
        </p>
      )}
    </motion.div>
  )
}

function Stat({ label, value }: { label: string; value: string }) {
  return (
    <div className="rounded-lg bg-black/[0.03] p-3 dark:bg-white/[0.04]">
      <dt className="text-xs opacity-50">{label}</dt>
      <dd className="mt-0.5 truncate font-medium" title={value}>{value}</dd>
    </div>
  )
}
