import { createSlice, createAsyncThunk } from '@reduxjs/toolkit'
import { api } from '../../api/client'

export const fetchInteractions = createAsyncThunk(
  'interactions/fetch',
  (hcpId) => api.listInteractions(hcpId),
)
export const createInteraction = createAsyncThunk(
  'interactions/create',
  (payload) => api.createInteraction(payload),
)
export const updateInteraction = createAsyncThunk(
  'interactions/update',
  ({ id, payload }) => api.updateInteraction(id, payload),
)
export const deleteInteraction = createAsyncThunk(
  'interactions/delete',
  async (id) => {
    await api.deleteInteraction(id)
    return id
  },
)

const interactionsSlice = createSlice({
  name: 'interactions',
  initialState: {
    items: [],
    status: 'idle',
    error: null,
    creating: false,
    createError: null,
    lastCreated: null,
    filterHcpId: null,
  },
  reducers: {
    setFilter(state, action) {
      state.filterHcpId = action.payload
    },
    clearLastCreated(state) {
      state.lastCreated = null
    },
    clearCreateError(state) {
      state.createError = null
    },
  },
  extraReducers: (builder) => {
    builder
      // fetch
      .addCase(fetchInteractions.pending, (state) => {
        state.status = 'loading'
      })
      .addCase(fetchInteractions.fulfilled, (state, action) => {
        state.status = 'succeeded'
        state.items = action.payload
      })
      .addCase(fetchInteractions.rejected, (state, action) => {
        state.status = 'failed'
        state.error = action.error.message
      })
      // create
      .addCase(createInteraction.pending, (state) => {
        state.creating = true
        state.createError = null
        state.lastCreated = null
      })
      .addCase(createInteraction.fulfilled, (state, action) => {
        state.creating = false
        state.lastCreated = action.payload
        const inScope =
          !state.filterHcpId || state.filterHcpId === action.payload.hcp_id
        if (inScope) state.items.unshift(action.payload)
      })
      .addCase(createInteraction.rejected, (state, action) => {
        state.creating = false
        state.createError = action.error.message
      })
      // update
      .addCase(updateInteraction.fulfilled, (state, action) => {
        const idx = state.items.findIndex((i) => i.id === action.payload.id)
        if (idx !== -1) state.items[idx] = action.payload
      })
      // delete
      .addCase(deleteInteraction.fulfilled, (state, action) => {
        state.items = state.items.filter((i) => i.id !== action.payload)
        if (state.lastCreated?.id === action.payload) state.lastCreated = null
      })
  },
})

export const { setFilter, clearLastCreated, clearCreateError } = interactionsSlice.actions
export default interactionsSlice.reducer
