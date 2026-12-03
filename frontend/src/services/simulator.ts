import api from './api';

export const simulatorService = {
  async generateConversation(data: {
    agent_id: string;
    agent_version: string;
    scenario?: string;
    num_turns?: number;
    inject_adversarial?: boolean;
    adversarial_type?: string;
  }): Promise<{ conversation_id: string; events: Record<string, unknown>[] }> {
    const res = await api.post('/simulator/generate', data);
    return res.data;
  },

  async submitToIngestion(data: { events: Record<string, unknown>[] }): Promise<{ ingested: number; conversation_id: string }> {
    const res = await api.post('/simulator/submit', data);
    return res.data;
  },

  async runFullSimulation(data: {
    agent_id: string;
    agent_version: string;
    num_conversations?: number;
    include_adversarial?: boolean;
  }): Promise<{ conversations_created: number; evaluations_triggered: number; violations_found: number }> {
    const res = await api.post('/simulator/run', data);
    return res.data;
  },
};
