import React from "react";
import { useDispatch, useSelector } from "react-redux";
import { updateField, submitInteraction } from "../store/interactionSlice";

const SENTIMENTS = ["Positive", "Neutral", "Negative"];

export default function LogInteractionForm() {
  const dispatch = useDispatch();
  const { form, status, savedInteraction } = useSelector((s) => s.interaction);

  const handleChange = (field) => (e) =>
    dispatch(updateField({ field, value: e.target.value }));

  const handleSubmit = (e) => {
    e.preventDefault();
    // hcp_id normally comes from an autocomplete selection; for the demo we
    // let the rep type a name directly and the backend/agent resolves it.
    dispatch(
      submitInteraction({
        hcp_id: form.hcp_id || form.hcp_name_search,
        interaction_type: form.interaction_type,
        interaction_time: form.interaction_time,
        attendees: form.attendees,
        topics_discussed: form.topics_discussed,
        materials_shared: form.materials_shared,
        samples_distributed: form.samples_distributed,
        sentiment: form.sentiment,
        outcomes: form.outcomes,
        follow_up_actions: form.follow_up_actions,
      })
    );
  };

  return (
    <form className="panel" onSubmit={handleSubmit}>
      <h2>Log HCP Interaction</h2>

      <div className="field-row">
        <div className="field">
          <label>HCP Name</label>
          <input
            placeholder="Search or select HCP..."
            value={form.hcp_name_search}
            onChange={handleChange("hcp_name_search")}
          />
        </div>
        <div className="field">
          <label>Interaction Type</label>
          <select value={form.interaction_type} onChange={handleChange("interaction_type")}>
            <option>Meeting</option>
            <option>Call</option>
            <option>Email</option>
            <option>Conference</option>
          </select>
        </div>
      </div>

      <div className="field-row">
        <div className="field">
          <label>Attendees</label>
          <input
            placeholder="Enter names or search..."
            value={form.attendees}
            onChange={handleChange("attendees")}
          />
        </div>
        <div className="field">
          <label>Materials Shared</label>
          <input
            placeholder="e.g. OncoBoost Phase III brochure"
            value={form.materials_shared}
            onChange={handleChange("materials_shared")}
          />
        </div>
      </div>

      <div className="field">
        <label>Topics Discussed</label>
        <textarea
          placeholder="Enter key discussion points..."
          value={form.topics_discussed}
          onChange={handleChange("topics_discussed")}
        />
      </div>

      <div className="field">
        <label>Observed / Inferred HCP Sentiment</label>
        <div className="sentiment-row">
          {SENTIMENTS.map((s) => (
            <div
              key={s}
              className={`sentiment-pill ${s.toLowerCase()} ${
                form.sentiment === s ? "active" : ""
              }`}
              onClick={() => dispatch(updateField({ field: "sentiment", value: s }))}
            >
              {s}
            </div>
          ))}
        </div>
      </div>

      <div className="field">
        <label>Outcomes</label>
        <textarea
          placeholder="Key outcomes or agreements..."
          value={form.outcomes}
          onChange={handleChange("outcomes")}
        />
      </div>

      <div className="field">
        <label>Follow-up Actions</label>
        <textarea
          placeholder="Enter next steps or tasks..."
          value={form.follow_up_actions}
          onChange={handleChange("follow_up_actions")}
        />
      </div>

      <button className="primary-btn" type="submit" disabled={status === "loading"}>
        {status === "loading" ? "Logging..." : "Log Interaction"}
      </button>

      {savedInteraction && (
        <p style={{ fontSize: 12, color: "var(--accent)", marginTop: 10 }}>
          Saved interaction #{savedInteraction.id?.slice(0, 8)}
        </p>
      )}
    </form>
  );
}
