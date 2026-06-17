import React, { useState } from 'react';

export default function Sidebar({
  agent,
  setAgent
}) {
  const modelOptions = [
    "openai/gpt-oss-120b",
    "llama-3.3-70b-versatile",
    "llama-3.1-8b-instant",
    "gemma2-9b-it",
    "mixtral-8x7b-32768"
  ];

  const agentOptions = [
    { value: "Axel", label: "Axel (RAG + Web)" },
    { value: "RAG", label: "RAG Tradicional" }
  ];

  return (
    <aside className="sidebar">
      <div className="sidebar-content">
        <div className="logo-section">
          <span className="logo-icon">🎓</span>
          <h1 className="logo-title">URJC Consultor</h1>
        </div>

        <p className="sidebar-desc">
          Resuelve tus dudas sobre los reglamentos de la URJC (TFG, TFM, convalidaciones y permanencia).
        </p>

        <hr style={{ borderColor: 'var(--border-color)' }} />

        <div className="config-section">
          <h3 className="config-label">⚙️ Ajustes de consulta</h3>

          <div className="config-group">
            <label className="config-label">Agente Consultor</label>
            <select
              className="select-input"
              value={agent}
              onChange={(e) => setAgent(e.target.value)}
            >
              {agentOptions.map(opt => (
                <option key={opt.value} value={opt.value}>{opt.label}</option>
              ))}
            </select>
          </div>
        </div>
      </div>

      <div className="sidebar-footer">
        ETSII URJC &copy; {new Date().getFullYear()}
      </div>
    </aside>
  );
}
