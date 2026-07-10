import { useEffect } from 'react'
import { useSelector, useDispatch } from 'react-redux'
import AppHeader from './components/AppHeader'
import Sidebar from './components/Sidebar'
import LogInteractionScreen from './components/LogInteractionScreen'
import HistoryPanel from './components/HistoryPanel'
import { fetchHealth } from './features/meta/metaSlice'
import { fetchHcps } from './features/hcps/hcpsSlice'
import { fetchInteractions } from './features/interactions/interactionsSlice'
import { fetchFollowups } from './features/followups/followupsSlice'

export default function App() {
  const dispatch = useDispatch()
  const filterHcpId = useSelector((s) => s.interactions.filterHcpId)

  useEffect(() => {
    dispatch(fetchHealth())
    dispatch(fetchHcps())
  }, [dispatch])

  // Re-fetch the interaction feed + follow-ups whenever the sidebar filter changes.
  useEffect(() => {
    dispatch(fetchInteractions(filterHcpId))
    dispatch(fetchFollowups(filterHcpId))
  }, [dispatch, filterHcpId])

  return (
    <div className="app">
      <AppHeader />
      <div className="app-body">
        <Sidebar />
        <LogInteractionScreen />
        <HistoryPanel />
      </div>
    </div>
  )
}
