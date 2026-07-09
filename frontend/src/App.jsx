import React from "react";
import LogInteractionForm from "./components/LogInteractionForm";
import AiAssistantPanel from "./components/AiAssistantPanel";

export default function App() {
  return (
    <div className="app-shell">
      <header className="app-header">
        <span className="eyebrow">AI-First CRM</span>
        <h1>HCP Module</h1>
      </header>

      <main className="screen">
        <LogInteractionForm />
        <AiAssistantPanel />
      </main>
    </div>
  );
}
