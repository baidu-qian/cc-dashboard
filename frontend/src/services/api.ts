import type {
  Agent,
  AgentCreate,
  MessageResponse,
  GlobalStats,
  TokenUsageResponse,
  Task,
  ToolStatus,
} from '../types';

const API_BASE = '/api';

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { 'Content-Type': 'application/json', ...options?.headers },
    ...options,
  });
  if (!res.ok) {
    const error = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(error.detail || `API error ${res.status}`);
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}

export const agentApi = {
  list: () => request<Agent[]>('/agents'),
  get: (id: string) => request<Agent>(`/agents/${id}`),
  create: (data: AgentCreate) =>
    request<Agent>('/agents', {
      method: 'POST',
      body: JSON.stringify(data),
    }),
  delete: (id: string) => request<void>(`/agents/${id}`, { method: 'DELETE' }),
  chat: (id: string, content: string) =>
    request<MessageResponse>(`/agents/${id}/chat`, {
      method: 'POST',
      body: JSON.stringify({ content }),
    }),
  pause: (id: string) =>
    request<void>(`/agents/${id}/pause`, { method: 'POST' }),
  resume: (id: string) =>
    request<void>(`/agents/${id}/resume`, { method: 'POST' }),
  stop: (id: string) =>
    request<void>(`/agents/${id}/stop`, { method: 'POST' }),
};

export const statsApi = {
  getGlobal: () => request<GlobalStats>('/stats'),
  getAgent: (id: string) => request<TokenUsageResponse>(`/stats/agents/${id}`),
};

export const taskApi = {
  list: () => request<Task[]>('/tasks'),
  create: (data: { title: string; description?: string; priority?: number; agent_id?: string }) =>
    request<Task>('/tasks', { method: 'POST', body: JSON.stringify(data) }),
  update: (id: string, data: { status?: string; agent_id?: string }) =>
    request<Task>(`/tasks/${id}`, { method: 'PATCH', body: JSON.stringify(data) }),
};

export const toolsApi = {
  getStatus: () => request<ToolStatus[]>('/tools/status'),
};
