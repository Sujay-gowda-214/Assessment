import { useEffect, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import {
  createInteraction,
  clearCreateError,
} from '../features/interactions/interactionsSlice'
import { TYPES, prettyType, SentimentBadge } from '../lib/ui'

const todayISO = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(
    d.getDate(),
  ).padStart(2, '0')}`
}

export default function StructuredForm() {
  const dispatch = useDispatch()
  const hcps = useSelector((s) => s.hcps.items)
  const filterHcpId = useSelector((s) => s.interactions.filterHcpId)
  const { creating, createError, lastCreated } = useSelector((s) => s.interactions)
  const llmEnabled = useSelector((s) => s.meta.llmEnabled)

  const [hcpId, setHcpId] = useState('')
  const [type, setType] = useState('VISIT')
  const [date, setDate] = useState(todayISO())
  const [notes, setNotes] = useState('')
  const [useAi, setUseAi] = useState(true)
  const [showAdvanced, setShowAdvanced] = useState(false)
  const [products, setProducts] = useState('')
  const [sentiment, setSentiment] = useState('')
  const [followUp, setFollowUp] = useState('') // '' = let AI infer, 'yes', 'no'

  // Selecting a doctor in the sidebar targets them in the form.
  useEffect(() => {
    if (filterHcpId) setHcpId(String(filterHcpId))
  }, [filterHcpId])

  // Default to the first HCP once the list loads.
  useEffect(() => {
    if (!hcpId && hcps.length) setHcpId(String(hcps[0].id))
  }, [hcps, hcpId])

  const canSubmit = hcpId && notes.trim() && !creating

  const submit = async (e) => {
    e.preventDefault()
    if (!canSubmit) return
    const payload = {
      hcp_id: Number(hcpId),
      interaction_type: type,
      interaction_date: date,
      raw_notes: notes,
      use_ai: useAi,
    }
    if (showAdvanced) {
      if (products.trim())
        payload.products_discussed = products
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean)
      if (sentiment) payload.sentiment = sentiment
      // Only send follow_up_needed when explicitly chosen; leaving it "Auto"
      // omits the field so the backend lets the AI infer it from the notes.
      if (followUp) payload.follow_up_needed = followUp === 'yes'
    }
    const res = await dispatch(createInteraction(payload))
    if (res.meta.requestStatus === 'fulfilled') {
      setNotes('')
      setProducts('')
      setSentiment('')
      setFollowUp('')
    }
  }

  return (
    <form onSubmit={submit}>
      {!llmEnabled && useAi && (
        <div className="banner banner-warn">
          <span>
            ⚠️ AI enrichment needs a Groq key in <code>backend/.env</code>. You can
            still log manually — just switch AI off.
          </span>
        </div>
      )}
      {createError && (
        <div className="banner banner-error">
          <span style={{ flex: 1 }}>{createError}</span>
          <button className="icon-btn" onClick={() => dispatch(clearCreateError())}>
            Dismiss
          </button>
        </div>
      )}

      <div className="grid-2">
        <div className="field">
          <label className="field-label">
            Healthcare Professional <span className="req">*</span>
          </label>
          <select
            className="select"
            value={hcpId}
            onChange={(e) => setHcpId(e.target.value)}
          >
            <option value="" disabled>
              Select an HCP…
            </option>
            {hcps.map((h) => (
              <option key={h.id} value={h.id}>
                {h.name} — {h.specialty}
              </option>
            ))}
          </select>
        </div>
        <div className="field">
          <label className="field-label">Date</label>
          <input
            type="date"
            className="input"
            value={date}
            onChange={(e) => setDate(e.target.value)}
          />
        </div>
      </div>

      <div className="field">
        <label className="field-label">Interaction Type</label>
        <div className="type-seg">
          {TYPES.map((t) => (
            <button
              type="button"
              key={t}
              className={`type-chip ${type === t ? 'active' : ''}`}
              onClick={() => setType(t)}
            >
              {prettyType(t)}
            </button>
          ))}
        </div>
      </div>

      <div className="field">
        <label className="field-label">
          Interaction Notes <span className="req">*</span>
        </label>
        <textarea
          className="textarea"
          placeholder="Describe what happened in plain language… e.g. “Met Dr. Nair at Apollo, walked through Cardiozen phase-III data, left 5 sample packs. She was impressed and wants an MSL follow-up next week.”"
          value={notes}
          onChange={(e) => setNotes(e.target.value)}
        />
      </div>

      <div className="switch-row">
        <div>
          <div className="switch-text-title">✦ AI summarization &amp; extraction</div>
          <div className="switch-text-sub">
            Auto-generate a summary, key topics, products, sentiment &amp; follow-up.
          </div>
        </div>
        <button
          type="button"
          className={`switch ${useAi ? 'on' : ''}`}
          onClick={() => setUseAi((v) => !v)}
          aria-label="Toggle AI enrichment"
        />
      </div>

      <div style={{ marginTop: 14 }}>
        <button
          type="button"
          className="icon-btn"
          onClick={() => setShowAdvanced((v) => !v)}
        >
          {showAdvanced ? '▾' : '▸'} Optional manual fields
        </button>
      </div>

      {showAdvanced && (
        <div
          className="card card-pad"
          style={{ marginTop: 10, background: 'var(--surface-2)' }}
        >
          <div className="field">
            <label className="field-label">
              Products discussed{' '}
              <span style={{ color: 'var(--text-faint)', fontWeight: 400 }}>
                (comma-separated)
              </span>
            </label>
            <input
              className="input"
              value={products}
              onChange={(e) => setProducts(e.target.value)}
              placeholder="Cardiozen, Glucobalance"
            />
          </div>
          <div className="grid-2">
            <div className="field" style={{ marginBottom: 0 }}>
              <label className="field-label">Sentiment</label>
              <select
                className="select"
                value={sentiment}
                onChange={(e) => setSentiment(e.target.value)}
              >
                <option value="">Auto (AI)</option>
                <option value="POSITIVE">Positive</option>
                <option value="NEUTRAL">Neutral</option>
                <option value="NEGATIVE">Negative</option>
              </select>
            </div>
            <div className="field" style={{ marginBottom: 0 }}>
              <label className="field-label">Follow-up needed</label>
              <select
                className="select"
                value={followUp}
                onChange={(e) => setFollowUp(e.target.value)}
              >
                <option value="">Auto (AI)</option>
                <option value="yes">Yes</option>
                <option value="no">No</option>
              </select>
            </div>
          </div>
          <div className="panel-hint" style={{ marginTop: 10 }}>
            Leave blank to let the AI infer these from your notes.
          </div>
        </div>
      )}

      <button
        className="btn btn-primary btn-block"
        style={{ marginTop: 16 }}
        disabled={!canSubmit}
      >
        {creating ? (
          <>
            <span className="spin" /> Logging…
          </>
        ) : (
          'Log Interaction'
        )}
      </button>

      {lastCreated && <AiResult interaction={lastCreated} />}
    </form>
  )
}

function AiResult({ interaction }) {
  return (
    <div className="ai-result">
      <div className="ai-result-head">
        ✦ Logged &amp; enriched · interaction #{interaction.id}
      </div>
      <div className="kv">
        <span className="kv-key">Summary</span>
        <span className="kv-val">{interaction.summary || '—'}</span>
      </div>
      {interaction.key_topics?.length > 0 && (
        <div className="kv">
          <span className="kv-key">Topics</span>
          <span className="kv-val">
            <span className="chip-list">
              {interaction.key_topics.map((t, i) => (
                <span key={i} className="chip">
                  {t}
                </span>
              ))}
            </span>
          </span>
        </div>
      )}
      {interaction.products_discussed?.length > 0 && (
        <div className="kv">
          <span className="kv-key">Products</span>
          <span className="kv-val">{interaction.products_discussed.join(', ')}</span>
        </div>
      )}
      <div className="kv">
        <span className="kv-key">Sentiment</span>
        <span className="kv-val">
          <SentimentBadge value={interaction.sentiment} />
        </span>
      </div>
      {interaction.follow_up_needed && (
        <div className="kv">
          <span className="kv-key">Follow-up</span>
          <span className="kv-val">⚑ Recommended</span>
        </div>
      )}
    </div>
  )
}
