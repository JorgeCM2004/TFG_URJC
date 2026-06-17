import React, { useRef, useEffect } from 'react';
import MessageItem from './MessageItem';

export default function ChatArea({
  messages,
  input,
  setInput,
  isSending,
  onSend,
  agentName
}) {
  const messagesEndRef = useRef(null);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, isSending]);

  const handleSubmit = (e) => {
    e.preventDefault();
    if (input.trim() && !isSending) {
      onSend(input);
    }
  };

  const suggestions = [
    {
      title: "Requisitos de TFG",
      desc: "¿Cuáles son los requisitos de matrícula para el TFG en la ETSII?",
      query: "¿Cuáles son los requisitos de matrícula para el TFG en la ETSII?"
    },
    {
      title: "Reconocimiento Académico",
      desc: "¿Cómo se solicita el reconocimiento de créditos RAC?",
      query: "¿Cómo se solicita el reconocimiento de créditos de grado por actividades universitarias (RAC)?"
    },
    {
      title: "Videoconferencia TFM",
      desc: "¿Se puede defender un TFM por videoconferencia?",
      query: "¿Se puede realizar la defensa de un TFM por videoconferencia y en qué condiciones?"
    }
  ];

  return (
    <main className="main-area">
      <header className="main-header">
        <div className="header-info">
          <h2>🎓 Consultor de Normativa Académica</h2>
          <p>Conversando con {agentName}</p>
        </div>
      </header>

      <div className="messages-container">
        {messages.length === 0 ? (
          <div className="welcome-screen">
            <div className="welcome-title-box">
              <h1>RAG Normativa URJC</h1>
              <p>Haz preguntas sobre reglamentos, plazos de matriculación, convalidaciones y más.</p>
            </div>

            <div className="suggestions-grid">
              {suggestions.map((sugg, idx) => (
                <div
                  className="suggestion-card"
                  key={idx}
                  onClick={() => onSend(sugg.query)}
                >
                  <h4>{sugg.title}</h4>
                  <p>{sugg.desc}</p>
                </div>
              ))}
            </div>
          </div>
        ) : (
          <>
            {messages.map((msg, idx) => (
              <MessageItem key={idx} message={msg} />
            ))}

            {isSending && (
              <div className="message-row assistant">
                <div className="message-bubble" style={{ padding: '12px 18px' }}>
                  <div className="typing-box">
                    <span className="typing-dot"></span>
                    <span className="typing-dot"></span>
                    <span className="typing-dot"></span>
                  </div>
                </div>
              </div>
            )}
            <div ref={messagesEndRef} />
          </>
        )}
      </div>

      <div className="input-area">
        <form onSubmit={handleSubmit} className="input-container">
          <input
            type="text"
            className="text-input"
            placeholder="Pregunta algo sobre los reglamentos universitarios..."
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={isSending}
          />
          <button
            type="submit"
            className="btn-send"
            disabled={!input.trim() || isSending}
          >
            <span className="send-send">➔</span>
          </button>
        </form>
      </div>
    </main>
  );
}
