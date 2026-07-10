import { useSelector } from 'react-redux'

export default function AppHeader() {
  const { online, llmEnabled, model } = useSelector((s) => s.meta)

  return (
    <header className="app-header">
      <div className="brand">
        <div className="brand-logo">✚</div>
        <div>
          <div className="brand-title">HCP CRM · Rep Copilot</div>
          <div className="brand-sub">AI-First Interaction Logging</div>
        </div>
      </div>

      <div className="header-spacer" />

      <span className="pill ai" title="LLM powering the agent & extraction">
        ✦ {llmEnabled ? model : 'LLM not configured'}
      </span>
      <span className="pill" title="Backend connectivity">
        <span className={`dot ${online ? 'on' : 'off'}`} />
        {online ? 'Backend online' : 'Backend offline'}
      </span>
    </header>
  )
}
