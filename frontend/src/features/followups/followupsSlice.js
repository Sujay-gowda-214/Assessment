import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../api/client'

export const fetchFollowups = createAsyncThunk(
  'followups/fetch',
  (hcpId) => api.listFollowups(hcpId),
)

export const updateFollowup = createAsyncThunk(
  'followups/update',
  ({ id, payload }) => api.updateFollowup(id, payload),
)

const followupsSlice = createSlice({
  name: 'followups',
  initialState: { items: [], status: 'idle' },
  reducers: {},
  extraReducers: (builder) => {
    builder
      .addCase(fetchFollowups.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.items = action.payload
      })
      .addCase(fetchFollowups.rejected, (state) => {
        state.status = 'failed'
      })
      .addCase(updateFollowup.fulfilled, (state, action) => {
        const idx = state.items.findIndex((f) => f.id === action.payload.id)
        if (idx !== -1) state.items[idx] = action.payload
      })
  },
})

export default followupsSlice.reducer
