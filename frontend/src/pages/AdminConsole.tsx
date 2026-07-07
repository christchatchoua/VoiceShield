import { useEffect, useRef, useState } from 'react'
import {
  LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer, CartesianGrid,
} from 'recharts'
import { Play, Square, RotateCcw, Cpu, AlertTriangle } from 'lucide-react'
import Login from './Login'
import {
  isLoggedIn, logout, startTraining, abortTraining, rollback,
  getCheckpoints, getSystemStats, WS_BASE,
} from '../api/client'

interface JobState {
  job_id: string; modality: string; status: string; progress: number
  total_samples: number; processed_samples: number
  current_accuracy: number | null; current_loss: number | null
  flagged_samples: number; samples_per_second: number | null
  eta_seconds: number | null; error_message: string | null
}

export default function AdminConsole() {
  const [authed, setAuthed] = useState(isLoggedIn())
  const [modality, setModality] = useState('audio')
  const [job, setJob] = useState<JobState | null>(null)
  const [series, setSeries] = useState<{ t: number; acc?: number; loss?: number }[]>([])
  const [stats, setStats] = useState<any>(null)
  const [checkpoints, setCheckpoints] = useState<any[]>([])
  const [msg, setMsg] = useState<string | null>(null)
  const wsRef = useRef<WebSocket | null>(null)

  const refresh = async () => {
    try {
      setStats(await getSystemStats())
      setCheckpoints(await getCheckpoints())
    } catch { /* token expired / offline */ }
  }

  useEffect(() => { if (authed) refresh() }, [authed])

  const begin = async () => {
    setMsg(null); setSeries([])
    try {
      const res = await startTraining(modality)
      if (res.error) { setMsg(res.error); return }
      openSocket(res.job_id)
    } catch (e: any) {
      setMsg(e?.response?.data?.detail || 'Could not start training.')
    }
  }

  const openSocket = (jobId: string) => {
    wsRef.current?.close()
    const ws = new WebSocket(`${WS_BASE}/ws/training/${jobId}`)
    wsRef.current = ws
    ws.onmessage = (ev) => {
      const data = JSON.parse(ev.data) as JobState & { error?: string }
      if ((data as any).error) return
      setJob(data)
      setSeries((prev) => [
        ...prev,
        {
          t: data.processed_samples,
          acc: data.current_accuracy ?? undefined,
          loss: data.current_loss ?? undefined,
        },
      ])
      if (['completed', 'failed', 'aborted'].includes(data.status)) {
        ws.close()
        refresh()
      }
    }
    ws.onerror = () => setMsg('Telemetry socket error.')
  }

  const stop = async () => { if (job) { await abortTraining(job.job_id); } }

  const doRollback = async (target?: string) => {
    setMsg(null)
    try {
      const res = await rollback(modality, target)
      setMsg(res.message)
      refresh()
    } catch (e: any) {
      setMsg(e?.response?.data?.detail || 'Rollback failed.')
    }
  }

  useEffect(() => () => wsRef.current?.close(), [])

  if (!authed) return <Login onSuccess={() => setAuthed(true)} />

  const pct = job ? Math.round(job.progress * 100) : 0
  const running = job && ['running', 'pending', 'aborting'].includes(job.status)

  return (
    <div className="mx-auto max-w-6xl px-6 py-8">
      <div className="mb-6 flex items-center justify-between">
        <div>
          <h2 className="text-2xl font-bold">MLOps console</h2>
          <p className="text-sm opacity-60">Training telemetry, checkpoints & fail-safe rollback</p>
        </div>
        <button onClick={() => { logout(); setAuthed(false) }}
          className="btn-press rounded-lg border border-black/10 px-3 py-1.5 text-sm dark:border-white/10">
          Sign out
        </button>
      </div>

      {msg && <div className="card mb-6 p-3 text-sm">{msg}</div>}

      {/* System stats */}
      {stats && (
        <div className="mb-6 grid grid-cols-2 gap-4 md:grid-cols-4">
          <StatCard label="Total analyses" value={stats.total_analyses} />
          <StatCard label="Authentic" value={stats.authentic} tone="text-success" />
          <StatCard label="Deepfake" value={stats.deepfake} tone="text-danger" />
          <StatCard label="Uncertain" value={stats.uncertain} tone="text-warning" />
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        {/* Training control */}
        <div className="card p-6">
          <h3 className="mb-4 flex items-center gap-2 text-lg font-semibold">
            <Cpu size={18} /> Train a model
          </h3>
          <div className="flex items-center gap-3">
            <select value={modality} onChange={(e) => setModality(e.target.value)}
              disabled={!!running}
              className="rounded-lg border border-black/10 bg-transparent px-3 py-2 text-sm dark:border-white/10">
              <option value="audio">Audio (MFCC + Random Forest)</option>
              <option value="image">Image (ResNet-18)</option>
              <option value="video">Video (frame ResNet-18)</option>
            </select>
            {!running ? (
              <button onClick={begin}
                className="btn-press flex items-center gap-2 rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-white">
                <Play size={16} /> Start
              </button>
            ) : (
              <button onClick={stop}
                className="btn-press flex items-center gap-2 rounded-lg bg-danger px-4 py-2 text-sm font-semibold text-white">
                <Square size={16} /> Abort
              </button>
            )}
          </div>
          <p className="mt-3 text-xs opacity-50">
            Reads <code>backend/data/{'{modality}'}/{'{real,fake}'}</code>. Place your
            unzipped datasets there first (see README).
          </p>

          {/* Live telemetry */}
          {job && (
            <div className="mt-6 space-y-3">
              <div className="flex items-center justify-between text-sm">
                <span className="font-medium">Status: <span className="text-accent">{job.status}</span></span>
                <span className="opacity-60">{job.processed_samples}/{job.total_samples} assimilated</span>
              </div>
              <div className="h-2 w-full overflow-hidden rounded-full bg-black/10 dark:bg-white/10">
                <div className="h-full rounded-full bg-accent transition-all" style={{ width: `${pct}%` }} />
              </div>
              <div className="grid grid-cols-3 gap-3 text-center text-xs">
                <Mini label="Accuracy" value={job.current_accuracy != null ? `${(job.current_accuracy * 100).toFixed(1)}%` : '—'} />
                <Mini label="Loss" value={job.current_loss != null ? job.current_loss.toFixed(3) : '—'} />
                <Mini label="Flagged" value={String(job.flagged_samples)} tone={job.flagged_samples > 0 ? 'text-warning' : ''} />
                <Mini label="Samples/s" value={job.samples_per_second != null ? job.samples_per_second.toFixed(1) : '—'} />
                <Mini label="ETA" value={job.eta_seconds != null ? `${job.eta_seconds.toFixed(0)}s` : '—'} />
                <Mini label="Progress" value={`${pct}%`} />
              </div>
              {job.error_message && (
                <p className="flex items-center gap-1 text-xs text-danger">
                  <AlertTriangle size={13} /> {job.error_message}
                </p>
              )}
            </div>
          )}
        </div>

        {/* Live curves */}
        <div className="card p-6">
          <h3 className="mb-4 text-lg font-semibold">Live training curve</h3>
          {series.length > 1 ? (
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={series}>
                <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
                <XAxis dataKey="t" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="acc" name="Accuracy" stroke="#22c55e" dot={false} isAnimationActive={false} />
                <Line type="monotone" dataKey="loss" name="Loss" stroke="#ef4444" dot={false} isAnimationActive={false} />
              </LineChart>
            </ResponsiveContainer>
          ) : (
            <div className="flex h-[240px] items-center justify-center text-sm opacity-50">
              Curves appear once a training run streams telemetry.
            </div>
          )}
        </div>
      </div>

      {/* Checkpoints + rollback */}
      <div className="card mt-6 p-6">
        <div className="mb-4 flex items-center justify-between">
          <h3 className="flex items-center gap-2 text-lg font-semibold">
            <RotateCcw size={18} /> Checkpoints & rollback
          </h3>
          <button onClick={() => doRollback()}
            className="btn-press rounded-lg border border-danger/40 px-3 py-1.5 text-sm text-danger">
            Roll back {modality} to last stable
          </button>
        </div>
        {checkpoints.length === 0 ? (
          <p className="py-6 text-center text-sm opacity-50">
            No checkpoints yet — train a model to create one.
          </p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-black/10 text-xs uppercase opacity-50 dark:border-white/10">
                <tr>
                  <th className="py-2 pr-4">Version</th>
                  <th className="py-2 pr-4">Modality</th>
                  <th className="py-2 pr-4">Accuracy</th>
                  <th className="py-2 pr-4">Active</th>
                  <th className="py-2 pr-4"></th>
                </tr>
              </thead>
              <tbody>
                {checkpoints.map((c) => (
                  <tr key={c.version} className="border-b border-black/5 dark:border-white/5">
                    <td className="py-2 pr-4 font-mono text-xs">{c.version}</td>
                    <td className="py-2 pr-4">{c.modality}</td>
                    <td className="py-2 pr-4">{c.accuracy != null ? `${(c.accuracy * 100).toFixed(1)}%` : '—'}</td>
                    <td className="py-2 pr-4">{c.is_active ? <span className="text-success">● active</span> : ''}</td>
                    <td className="py-2 pr-4">
                      {!c.is_active && (
                        <button onClick={() => doRollback(c.version)}
                          className="rounded-md border border-black/10 px-2 py-1 text-xs dark:border-white/10">
                          Activate
                        </button>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}

function StatCard({ label, value, tone = '' }: { label: string; value: any; tone?: string }) {
  return (
    <div className="card p-4">
      <p className="text-xs opacity-50">{label}</p>
      <p className={`mt-1 text-2xl font-bold ${tone}`}>{value ?? 0}</p>
    </div>
  )
}
function Mini({ label, value, tone = '' }: { label: string; value: string; tone?: string }) {
  return (
    <div className="rounded-lg bg-black/[0.03] p-2 dark:bg-white/[0.04]">
      <p className="opacity-50">{label}</p>
      <p className={`mt-0.5 font-semibold ${tone}`}>{value}</p>
    </div>
  )
}
