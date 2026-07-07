import { useState } from 'react'
import { Lock } from 'lucide-react'
import { login } from '../api/client'

export default function Login({ onSuccess }: { onSuccess: () => void }) {
  const [u, setU] = useState('')
  const [p, setP] = useState('')
  const [err, setErr] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)

  const submit = async () => {
    setBusy(true); setErr(null)
    try { await login(u, p); onSuccess() }
    catch { setErr('Invalid credentials.') }
    finally { setBusy(false) }
  }

  return (
    <div className="mx-auto max-w-sm px-6 py-16">
      <div className="card p-8">
        <div className="mb-6 flex flex-col items-center gap-2">
          <div className="flex h-12 w-12 items-center justify-center rounded-full bg-accent/10">
            <Lock className="text-accent" size={22} />
          </div>
          <h2 className="text-xl font-semibold">Admin console</h2>
          <p className="text-center text-xs opacity-60">
            Restricted — MLOps training, telemetry and rollback.
          </p>
        </div>
        <label className="mb-1 block text-xs opacity-60">Username</label>
        <input value={u} onChange={(e) => setU(e.target.value)}
          className="mb-4 w-full rounded-lg border border-black/10 bg-transparent px-3 py-2 text-sm outline-none focus:border-accent dark:border-white/10" />
        <label className="mb-1 block text-xs opacity-60">Password</label>
        <input type="password" value={p} onChange={(e) => setP(e.target.value)}
          onKeyDown={(e) => e.key === 'Enter' && submit()}
          className="mb-4 w-full rounded-lg border border-black/10 bg-transparent px-3 py-2 text-sm outline-none focus:border-accent dark:border-white/10" />
        {err && <p className="mb-3 text-xs text-danger">{err}</p>}
        <button onClick={submit} disabled={busy}
          className="btn-press w-full rounded-lg bg-accent py-2 text-sm font-semibold text-white disabled:opacity-50">
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <p className="mt-4 text-center text-[11px] opacity-40">
          Demo credentials: admin / voiceshield (change via .env)
        </p>
      </div>
    </div>
  )
}
