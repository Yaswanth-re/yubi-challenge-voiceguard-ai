import api from './api';
import type { Conversation, ConversationEvent, PaginatedResponse } from '../types';

export const conversationsService = {
  async ingestEvent(event: Record<string, unknown>): Promise<{ event_id: string; status: string }> {
    const res = await api.post('/conversations/events', event);
    return res.data;
  },

  async ingestBatch(events: Record<string, unknown>[]): Promise<{ ingested: number; errors: number }> {
    const res = await api.post('/conversations/batch', { events });
    return res.data;
  },

  async list(params: { page?: number; page_size?: number; agent_id?: string; status?: string; search?: string }): Promise<PaginatedResponse<Conversation>> {
    const res = await api.get<PaginatedResponse<Conversation>>('/conversations', { params });
    return res.data;
  },

  async get(conversationId: string): Promise<Conversation> {
    const res = await api.get<Conversation>(`/conversations/${conversationId}`);
    return res.data;
  },

  async getEvents(conversationId: string): Promise<ConversationEvent[]> {
    const res = await api.get<ConversationEvent[]>(`/conversations/${conversationId}/events`);
    return res.data;
  },
};
