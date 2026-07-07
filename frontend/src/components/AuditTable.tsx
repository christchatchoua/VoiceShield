import { useEffect, useState } from 'react'
import { RefreshCw, FileDown } from 'lucide-react'
import { getAuditLogs, API_BASE, type AuditEntry } from '../api/client'

const RESULT_COLOR: Record<string, string> = {
  AUTHENTIC: 'text-success', DEEPFAKE: 'text-danger', UNCERTAIN: 'text-warning',
}

export default function AuditTable() {
  const [logs, setLogs] = useState<AuditEntry[]>([])
  const [modality, setModality] = useState('')
  const [loading, setLoading] = useState(false)

  const load = async () => {
    setLoading(true)
    try {
      const data = await getAuditLogs(modality || undefined)
      setLogs(data.logs)
    } catch { /* backend offline */ }
    finally { setLoading(false) }
  }

  useEffect(() => { load() }, [modality])

  return (
    <div className="card p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <h3 className="text-lg font-semibold">Audit log</h3>
        <div className="flex items-center gap-2">
          <select value={modality} onChange={(e) => setModality(e.target.value)}
            className="rounded-lg border border-black/10 bg-transparent px-3 py-1.5 text-sm dark:border-white/10">
            <option value="">All modalities</option>
            <option value="AUDIO">Audio</option>
            <option value="IMAGE">Image</option>
            <option value="VIDEO">Video</option>
            <option value="TEXT">Text</option>
          </select>
          <button onClick={load}
            className="btn-press flex items-center gap-1 rounded-lg border border-black/10 px-3 py-1.5 text-sm dark:border-white/10">
            <RefreshCw size={14} className={loading ? 'animate-spin' : ''} /> Refresh
          </button>
          <a href={`${API_BASE}/api/v1/audit/export${modality ? `?modality=${modality}` : ''}`}
            className="btn-press flex items-center gap-1 rounded-lg bg-accent px-3 py-1.5 text-sm text-white">
            <FileDown size={14} /> CSV
          </a>
        </div>
      </div>

      {logs.length === 0 ? (
        <p className="py-8 text-center text-sm opacity-50">No analyses recorded yet.</p>
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-sm">
            <thead className="border-b border-black/10 text-xs uppercase opacity-50 dark:border-white/10">
              <tr>
                <th className="py-2 pr-4">Time</th>
                <th className="py-2 pr-4">Modality</th>
                <th className="py-2 pr-4">File</th>
                <th className="py-2 pr-4">Result</th>
                <th className="py-2 pr-4">Confidence</th>
              </tr>
            </thead>
            <tbody>
              {logs.map((l) => (
                <tr key={l.id} className="border-b border-black/5 dark:border-white/5">
                  <td className="py-2 pr-4 font-mono text-xs opacity-70">
                    {new Date(l.timestamp).toLocaleTimeString()}
                  </td>
                  <td className="py-2 pr-4">{l.modality}</td>
                  <td className="max-w-[180px] truncate py-2 pr-4" title={l.filename}>{l.filename}</td>
                  <td className={`py-2 pr-4 font-semibold ${RESULT_COLOR[l.result] ?? ''}`}>{l.result}</td>
                  <td className="py-2 pr-4">{(l.confidence * 100).toFixed(1)}%</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
