import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../api/client'

export const fetchHealth = createAsyncThunk('meta/health', () => api.health())

const metaSlice = createSlice({
  name: 'meta',
  initialState: { online: false, llmEnabled: false, model: '' },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchHealth.fulfilled, (state, action) => {
        state.online = true
        state.llmEnabled = action.payload.llm_enabled
        state.model = action.payload.model
      })
      .addCase(fetchHealth.rejected, (state) => {
        state.online = false
      })
  },
})

export default metaSlice.reducer
