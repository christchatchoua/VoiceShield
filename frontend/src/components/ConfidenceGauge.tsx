import { motion } from 'framer-motion'

interface Props { result: string; confidence: number }

const COLOR: Record<string, string> = {
  AUTHENTIC: '#22c55e',
  DEEPFAKE: '#ef4444',
  UNCERTAIN: '#f59e0b',
}

export default function ConfidenceGauge({ result, confidence }: Props) {
  const color = COLOR[result] ?? '#f59e0b'
  const pct = Math.round(confidence * 100)
  const radius = 70
  const circumference = 2 * Math.PI * radius
  const offset = circumference * (1 - confidence)

  return (
    <div className="flex flex-col items-center gap-3">
      <div className="relative h-44 w-44">
        <svg className="h-44 w-44 -rotate-90" viewBox="0 0 160 160">
          <circle cx="80" cy="80" r={radius} fill="none"
            stroke="currentColor" className="text-black/10 dark:text-white/10" strokeWidth="12" />
          <motion.circle
            cx="80" cy="80" r={radius} fill="none" stroke={color} strokeWidth="12"
            strokeLinecap="round" strokeDasharray={circumference}
            initial={{ strokeDashoffset: circumference }}
            animate={{ strokeDashoffset: offset }}
            transition={{ duration: 1, ease: 'easeOut' }} />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <motion.span
            className="text-3xl font-bold"
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.3 }}>
            {pct}%
          </motion.span>
          <span className="text-xs uppercase tracking-wide opacity-60">confidence</span>
        </div>
      </div>
      <span className="rounded-full px-4 py-1 text-sm font-semibold"
        style={{ color, background: `${color}1a` }}>
        {result}
      </span>
    </div>
  )
}
