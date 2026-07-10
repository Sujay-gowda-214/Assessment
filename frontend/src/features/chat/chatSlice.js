import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../api/client'

const genThread = () => `thread-${Math.random().toString(36).slice(2, 10)}`

export const sendMessage = createAsyncThunk(
  'chat/send',
  ({ message, threadId }) => api.chat(message, threadId),
)

const chatSlice = createSlice({
  name: 'chat',
  initialState: {
    threadId: genThread(),
    messages: [],
    sending: false,
    error: null,
  },
  reducers: {
    addUserMessage(state, action) {
      state.messages.push({ role: 'user', content: action.payload })
    },
    resetChat(state) {
      state.threadId = genThread()
      state.messages = []
      state.error = null
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(sendMessage.pending, (state) => {
        state.sending = true
        state.error = null
      })
      .addCase(sendMessage.fulfilled, (state, action) => {
        state.sending = false
        state.messages.push({
          role: 'assistant',
          content: action.payload.reply,
          toolCalls: action.payload.tool_calls || [],
        })
      })
      .addCase(sendMessage.rejected, (state, action) => {
        state.sending = false
        state.error = action.error.message
        state.messages.push({
          role: 'assistant',
          content: `⚠️ ${action.error.message}`,
          isError: true,
        })
      })
  },
})

export const { addUserMessage, resetChat } = chatSlice.actions
export default chatSlice.reducer
