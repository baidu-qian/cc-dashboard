import type { Task } from '../../types';
import { useAgentStore } from '../../stores/agentStore';
import './TaskCard.css';

interface TaskCardProps {
  task: Task;
}

const NEXT_STATUS: Record<string, string> = {
  backlog: 'in_progress',
  in_progress: 'complete',
  needs_input: 'in_progress',
  complete: 'backlog',
  failed: 'backlog',
};

const STATUS_LABEL: Record<string, string> = {
  backlog: 'Start',
  in_progress: 'Complete',
  needs_input: 'Resume',
  complete: 'Reopen',
  failed: 'Retry',
};

function TaskCard({ task }: TaskCardProps) {
  const updateTaskStatus = useAgentStore((s) => s.updateTaskStatus);
  const agents = useAgentStore((s) => s.agents);
  const assignedAgent = task.agent_id ? agents.find((a) => a.id === task.agent_id) : null;

  const handleAdvance = () => {
    const next = NEXT_STATUS[task.status] || 'backlog';
    updateTaskStatus(task.id, next);
  };

  return (
    <div className={`task-card task-card--${task.status}`}>
      <div className="task-card__header">
        <span className="task-card__title">{task.title}</span>
        {task.priority > 0 && <span className="task-card__priority">P{task.priority}</span>}
      </div>
      {task.description && (
        <p className="task-card__desc">{task.description}</p>
      )}
      <div className="task-card__footer">
        {assignedAgent && (
          <span className="task-card__agent">{assignedAgent.name}</span>
        )}
        <button className="pixel-btn pixel-btn--small task-card__advance" onClick={handleAdvance}>
          {STATUS_LABEL[task.status] || 'Advance'}
        </button>
      </div>
    </div>
  );
}

export default TaskCard;
