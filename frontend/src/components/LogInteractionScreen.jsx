import { useState } from 'react'
import { useDispatch } from 'react-redux'
import StructuredForm from './StructuredForm'
import ChatPanel from './ChatPanel'
import { resetChat } from '../features/chat/chatSlice'

export default function LogInteractionScreen() {
  const [mode, setMode] = useState('form')
  const dispatch = useDispatch()

  return (
    <main className="card" style={{ display: 'flex', flexDirection: 'column', minHeight: 0 }}>
      <div
        className="card-pad"
        style={{
          borderBottom: '1px solid var(--border)',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between',
          gap: 12,
        }}
      >
        <div>
          <h2 style={{ fontSize: 16 }}>Log Interaction</h2>
          <div className="panel-hint">
            Capture an HCP engagement — fill the form or just talk to the agent.
          </div>
        </div>

        <div className="flex center gap8">
          {mode === 'chat' && (
            <button className="icon-btn" onClick={() => dispatch(resetChat())}>
              ↻ New
            </button>
          )}
          <div className="mode-toggle">
            <button
              className={`mode-btn ${mode === 'form' ? 'active' : ''}`}
              onClick={() => setMode('form')}
            >
              ▤ Form
            </button>
            <button
              className={`mode-btn ${mode === 'chat' ? 'active' : ''}`}
              onClick={() => setMode('chat')}
            >
              ✦ AI Chat
            </button>
          </div>
        </div>
      </div>

      <div
        className="card-pad"
        style={{
          flex: 1,
          minHeight: 0,
          display: 'flex',
          flexDirection: 'column',
          overflow: mode === 'chat' ? 'hidden' : 'auto',
        }}
      >
        {mode === 'form' ? <StructuredForm /> : <ChatPanel />}
      </div>
    </main>
  )
}
