import React, { useState, useEffect } from 'react';
import Sidebar from './components/Sidebar';
import ChatArea from './components/ChatArea';

export default function App() {
  const [agent, setAgent] = useState('Axel');
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [isSending, setIsSending] = useState(false);

  const [dbExists, setDbExists] = useState(false);

  useEffect(() => {
    fetchStatus();
  }, []);

  const fetchStatus = async () => {
    try {
      const res = await fetch('/api/status');
      if (res.ok) {
        const data = await res.json();
        setDbExists(data.db_exists);
      }
    } catch (err) {
      console.error("Error fetching system status:", err);
    }
  };

  const handleSend = async (text) => {
    if (!text.trim()) return;

    const userMsg = { role: 'user', content: text };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsSending(true);

    const history = [];
    const recentMessages = messages.slice(-8);
    recentMessages.forEach(msg => {
      history.push({
        role: msg.role === 'user' ? 'human' : 'ai',
        content: msg.content
      });
    });

    try {
      const res = await fetch('/api/chat', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          question: text,
          chat_history: history,
          agent: agent
        })
      });

      if (res.ok) {
        const data = await res.json();
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: data.answer,
          sources: data.sources || []
        }]);
      } else {
        const errData = await res.json();
        setMessages(prev => [...prev, {
          role: 'assistant',
          content: `Error del servidor: ${errData.detail || 'No se pudo generar respuesta'}`
        }]);
      }
    } catch (err) {
      console.error("Chat error:", err);
      setMessages(prev => [...prev, {
        role: 'assistant',
        content: "Error de red: No se pudo comunicar con el servidor backend."
      }]);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <div className="app-container">
      <Sidebar
        agent={agent}
        setAgent={setAgent}
      />
      <ChatArea
        messages={messages}
        input={input}
        setInput={setInput}
        isSending={isSending}
        onSend={handleSend}
        agentName={agent === 'Axel' ? 'Axel (RAG + Web)' : 'RAG Tradicional'}
      />
    </div>
  );
}
