import { useMemo, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { setFilter } from '../features/interactions/interactionsSlice'
import { avatarColor, initials, Badge } from '../lib/ui'

export default function Sidebar() {
  const dispatch = useDispatch()
  const hcps = useSelector((s) => s.hcps.items)
  const interactions = useSelector((s) => s.interactions.items)
  const filterHcpId = useSelector((s) => s.interactions.filterHcpId)
  const [q, setQ] = useState('')

  const filtered = useMemo(() => {
    const term = q.toLowerCase()
    return hcps.filter(
      (h) =>
        h.name.toLowerCase().includes(term) ||
        (h.specialty || '').toLowerCase().includes(term) ||
        (h.location || '').toLowerCase().includes(term),
    )
  }, [hcps, q])

  return (
    <aside className="sidebar">
      <div className="stat-row">
        <div className="stat">
          <div className="stat-num">{hcps.length}</div>
          <div className="stat-label">HCPs on panel</div>
        </div>
        <div className="stat">
          <div className="stat-num">{interactions.length}</div>
          <div className="stat-label">Interactions</div>
        </div>
      </div>

      <div
        className="card card-pad"
        style={{ display: 'flex', flexDirection: 'column', minHeight: 0, flex: 1 }}
      >
        <div className="section-label">HCP Directory</div>
        <input
          className="hcp-search"
          placeholder="Search doctors…"
          value={q}
          onChange={(e) => setQ(e.target.value)}
        />
        <div className="hcp-list">
          <button
            className={`hcp-item ${!filterHcpId ? 'active' : ''}`}
            onClick={() => dispatch(setFilter(null))}
          >
            <div className="avatar" style={{ background: '#64748b' }}>
              ✳
            </div>
            <div style={{ minWidth: 0 }}>
              <div className="hcp-name">All HCPs</div>
              <div className="hcp-meta">Show every interaction</div>
            </div>
          </button>

          {filtered.map((h) => (
            <button
              key={h.id}
              className={`hcp-item ${filterHcpId === h.id ? 'active' : ''}`}
              onClick={() => dispatch(setFilter(h.id))}
            >
              <div className="avatar" style={{ background: avatarColor(h.name) }}>
                {initials(h.name)}
              </div>
              <div style={{ minWidth: 0, flex: 1 }}>
                <div className="hcp-name">{h.name}</div>
                <div className="hcp-meta">
                  {h.specialty} · {h.location}
                </div>
              </div>
              <Badge kind={`seg-${h.segment}`}>{h.segment}</Badge>
            </button>
          ))}
          {filtered.length === 0 && <div className="empty">No HCPs match “{q}”.</div>}
        </div>
      </div>
    </aside>
  )
}
