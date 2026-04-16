import { useState } from 'react';
import AgentList from './components/office/AgentList';
import KanbanBoard from './components/kanban/KanbanBoard';
import ToolDetailPanel from './components/office/ToolDetailPanel';
import { useWebSocket } from './hooks/useWebSocket';
import type { ToolStatus } from './types';
import './components/office/AgentList.css';
import './components/office/ToolDetailPanel.css';
import './components/panel/ContextPanel.css';
import './components/common/AgentSprite.css';
import './components/common/StatusBubble.css';
import './components/kanban/KanbanBoard.css';
import './components/kanban/TaskCard.css';

function App() {
  const [activeTab, setActiveTab] = useState<'office' | 'kanban'>('office');
  const [selectedTool, setSelectedTool] = useState<ToolStatus | null>(null);
  useWebSocket();

  return (
    <div className="app">
      <header className="app-header">
        <h1 className="pixel-title">CC-Dashboard</h1>
        <nav className="tab-nav">
          <button
            className={`tab-btn ${activeTab === 'office' ? 'active' : ''}`}
            onClick={() => setActiveTab('office')}
          >
            Office
          </button>
          <button
            className={`tab-btn ${activeTab === 'kanban' ? 'active' : ''}`}
            onClick={() => setActiveTab('kanban')}
          >
            Plan
          </button>
        </nav>
      </header>
      <main className="app-main">
        {activeTab === 'office' ? (
          <>
            <AgentList onToolSelect={setSelectedTool} />
            {selectedTool ? (
              <ToolDetailPanel tool={selectedTool} onClose={() => setSelectedTool(null)} />
            ) : (
              <div className="panel-placeholder">
                <p className="pixel-text">Click a character to see details</p>
              </div>
            )}
          </>
        ) : (
          <KanbanBoard />
        )}
      </main>
    </div>
  );
}

export default App;
