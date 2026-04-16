import { useState, type FormEvent } from 'react';
import { useAgentStore } from '../../stores/agentStore';
import './ContextPanel.css';

function ContextPanel() {
  const selectedAgentId = useAgentStore((s) => s.selectedAgentId);
  const agents = useAgentStore((s) => s.agents);
  const messages = useAgentStore((s) => s.messages);
  const sendMessage = useAgentStore((s) => s.sendMessage);

  const [inputValue, setInputValue] = useState('');

  const agent = agents.find((a) => a.id === selectedAgentId);

  if (!agent) {
    return (
      <aside className="context-panel context-panel--empty">
        <div className="context-panel__placeholder">
          <span className="pixel-text">Select an agent to view context</span>
        </div>
      </aside>
    );
  }

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (inputValue.trim()) {
      sendMessage(agent.id, inputValue.trim());
      setInputValue('');
    }
  };

  return (
    <aside className="context-panel">
      <div className="context-panel__header">
        <h2 className="context-panel__title">{agent.name}</h2>
        <span className={`context-panel__status context-panel__status--${agent.status}`}>
          {agent.status}
        </span>
      </div>

      <div className="context-panel__messages">
        {messages.length === 0 ? (
          <p className="pixel-text">No messages yet</p>
        ) : (
          messages.map((msg) => (
            <div key={msg.id} className={`context-panel__message context-panel__message--${msg.role}`}>
              <span className="context-panel__message-role">{msg.role}</span>
              <p className="context-panel__message-content">{msg.content}</p>
            </div>
          ))
        )}
      </div>

      <form className="context-panel__input-area" onSubmit={handleSubmit}>
        <input
          type="text"
          className="pixel-input"
          placeholder="Type a message..."
          value={inputValue}
          onChange={(e) => setInputValue(e.target.value)}
        />
        <button type="submit" className="pixel-btn pixel-btn--primary">
          Send
        </button>
      </form>
    </aside>
  );
}

export default ContextPanel;
