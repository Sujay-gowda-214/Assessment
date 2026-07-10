// Small presentational helpers shared across components.

export const TYPES = ['VISIT', 'CALL', 'EMAIL', 'VIRTUAL', 'CONFERENCE']
export const SENTIMENTS = ['POSITIVE', 'NEUTRAL', 'NEGATIVE']

const AVATAR_COLORS = [
  '#4f46e5', '#0d9488', '#db2777', '#ea580c', '#0284c7', '#7c3aed', '#059669',
]

export function avatarColor(name = '') {
  let hash = 0
  for (let i = 0; i < name.length; i++) hash = (hash * 31 + name.charCodeAt(i)) >>> 0
  return AVATAR_COLORS[hash % AVATAR_COLORS.length]
}

export function initials(name = '') {
  const parts = name.replace(/^Dr\.?\s*/i, '').trim().split(/\s+/)
  return ((parts[0]?.[0] || '') + (parts[1]?.[0] || '')).toUpperCase() || '?'
}

export function prettyType(t = '') {
  return t ? t[0].toUpperCase() + t.slice(1).toLowerCase() : ''
}

export function formatDate(iso) {
  if (!iso) return ''
  const [y, m, d] = String(iso).slice(0, 10).split('-').map(Number)
  if (!y) return iso
  return new Date(y, m - 1, d).toLocaleDateString('en-US', {
    month: 'short',
    day: 'numeric',
    year: 'numeric',
  })
}

export function Badge({ kind, children }) {
  return <span className={`badge badge-${kind}`}>{children}</span>
}

export function SentimentBadge({ value = 'NEUTRAL' }) {
  const icon = value === 'POSITIVE' ? '▲' : value === 'NEGATIVE' ? '▼' : '■'
  return (
    <span className={`badge badge-${value}`}>
      {icon} {prettyType(value)}
    </span>
  )
}
