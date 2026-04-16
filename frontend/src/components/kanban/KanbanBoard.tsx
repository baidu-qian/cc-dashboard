import { useEffect } from 'react';
import { useAgentStore } from '../../stores/agentStore';
import TaskCard from './TaskCard';
import './KanbanBoard.css';

import type { TaskStatus } from '../../types';

interface Column {
  key: string;
  title: string;
  statuses: TaskStatus[];
}

const COLUMNS: Column[] = [
  { key: 'backlog', title: 'Backlog', statuses: ['backlog'] },
  { key: 'in_progress', title: 'In Progress', statuses: ['in_progress', 'needs_input'] },
  { key: 'done', title: 'Done', statuses: ['complete', 'failed'] },
];

function KanbanBoard() {
  const tasks = useAgentStore((s) => s.tasks);
  const fetchTasks = useAgentStore((s) => s.fetchTasks);
  const createTask = useAgentStore((s) => s.createTask);
  const isLoading = useAgentStore((s) => s.isLoading);
  const error = useAgentStore((s) => s.error);

  useEffect(() => { fetchTasks(); }, [fetchTasks]);

  const handleCreate = () => {
    const title = prompt('Task title:');
    if (title?.trim()) createTask(title.trim());
  };

  return (
    <div className="kanban">
      <div className="kanban__toolbar">
        <button className="pixel-btn pixel-btn--primary" onClick={handleCreate}>+ New Task</button>
        {isLoading && <span className="pixel-text">Loading...</span>}
        {error && <span className="kanban__error">{error}</span>}
      </div>
      <div className="kanban__board">
        {COLUMNS.map((col) => {
          const colTasks = tasks.filter((t) => col.statuses.includes(t.status));
          return (
            <div key={col.key} className="kanban__column">
              <div className="kanban__column-header">
                <span className="kanban__column-title">{col.title}</span>
                <span className="kanban__column-count">{colTasks.length}</span>
              </div>
              <div className="kanban__column-cards">
                {colTasks.length === 0 ? (
                  <p className="pixel-text kanban__empty">No tasks</p>
                ) : (
                  colTasks.map((task) => <TaskCard key={task.id} task={task} />)
                )}
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default KanbanBoard;
