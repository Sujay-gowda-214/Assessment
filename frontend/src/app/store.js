import { configureStore } from '@reduxjs/toolkit'
import metaReducer from '../features/meta/metaSlice'
import hcpsReducer from '../features/hcps/hcpsSlice'
import interactionsReducer from '../features/interactions/interactionsSlice'
import chatReducer from '../features/chat/chatSlice'
import followupsReducer from '../features/followups/followupsSlice'

export const store = configureStore({
  reducer: {
    meta: metaReducer,
    hcps: hcpsReducer,
    interactions: interactionsReducer,
    chat: chatReducer,
    followups: followupsReducer,
  },
})
