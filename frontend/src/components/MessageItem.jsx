import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import SourceChips from './SourceChips';

export default function MessageItem({ message }) {
  const { role, content, sources } = message;
  const isUser = role === 'user';

  let hasWarning = false;
  let warningText = "";
  let cleanContent = content;

  if (!isUser && content.startsWith("[AVISO]:")) {
    hasWarning = true;
    const splitIndex = content.indexOf("\n\n");
    if (splitIndex !== -1) {
      warningText = content.substring(8, splitIndex).trim();
      cleanContent = content.substring(splitIndex + 2).trim();
    } else {
      warningText = content.substring(8).trim();
      cleanContent = "";
    }
  }

  return (
    <div className={`message-row ${role}`}>
      <div className="message-bubble">
        {hasWarning && (
          <div className="warning-box">
            <span className="warning-icon">📢</span>
            <div>
              <strong>Aviso de Búsqueda Web:</strong> {warningText}
            </div>
          </div>
        )}

        <div className="markdown-body">
          {isUser ? (
            <p>{content}</p>
          ) : (
            <ReactMarkdown remarkPlugins={[remarkGfm]}>
              {cleanContent}
            </ReactMarkdown>
          )}
        </div>

        {!isUser && sources && sources.length > 0 && (
          <SourceChips sources={sources} />
        )}
      </div>
    </div>
  );
}
