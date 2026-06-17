import React, { useState } from 'react';

export default function SourceChips({ sources }) {
  if (!sources || sources.length === 0) return null;

  const [isOpen, setIsOpen] = useState(false);

  return (
    <div className="sources-section">
      <button
        className="sources-header-btn"
        onClick={() => setIsOpen(!isOpen)}
      >
        <span>📄</span>
        {isOpen ? 'Ocultar fuentes de normativa' : `Ver ${sources.length} fuente${sources.length > 1 ? 's' : ''} de normativa`}
        <span>{isOpen ? '▲' : '▼'}</span>
      </button>

      {isOpen && (
        <div className="sources-grid">
          {sources.map((src, idx) => {
            const isWeb = !!src.link;

            return (
              <div className="source-card" key={idx}>
                <div className="source-meta">
                  <span className="source-name">
                    {src.filename}
                  </span>
                  {isWeb ? (
                    <a
                      href={src.link}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="source-link-btn"
                    >
                      Enlace Web ↗
                    </a>
                  ) : (
                    <span className="source-link-btn" style={{ textDecoration: 'none', cursor: 'default' }}>
                      Página {src.page + 1}
                    </span>
                  )}
                </div>
                {src.snippet && (
                  <p className="source-snippet">
                    "{src.snippet}"
                  </p>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
