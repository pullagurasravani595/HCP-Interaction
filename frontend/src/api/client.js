import axios from "axios";

// In dev, Vite proxies /api -> http://localhost:8000 (see vite.config.js)
const client = axios.create({
  baseURL: "/api",
  headers: { "Content-Type": "application/json" },
});

export const api = {
  listHcps: () => client.get("/hcps").then((r) => r.data),

  createInteraction: (payload) =>
    client.post("/interactions", payload).then((r) => r.data),

  updateInteraction: (id, payload) =>
    client.patch(`/interactions/${id}`, payload).then((r) => r.data),

  getHcpInteractions: (hcpId) =>
    client.get(`/hcps/${hcpId}/interactions`).then((r) => r.data),

  chatWithAgent: (message, hcpId, currentForm = {}, threadId = "default-session") =>
    client
      .post("/agent/chat", {
        message,
        hcp_id: hcpId,
        current_form: currentForm,
        thread_id: threadId,
      })
      .then((r) => r.data),
};

export default client;
