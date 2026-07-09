import React, { useState } from "react";
import { useDispatch, useSelector } from "react-redux";
import { sendChatMessage } from "../store/interactionSlice";

export default function AiAssistantPanel() {
  const dispatch = useDispatch();
  const { chatMessages, form } = useSelector((s) => s.interaction);
  const [draft, setDraft] = useState("");
  const [isThinking, setIsThinking] = useState(false);

  const handleSend = async () => {
    if (!draft.trim()) return;
    const message = draft;
    setDraft("");
    setIsThinking(true);
    await dispatch(
      sendChatMessage({
        message,
        hcpId: form.hcp_id || null,
        currentForm: form,
      })
    );
    setIsThinking(false);
  };

  const handleKeyDown = (e) => {
    if (e.key === "Enter") handleSend();
  };

  return (
    <div className="panel assistant-panel">
      <h2>AI Assistant</h2>
      <p className="subtitle">Log interaction via chat</p>

      <div className="chat-log">
        {chatMessages.length === 0 && (
          <div className="chat-bubble placeholder">
            Log interaction details here (e.g., "Met Dr. Smith, discussed
            Product X efficacy, positive sentiment, shared brochure") or ask
            for help.
          </div>
        )}
        {chatMessages.map((m, i) => (
          <div key={i} className={`chat-bubble ${m.role}`}>
            {m.content}
          </div>
        ))}
        {isThinking && (
          <div className="chat-bubble assistant">
            <span className="thinking-dot" />
            thinking...
          </div>
        )}
      </div>

      <div className="chat-input-row">
        <input
          placeholder="Describe interaction..."
          value={draft}
          onChange={(e) => setDraft(e.target.value)}
          onKeyDown={handleKeyDown}
        />
        <button className="primary-btn" onClick={handleSend} disabled={isThinking}>
          Log
        </button>
      </div>
    </div>
  );
}
