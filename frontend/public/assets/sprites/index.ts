export const SPRITE_PATHS = {
  agent: '/assets/sprites/agents.svg',
  officeBg: '/assets/sprites/office-bg.svg',
} as const;

export const AGENT_SPRITE = {
  WIDTH: 32,
  HEIGHT: 32,
  FRAME_DURATION: 150,
  STATES: {
    idle: { x: 0, y: 0 },
    working: { x: 32, y: 0 },
    waiting: { x: 64, y: 0 },
    error: { x: 96, y: 0 },
    stopped: { x: 128, y: 0 },
  },
} as const;
