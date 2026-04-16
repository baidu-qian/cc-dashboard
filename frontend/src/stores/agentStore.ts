import { create } from 'zustand';
import { agentApi, statsApi, taskApi, toolsApi } from '../services/api';
import type {
  Agent,
  AgentCreate,
  MessageResponse,
  GlobalStats,
  WSMessage,
  AgentStatus,
  Task,
  ToolStatus,
} from '../types';

function getErrorMessage(e: unknown): string {
  return e instanceof Error ? e.message : 'Unknown error';
}

interface AgentStore {
  // State
  agents: Agent[];
  selectedAgentId: string | null;
  messages: MessageResponse[];
  globalStats: GlobalStats | null;
  isLoading: boolean;
  error: string | null;
  wsConnected: boolean;
  tasks: Task[];

  tools: ToolStatus[];
  fetchTools: () => Promise<void>;

  // Actions
  fetchAgents: () => Promise<void>;
  selectAgent: (id: string | null) => void;
  createAgent: (data: AgentCreate) => Promise<void>;
  deleteAgent: (id: string) => Promise<void>;
  sendMessage: (agentId: string, content: string) => Promise<void>;
  pauseAgent: (id: string) => Promise<void>;
  resumeAgent: (id: string) => Promise<void>;
  stopAgent: (id: string) => Promise<void>;
  fetchStats: () => Promise<void>;
  fetchTasks: () => Promise<void>;
  createTask: (title: string) => Promise<void>;
  updateTaskStatus: (id: string, status: string) => Promise<void>;

  // WebSocket message handler (called by useWebSocket hook)
  handleWSMessage: (msg: WSMessage) => void;
}

export const useAgentStore = create<AgentStore>((set, get) => ({
  agents: [],
  selectedAgentId: null,
  messages: [],
  globalStats: null,
  isLoading: false,
  error: null,
  wsConnected: false,
  tasks: [],
  tools: [],

  fetchTools: async () => {
    try {
      const tools = await toolsApi.getStatus();
      set({ tools });
    } catch (e) {
      // 静默失败 - 工具状态是可选功能
      console.warn('Failed to fetch tools status:', e);
    }
  },

  fetchAgents: async () => {
    set({ isLoading: true, error: null });
    try {
      const agents = await agentApi.list();
      set({ agents, isLoading: false });
    } catch (e) {
      set({ error: getErrorMessage(e), isLoading: false });
    }
  },

  selectAgent: (id) => set({ selectedAgentId: id, messages: [] }),

  createAgent: async (data) => {
    try {
      const agent = await agentApi.create(data);
      set((s) => ({ agents: [...s.agents, agent] }));
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  deleteAgent: async (id) => {
    try {
      await agentApi.delete(id);
      set((s) => ({
        agents: s.agents.filter((a) => a.id !== id),
        selectedAgentId: s.selectedAgentId === id ? null : s.selectedAgentId,
      }));
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  sendMessage: async (agentId, content) => {
    const userMsg: MessageResponse = {
      id: crypto.randomUUID(),
      agent_id: agentId,
      role: 'user',
      content,
      token_count: 0,
      created_at: new Date().toISOString(),
    };
    set((s) => ({ messages: [...s.messages, userMsg] }));
    try {
      const msg = await agentApi.chat(agentId, content);
      set((s) => ({ messages: [...s.messages, msg] }));
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  pauseAgent: async (id) => {
    try {
      await agentApi.pause(id);
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  resumeAgent: async (id) => {
    try {
      await agentApi.resume(id);
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  stopAgent: async (id) => {
    try {
      await agentApi.stop(id);
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  fetchStats: async () => {
    try {
      const stats = await statsApi.getGlobal();
      set({ globalStats: stats });
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  fetchTasks: async () => {
    try {
      const tasks = await taskApi.list();
      set({ tasks });
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  createTask: async (title) => {
    try {
      const task = await taskApi.create({ title });
      set((s) => ({ tasks: [...s.tasks, task] }));
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  updateTaskStatus: async (id, status) => {
    try {
      const updated = await taskApi.update(id, { status });
      set((s) => ({
        tasks: s.tasks.map((t) => (t.id === id ? updated : t)),
      }));
    } catch (e) {
      set({ error: getErrorMessage(e) });
    }
  },

  handleWSMessage: (msg) => {
    const { agents } = get();

    switch (msg.type) {
      case 'agent_status_changed': {
        const agentId = msg.agent_id;
        if (!agentId) break;
        const rawStatus = msg.data?.status;
        const validStatuses: AgentStatus[] = ['idle', 'working', 'waiting', 'error', 'stopped'];
        const newStatus = typeof rawStatus === 'string' && validStatuses.includes(rawStatus as AgentStatus)
          ? (rawStatus as AgentStatus)
          : undefined;
        set({
          agents: agents.map((a) =>
            a.id === agentId
              ? {
                  ...a,
                  ...(newStatus ? { status: newStatus } : {}),
                  updated_at: new Date().toISOString(),
                }
              : a
          ),
        });
        break;
      }

      case 'agent_message': {
        const agentId = msg.agent_id;
        if (!agentId) break;
        const content = msg.data?.content as string | undefined;
        if (content) {
          set((s) => ({
            messages: [
              ...s.messages,
              {
                id: crypto.randomUUID(),
                agent_id: agentId,
                role: 'assistant',
                content,
                token_count: 0,
                created_at: new Date().toISOString(),
              },
            ],
          }));
        }
        break;
      }

      case 'agent_created': {
        get().fetchAgents();
        break;
      }

      case 'agent_destroyed': {
        const agentId = msg.agent_id;
        if (!agentId) break;
        set((s) => ({ agents: s.agents.filter((a) => a.id !== agentId) }));
        break;
      }

      case 'token_usage_updated': {
        get().fetchStats();
        break;
      }

      case 'task_status_changed': {
        get().fetchTasks();
        break;
      }

      default:
        break;
    }
  },
}));
