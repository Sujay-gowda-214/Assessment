import { useEffect, useRef, useState } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import { addUserMessage, sendMessage } from '../features/chat/chatSlice'
import { fetchInteractions } from '../features/interactions/interactionsSlice'
import { fetchFollowups } from '../features/followups/followupsSlice'

const SUGGESTIONS = [
  'Met Dr. Meera Nair, discussed Cardiozen phase-III data, left 5 samples. She wants an MSL follow-up next week.',
  'Show recent interactions for Dr. Iyer',
  'Schedule a follow-up with Dr. Nair next Monday to share the dosing card',
  'Give me sales insights across all HCPs',
]

const MUTATING_TOOLS = ['log_interaction', 'edit_interaction', 'schedule_followup']

export default function ChatPanel() {
  const dispatch = useDispatch()
  const { messages, sending, threadId } = useSelector((s) => s.chat)
  const filterHcpId = useSelector((s) => s.interactions.filterHcpId)
  const [text, setText] = useState('')
  const scrollRef = useRef(null)

  useEffect(() => {
    const el = scrollRef.current
    if (el) el.scrollTop = el.scrollHeight
  }, [messages, sending])

  const send = async (msg) => {
    const content = (msg ?? text).trim()
    if (!content || sending) return
    dispatch(addUserMessage(content))
    setText('')
    const res = await dispatch(sendMessage({ message: content, threadId }))
    if (res.meta.requestStatus === 'fulfilled') {
      const tools = res.payload.tool_calls || []
      if (tools.some((t) => MUTATING_TOOLS.includes(t.name))) {
        // keep the history panel + follow-ups in sync with the agent's changes
        dispatch(fetchInteractions(filterHcpId))
        dispatch(fetchFollowups(filterHcpId))
      }
    }
  }

  const onKey = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault()
      send()
    }
  }

  return (
    <div className="chat">
      <div className="chat-scroll" ref={scrollRef}>
        {messages.length === 0 && (
          <div>
            <div className="empty" style={{ paddingBottom: 6 }}>
              👋 I’m your Rep Copilot. Describe an interaction and I’ll log it — or try:
            </div>
            <div className="chat-suggestions">
              {SUGGESTIONS.map((s, i) => (
                <button key={i} className="suggestion" onClick={() => send(s)}>
                  {s.length > 54 ? s.slice(0, 52) + '…' : s}
                </button>
              ))}
            </div>
          </div>
        )}

        {messages.map((m, i) => (
          <Message key={i} m={m} />
        ))}

        {sending && (
          <div className="msg ai">
            <div className="msg-avatar ai">✦</div>
            <div className="msg-bubble">
              <div className="typing">
                <span />
                <span />
                <span />
              </div>
            </div>
          </div>
        )}
      </div>

      <div className="chat-input-row">
        <textarea
          className="chat-input"
          rows={1}
          placeholder="Message Rep Copilot…  (Enter to send, Shift+Enter for newline)"
          value={text}
          onChange={(e) => setText(e.target.value)}
          onKeyDown={onKey}
        />
        <button
          className="btn btn-primary"
          onClick={() => send()}
          disabled={sending || !text.trim()}
        >
          Send
        </button>
      </div>
    </div>
  )
}

function Message({ m }) {
  const isUser = m.role === 'user'
  return (
    <div className={`msg ${isUser ? 'user' : 'ai'}`}>
      <div className={`msg-avatar ${isUser ? 'user' : 'ai'}`}>{isUser ? '🧑‍⚕️' : '✦'}</div>
      <div style={{ minWidth: 0 }}>
        <div
          className="msg-bubble"
          style={m.isError ? { borderColor: 'var(--danger-soft)', color: 'var(--danger)' } : undefined}
        >
          {m.content}
        </div>
        {m.toolCalls?.length > 0 && (
          <div className="tool-chips">
            {m.toolCalls.map((t, i) => (
              <span key={i} className="tool-chip" title={JSON.stringify(t.args)}>
                🔧 {t.name}
              </span>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}
