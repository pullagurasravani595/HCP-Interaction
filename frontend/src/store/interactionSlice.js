import { createSlice, createAsyncThunk } from "@reduxjs/toolkit";
import { api } from "../api/client";

// Async thunks = the Redux Toolkit equivalent of a redux-thunk action creator
// you'd write by hand for an Express call. Same idea, less boilerplate.

export const submitInteraction = createAsyncThunk(
  "interaction/submit",
  async (payload) => api.createInteraction(payload)
);

export const editInteraction = createAsyncThunk(
  "interaction/edit",
  async ({ id, payload }) => api.updateInteraction(id, payload)
);

export const sendChatMessage = createAsyncThunk(
  "interaction/chat",
  async ({ message, hcpId, currentForm }) => api.chatWithAgent(message, hcpId, currentForm)
);

const initialFormState = {
  hcp_id: "",
  hcp_name_search: "",
  interaction_type: "Meeting",
  interaction_time: new Date().toISOString(),
  attendees: "",
  topics_discussed: "",
  materials_shared: "",
  samples_distributed: "",
  sentiment: "Neutral",
  outcomes: "",
  follow_up_actions: "",
};

const FORM_FIELDS = Object.keys(initialFormState);

const interactionSlice = createSlice({
  name: "interaction",
  initialState: {
    form: initialFormState,
    savedInteraction: null,
    aiSuggestedFollowUps: [],
    chatMessages: [], // { role: 'user' | 'assistant', content }
    status: "idle", // idle | loading | succeeded | failed
    error: null,
  },
  reducers: {
    updateField(state, action) {
      const { field, value } = action.payload;
      state.form[field] = value;
    },
    resetForm(state) {
      state.form = initialFormState;
      state.savedInteraction = null;
    },
  },
  extraReducers: (builder) => {
    builder
      .addCase(submitInteraction.pending, (state) => {
        state.status = "loading";
      })
      .addCase(submitInteraction.fulfilled, (state, action) => {
        state.status = "succeeded";
        state.savedInteraction = action.payload;
      })
      .addCase(submitInteraction.rejected, (state, action) => {
        state.status = "failed";
        state.error = action.error.message;
      })
      .addCase(sendChatMessage.pending, (state, action) => {
        state.chatMessages.push({ role: "user", content: action.meta.arg.message });
      })
      .addCase(sendChatMessage.fulfilled, (state, action) => {
        state.chatMessages.push({ role: "assistant", content: action.payload.reply });
        if (action.payload.form_patch) {
          FORM_FIELDS.forEach((field) => {
            const value = action.payload.form_patch[field];
            if (value !== undefined && value !== null) {
              state.form[field] = value;
            }
          });
        }
        if (action.payload.interaction) {
          state.savedInteraction = action.payload.interaction;
        }
      })
      .addCase(sendChatMessage.rejected, (state, action) => {
        state.chatMessages.push({
          role: "assistant",
          content: "Sorry, something went wrong reaching the AI assistant.",
        });
        state.error = action.error.message;
      });
  },
});

export const { updateField, resetForm } = interactionSlice.actions;
export default interactionSlice.reducer;
