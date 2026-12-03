import { useState, useEffect, useRef, useCallback } from 'react';
import type { MonitoringEvent } from '../types';

export function useWebSocket(url?: string) {
  const [events, setEvents] = useState<MonitoringEvent[]>([]);
  const [isConnected, setIsConnected] = useState(false);
  const wsRef = useRef<WebSocket | null>(null);
  const reconnectTimeoutRef = useRef<ReturnType<typeof setTimeout>>();

  const connect = useCallback(() => {
    const wsUrl = url || `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws/monitoring`;
    const token = localStorage.getItem('access_token');
    const fullUrl = token ? `${wsUrl}?token=${token}` : wsUrl;

    try {
      const ws = new WebSocket(fullUrl);
      wsRef.current = ws;

      ws.onopen = () => setIsConnected(true);
      ws.onclose = () => {
        setIsConnected(false);
        reconnectTimeoutRef.current = setTimeout(connect, 5000);
      };
      ws.onerror = () => ws.close();
      ws.onmessage = (event) => {
        try {
          const data = JSON.parse(event.data) as MonitoringEvent;
          setEvents((prev) => [data, ...prev].slice(0, 200));
        } catch {
          // ignore malformed messages
        }
      };
    } catch {
      reconnectTimeoutRef.current = setTimeout(connect, 5000);
    }
  }, [url]);

  useEffect(() => {
    connect();
    return () => {
      wsRef.current?.close();
      if (reconnectTimeoutRef.current) clearTimeout(reconnectTimeoutRef.current);
    };
  }, [connect]);

  const clearEvents = useCallback(() => setEvents([]), []);

  return { events, isConnected, clearEvents };
}

export function usePollingMonitor(intervalMs = 5000) {
  const [events, setEvents] = useState<MonitoringEvent[]>([]);
  const [isPolling, setIsPolling] = useState(false);

  useEffect(() => {
    setIsPolling(true);
    const fetchEvents = async () => {
      try {
        const { default: api } = await import('../services/api');
        const res = await api.get<MonitoringEvent[]>('/monitoring/events', { params: { limit: 50 } });
        setEvents(res.data);
      } catch {
        // silent poll failure
      }
    };

    fetchEvents();
    const interval = setInterval(fetchEvents, intervalMs);
    return () => {
      clearInterval(interval);
      setIsPolling(false);
    };
  }, [intervalMs]);

  return { events, isPolling };
}
