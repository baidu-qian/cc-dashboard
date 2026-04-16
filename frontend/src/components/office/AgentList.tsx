import { useState, useEffect, useCallback } from 'react';
import { useAgentStore } from '../../stores/agentStore';
import type { ToolStatus } from '../../types';
import PixelCharacter from './PixelCharacter';
import './AgentList.css';

// 工具 → 场景工位坐标（百分比）
const TOOL_POSITIONS: Record<string, { x: number; y: number }> = {
  'Claude Code': { x: 20, y: 55 },
  'Trae':        { x: 50, y: 55 },
  'Cursor':      { x: 80, y: 55 },
  '_default':    { x: 50, y: 80 },
};

// 工具 → 颜色（hue-rotate 角度）
const TOOL_COLORS: Record<string, string> = {
  'Claude Code': '0deg',     // 默认蓝色
  'Trae':        '120deg',   // 绿色调
  'Cursor':      '240deg',   // 紫色调
  '_default':    '60deg',    // 黄色调
};

// 气泡文案池
const BUBBLE_TEXTS: Record<string, string[]> = {
  'Claude Code': ['正在编码...', '思考中...', '分析代码...', '修复 Bug 中...', '写代码中...'],
  'Trae':        ['编辑代码中...', 'AI 补全中...', '重构文件...', '调试中...'],
  'Cursor':      ['AI 编码中...', '生成代码...', '代码审查中...'],
  '_default':    ['工作中...', '思考中...', '处理任务...'],
};

function AgentList({ onToolSelect }: { onToolSelect?: (tool: ToolStatus | null) => void }) {
  const tools = useAgentStore((s) => s.tools);
  const fetchTools = useAgentStore((s) => s.fetchTools);

  const [bubbleTarget, setBubbleTarget] = useState<number>(-1); // 当前显示气泡的工具索引
  const [bubbleText, setBubbleText] = useState('');

  useEffect(() => {
    fetchTools();
    const interval = setInterval(fetchTools, 5000);
    return () => clearInterval(interval);
  }, [fetchTools]);

  // 气泡轮换
  useEffect(() => {
    if (tools.length === 0) return;

    const bubbleInterval = setInterval(() => {
      const idx = Math.floor(Math.random() * tools.length);
      const tool = tools[idx];
      if (!tool) return;
      const texts = BUBBLE_TEXTS[tool.name] ?? BUBBLE_TEXTS['_default'];
      if (!texts) return;
      const text = `${tool.name}: ${texts[Math.floor(Math.random() * texts.length)]}`;
      setBubbleTarget(idx);
      setBubbleText(text);
    }, 4000);

    return () => clearInterval(bubbleInterval);
  }, [tools]);

  const handleClick = useCallback((tool: ToolStatus) => {
    if (onToolSelect) {
      onToolSelect(tool);
    }
  }, [onToolSelect]);

  const getPosition = (toolName: string) => TOOL_POSITIONS[toolName] ?? TOOL_POSITIONS['_default']!;
  const getColor = (toolName: string) => TOOL_COLORS[toolName] ?? TOOL_COLORS['_default']!;

  return (
    <div className="agent-list">
      {/* 场景区域 */}
      <div className="agent-list__scene">
        {/* 办公室背景 */}
        <div className="agent-list__office-bg" />

        {/* 像素小人 */}
        {tools.map((tool, idx) => (
          <PixelCharacter
            key={tool.name}
            tool={tool}
            position={getPosition(tool.name)}
            color={getColor(tool.name)}
            showBubble={bubbleTarget === idx}
            bubbleText={bubbleTarget === idx ? bubbleText : ''}
            onClick={() => handleClick(tool)}
          />
        ))}

        {/* 空状态 */}
        {tools.length === 0 && (
          <div className="agent-list__empty">
            <p className="pixel-text">No AI tools detected...</p>
          </div>
        )}
      </div>

      {/* 底部工具栏 - 保留简化版 */}
      <div className="agent-list__toolbar">
        <span className="pixel-text">
          {tools.length > 0
            ? `${tools.length} tools running`
            : 'Scanning...'}
        </span>
      </div>
    </div>
  );
}

export default AgentList;
