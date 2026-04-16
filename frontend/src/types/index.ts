/**
 * TypeScript type definitions aligned with backend Pydantic schemas.
 * @see backend/app/schemas/api.py
 * @see backend/app/core/agent.py (AgentState)
 */

// --- Agent types ---

export type AgentStatus = "idle" | "working" | "waiting" | "error" | "stopped";

export type ModelType = 'claude' | 'openai' | 'gemini';

export interface Agent {
  id: string;
  name: string;
  model_type: ModelType;
  status: AgentStatus;
  system_prompt: string | null;
  parent_agent_id: string | null;
  created_at: string;
  updated_at: string;
}

export interface AgentCreate {
  name: string;
  model_type: string;
  system_prompt?: string;
}

export interface AgentStatusResponse {
  id: string;
  name: string;
  status: string;
  summary: string;
  tokens: TokenUsage;
}

// --- Task types ---

export type TaskStatus = "backlog" | "in_progress" | "needs_input" | "complete" | "failed";

export interface Task {
  id: string;
  title: string;
  description: string | null;
  status: TaskStatus;
  priority: number;
  agent_id: string | null;
  parent_task_id: string | null;
  created_at: string;
  updated_at: string;
}

// --- Token / Stats types ---

export interface TokenUsage {
  prompt_tokens: number;
  completion_tokens: number;
  total_tokens: number;
}

export interface TokenUsageResponse extends TokenUsage {
  estimated_cost_usd: number | null;
}

export interface GlobalStats {
  total_agents: number;
  active_agents: number;
  total_tokens: number;
  agents: AgentStatusResponse[];
}

// --- WebSocket types ---

export interface WSMessage {
  type: string;
  agent_id?: string | null;
  data?: Record<string, unknown>;
}

// --- Message types ---

export interface MessageResponse {
  id: string;
  agent_id: string;
  role: string;
  content: string;
  token_count: number;
  created_at: string;
}

// --- Tool monitor types ---

export interface ToolProcess {
  pid: number;
  cpu_percent: number;
  memory_mb: number;
  uptime: string;
}

export interface ToolStatus {
  name: string;
  type: string; // "cli" | "ide"
  status: string; // "running" | "stopped"
  instances: number;
  processes: ToolProcess[];
}
