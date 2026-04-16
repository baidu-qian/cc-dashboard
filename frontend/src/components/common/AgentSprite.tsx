import { AGENT_SPRITE, SPRITE_PATHS } from '../../assets/sprites/index';

interface AgentSpriteProps {
  status: string;
  size?: number;
  className?: string;
}

const validStates = ['idle', 'working', 'waiting', 'error', 'stopped'] as const;

function AgentSprite({ status, size = 64, className = '' }: AgentSpriteProps) {
  const stateKey: keyof typeof AGENT_SPRITE.STATES = validStates.includes(status as typeof validStates[number])
    ? (status as keyof typeof AGENT_SPRITE.STATES)
    : 'idle';
  const coords = AGENT_SPRITE.STATES[stateKey];
  const scale = size / AGENT_SPRITE.WIDTH;

  return (
    <div
      className={`agent-sprite ${className}`}
      style={{
        width: size,
        height: size,
        imageRendering: 'pixelated',
        overflow: 'hidden',
      }}
    >
      <img
        src={SPRITE_PATHS.agent}
        alt={`Agent ${status}`}
        style={{
          width: AGENT_SPRITE.WIDTH * 5 * scale,
          height: AGENT_SPRITE.HEIGHT * scale,
          transform: `translateX(-${coords.x * scale}px)`,
          imageRendering: 'pixelated',
        }}
        draggable={false}
      />
    </div>
  );
}

export default AgentSprite;
