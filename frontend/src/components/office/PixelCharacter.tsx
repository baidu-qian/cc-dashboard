import { useState, useEffect, useCallback } from 'react';
import type { ToolStatus } from '../../types';
import './PixelCharacter.css';

interface PixelCharacterProps {
  tool: ToolStatus;
  position: { x: number; y: number };
  color: string;
  showBubble: boolean;
  bubbleText: string;
  onClick: () => void;
}

function PixelCharacter({ tool, position, color, showBubble, bubbleText, onClick }: PixelCharacterProps) {
  const [bubbleVisible, setBubbleVisible] = useState(false);
  const [bubbleOpacity, setBubbleOpacity] = useState(0);

  useEffect(() => {
    if (showBubble && bubbleText) {
      setBubbleVisible(true);
      setBubbleOpacity(0);
      // Fade in
      requestAnimationFrame(() => setBubbleOpacity(1));
      // Fade out after 2.5s
      const timer = setTimeout(() => {
        setBubbleOpacity(0);
        setTimeout(() => setBubbleVisible(false), 300);
      }, 2500);
      return () => clearTimeout(timer);
    }
  }, [showBubble, bubbleText]);

  const handleClick = useCallback(() => {
    onClick();
  }, [onClick]);

  return (
    <div
      className="pixel-character"
      style={{ left: `${position.x}%`, top: `${position.y}%` }}
      onClick={handleClick}
      role="button"
      tabIndex={0}
      aria-label={`${tool.name} - ${tool.status}`}
    >
      {/* 像素小人 - 用 box-shadow 绘制 */}
      <div className="pixel-character__sprite" style={{ '--char-color': color } as React.CSSProperties}>
        <div className={`pixel-char pixel-char--${tool.type}`} />
        <div className="pixel-character__label">{tool.name}</div>
      </div>

      {/* 状态指示灯 */}
      <div className={`pixel-character__status pixel-character__status--${tool.status}`} />

      {/* 卡通气泡 */}
      {bubbleVisible && (
        <div className="pixel-character__bubble" style={{ opacity: bubbleOpacity }}>
          <div className="pixel-character__bubble-text">{bubbleText}</div>
          <div className="pixel-character__bubble-tail" />
        </div>
      )}
    </div>
  );
}

export default PixelCharacter;
