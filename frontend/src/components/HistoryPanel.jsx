import { useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import {
  deleteInteraction,
  updateInteraction,
} from '../features/interactions/interactionsSlice'
import { SentimentBadge, prettyType, formatDate, TYPES, SENTIMENTS, Badge } from '../lib/ui'

export default function HistoryPanel() {
  const items = useSelector((s) => s.interactions.items)
  const hcps = useSelector((s) => s.hcps.items)
  const filterHcpId = useSelector((s) => s.interactions.filterHcpId)
  const activeHcp = hcps.find((h) => h.id === filterHcpId)

  return (
    <div className="history-panel">
      <div className="flex between center">
        <div className="panel-title">Recent Interactions</div>
        <span className="pill">{items.length}</span>
      </div>
      <div className="panel-hint" style={{ marginTop: -6 }}>
        {activeHcp ? `Filtered · ${activeHcp.name}` : 'Across all HCPs'}
      </div>

      {items.length === 0 && (
        <div className="card card-pad empty">
          No interactions yet.
          <br />
          Log your first one from the left →
        </div>
      )}

      {items.map((it) => (
        <InteractionCard key={it.id} it={it} />
      ))}
    </div>
  )
}

function InteractionCard({ it }) {
  const dispatch = useDispatch()
  const [editing, setEditing] = useState(false)
  const [draft, setDraft] = useState(null)

  const startEdit = () => {
    setDraft({
      summary: it.summary,
      interaction_type: it.interaction_type,
      sentiment: it.sentiment,
      follow_up_needed: it.follow_up_needed,
    })
    setEditing(true)
  }

  const save = () => {
    dispatch(updateInteraction({ id: it.id, payload: draft }))
    setEditing(false)
  }

  const remove = () => {
    if (window.confirm(`Delete interaction #${it.id}?`)) dispatch(deleteInteraction(it.id))
  }

  if (editing) {
    return (
      <div className="interaction-card" style={{ borderColor: 'var(--primary-ring)' }}>
        <div className="section-label">Edit interaction #{it.id}</div>
        <div className="field" style={{ marginBottom: 10 }}>
          <label className="field-label">Summary</label>
          <textarea
            className="textarea"
            style={{ minHeight: 80 }}
            value={draft.summary}
            onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
          />
        </div>
        <div className="grid-2">
          <div className="field" style={{ marginBottom: 10 }}>
            <label className="field-label">Type</label>
            <select
              className="select"
              value={draft.interaction_type}
              onChange={(e) => setDraft({ ...draft, interaction_type: e.target.value })}
            >
              {TYPES.map((t) => (
                <option key={t} value={t}>
                  {prettyType(t)}
                </option>
              ))}
            </select>
          </div>
          <div className="field" style={{ marginBottom: 10 }}>
            <label className="field-label">Sentiment</label>
            <select
              className="select"
              value={draft.sentiment}
              onChange={(e) => setDraft({ ...draft, sentiment: e.target.value })}
            >
              {SENTIMENTS.map((s) => (
                <option key={s} value={s}>
                  {prettyType(s)}
                </option>
              ))}
            </select>
          </div>
        </div>
        <label className="flex center gap8" style={{ cursor: 'pointer', marginBottom: 12 }}>
          <input
            type="checkbox"
            checked={draft.follow_up_needed}
            onChange={(e) => setDraft({ ...draft, follow_up_needed: e.target.checked })}
          />
          Follow-up needed
        </label>
        <div className="flex gap8">
          <button className="btn btn-primary btn-sm" onClick={save}>
            Save changes
          </button>
          <button className="btn btn-ghost btn-sm" onClick={() => setEditing(false)}>
            Cancel
          </button>
        </div>
      </div>
    )
  }

  return (
    <div className="interaction-card">
      <div className="ic-head">
        <span className="badge badge-type">{prettyType(it.interaction_type)}</span>
        <SentimentBadge value={it.sentiment} />
        {it.follow_up_needed && <Badge kind="seg-A">⚑ Follow-up</Badge>}
        <div style={{ flex: 1 }} />
        <span className="ic-date">{formatDate(it.interaction_date)}</span>
      </div>

      <div className="ic-title">{it.hcp_name || `HCP #${it.hcp_id}`}</div>
      <div className="ic-summary">{it.summary || it.raw_notes || '—'}</div>

      {it.key_topics?.length > 0 && (
        <div className="chip-list">
          {it.key_topics.slice(0, 4).map((t, i) => (
            <span key={i} className="chip">
              {t}
            </span>
          ))}
        </div>
      )}
      {it.products_discussed?.length > 0 && (
        <div className="panel-hint" style={{ marginTop: 8 }}>
          💊 {it.products_discussed.join(', ')}
        </div>
      )}

      <div className="ic-actions">
        <button className="icon-btn" onClick={startEdit}>
          ✏️ Edit
        </button>
        <button className="icon-btn danger" onClick={remove}>
          🗑 Delete
        </button>
      </div>
    </div>
  )
}
