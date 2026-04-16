import { useEffect } from 'react';
import { useAgentStore } from '../../stores/agentStore';
import './ToolMonitor.css';

function ToolMonitor() {
  const tools = useAgentStore((s) => s.tools);
  const fetchTools = useAgentStore((s) => s.fetchTools);

  useEffect(() => {
    fetchTools();
    const interval = setInterval(fetchTools, 5000);
    return () => clearInterval(interval);
  }, [fetchTools]);

  if (tools.length === 0) {
    return (
      <div className="tool-monitor">
        <div className="tool-monitor__header">
          <span className="tool-monitor__title">Vibe Coding Tools</span>
        </div>
        <p className="tool-monitor__empty pixel-text">No AI coding tools detected</p>
      </div>
    );
  }

  const totalCpu = tools.reduce((sum, t) =>
    sum + t.processes.reduce((s, p) => s + p.cpu_percent, 0), 0);
  const totalMem = tools.reduce((sum, t) =>
    sum + t.processes.reduce((s, p) => s + p.memory_mb, 0), 0);

  return (
    <div className="tool-monitor">
      <div className="tool-monitor__header">
        <span className="tool-monitor__title">Vibe Coding Tools</span>
        <div className="tool-monitor__summary">
          <span className="tool-monitor__stat">{tools.length} tools</span>
          <span className="tool-monitor__stat">CPU: {totalCpu.toFixed(1)}%</span>
          <span className="tool-monitor__stat">MEM: {totalMem.toFixed(0)}MB</span>
        </div>
      </div>
      <div className="tool-monitor__grid">
        {tools.map((tool) => {
          const cpu = tool.processes.reduce((s, p) => s + p.cpu_percent, 0);
          const mem = tool.processes.reduce((s, p) => s + p.memory_mb, 0);
          return (
            <div key={tool.name} className="tool-card">
              <div className="tool-card__header">
                <span className={`tool-card__indicator tool-card__indicator--${tool.status}`} />
                <span className="tool-card__name">{tool.name}</span>
                <span className={`tool-card__type tool-card__type--${tool.type}`}>
                  {tool.type.toUpperCase()}
                </span>
              </div>
              <div className="tool-card__stats">
                <div className="tool-card__stat">
                  <span className="tool-card__label">Instances</span>
                  <span className="tool-card__value">{tool.instances}</span>
                </div>
                <div className="tool-card__stat">
                  <span className="tool-card__label">CPU</span>
                  <span className="tool-card__value">{cpu.toFixed(1)}%</span>
                </div>
                <div className="tool-card__stat">
                  <span className="tool-card__label">Memory</span>
                  <span className="tool-card__value">{mem.toFixed(0)}MB</span>
                </div>
                <div className="tool-card__stat">
                  <span className="tool-card__label">Uptime</span>
                  <span className="tool-card__value">{tool.processes[0]?.uptime || '-'}</span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );
}

export default ToolMonitor;
