import type { ToolStatus } from '../../types';
import './ToolDetailPanel.css';

interface ToolDetailPanelProps {
  tool: ToolStatus;
  onClose: () => void;
}

function ToolDetailPanel({ tool, onClose }: ToolDetailPanelProps) {
  const totalCpu = tool.processes.reduce((s, p) => s + p.cpu_percent, 0);
  const totalMem = tool.processes.reduce((s, p) => s + p.memory_mb, 0);

  return (
    <div className="tool-detail">
      <div className="tool-detail__header">
        <div className="tool-detail__title-row">
          <span className={`tool-detail__status-dot tool-detail__status-dot--${tool.status}`} />
          <h2 className="tool-detail__name">{tool.name}</h2>
          <span className={`tool-detail__type tool-detail__type--${tool.type}`}>
            {tool.type.toUpperCase()}
          </span>
        </div>
        <button className="pixel-btn" onClick={onClose}>x</button>
      </div>

      <div className="tool-detail__summary">
        <div className="tool-detail__stat-card">
          <span className="tool-detail__stat-label">Instances</span>
          <span className="tool-detail__stat-value">{tool.instances}</span>
        </div>
        <div className="tool-detail__stat-card">
          <span className="tool-detail__stat-label">CPU</span>
          <span className="tool-detail__stat-value">{totalCpu.toFixed(1)}%</span>
        </div>
        <div className="tool-detail__stat-card">
          <span className="tool-detail__stat-label">Memory</span>
          <span className="tool-detail__stat-value">{totalMem.toFixed(0)}MB</span>
        </div>
      </div>

      <div className="tool-detail__section">
        <h3 className="tool-detail__section-title">Processes</h3>
        <div className="tool-detail__process-list">
          {tool.processes.map((proc) => (
            <div key={proc.pid} className="tool-detail__process">
              <span className="tool-detail__pid">PID {proc.pid}</span>
              <span className="tool-detail__proc-stat">CPU: {proc.cpu_percent}%</span>
              <span className="tool-detail__proc-stat">MEM: {proc.memory_mb}MB</span>
              <span className="tool-detail__proc-stat">Time: {proc.uptime}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

export default ToolDetailPanel;
