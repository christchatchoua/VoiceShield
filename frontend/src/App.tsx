import { useEffect, useState } from 'react'
import { motion } from 'framer-motion'
import { Shield, Sun, Moon, ScanSearch, Settings } from 'lucide-react'
import { useTheme } from './context/ThemeContext'
import Analyze from './pages/Analyze'
import AdminConsole from './pages/AdminConsole'
import { getPublicStats } from './api/client'

type View = 'analyze' | 'admin'

export default function App() {
  const { theme, toggle } = useTheme()
  const [view, setView] = useState<View>('analyze')
  const [stats, setStats] = useState<{ total_analyses: number; api_version: string } | null>(null)

  useEffect(() => {
    getPublicStats().then(setStats).catch(() => {})
  }, [view])

  return (
    <div className="min-h-screen bg-[#f6f9fc] text-ink dark:bg-ink dark:text-zinc-100">
      {/* Header */}
      <header className="ambient relative border-b border-black/5 dark:border-white/10">
        <div className="relative z-10 mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <div className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent/10">
              <Shield className="text-accent" size={22} />
            </div>
            <div>
              <h1 className="text-lg font-bold leading-tight">VoiceShield Enterprise</h1>
              <p className="text-xs opacity-60">Multimodal deepfake detection</p>
            </div>
          </div>

          <nav className="flex items-center gap-2">
            <NavBtn active={view === 'analyze'} onClick={() => setView('analyze')} icon={ScanSearch} label="Analyze" />
            <NavBtn active={view === 'admin'} onClick={() => setView('admin')} icon={Settings} label="Admin" />
            <button onClick={toggle}
              className="btn-press ml-2 flex h-9 w-9 items-center justify-center rounded-lg border border-black/10 dark:border-white/10"
              title="Toggle theme">
              {theme === 'dark' ? <Sun size={18} /> : <Moon size={18} />}
            </button>
          </nav>
        </div>

        {view === 'analyze' && (
          <div className="relative z-10 mx-auto max-w-6xl px-6 pb-10 pt-4">
            <motion.h2 initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }}
              className="text-3xl font-bold tracking-tight md:text-4xl">
              Is it real, or synthetic?
            </motion.h2>
            <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.15 }}
              className="mt-2 max-w-xl opacity-70">
              Upload audio, an image, video, or paste text. VoiceShield returns an
              authenticity verdict with a calibrated confidence score and forensic detail.
            </motion.p>
            {stats && (
              <p className="mt-4 text-xs opacity-50">
                {stats.total_analyses.toLocaleString()} analyses processed · API v{stats.api_version}
              </p>
            )}
          </div>
        )}
      </header>

      <main>
        {view === 'analyze' ? <Analyze /> : <AdminConsole />}
      </main>

      <footer className="border-t border-black/5 py-8 text-center text-xs opacity-50 dark:border-white/10">
        VoiceShield Enterprise · built to the UI/UX Playbook spacing, shadow & color system
      </footer>
    </div>
  )
}

function NavBtn({ active, onClick, icon: Icon, label }:
  { active: boolean; onClick: () => void; icon: any; label: string }) {
  return (
    <button onClick={onClick}
      className={`btn-press flex items-center gap-2 rounded-lg px-3 py-2 text-sm font-medium ${
        active ? 'bg-accent text-white shadow-soft' : 'hover:bg-black/5 dark:hover:bg-white/5'
      }`}>
      <Icon size={16} /> {label}
    </button>
  )
}
