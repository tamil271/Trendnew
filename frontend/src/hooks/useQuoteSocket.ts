import { useEffect, useState } from "react";

export function useQuoteSocket(symbol: string) {
  const [liveQuote, setLiveQuote] = useState<any>(null);
  const [wsStatus, setWsStatus] = useState<"connecting" | "connected" | "disconnected">("connecting");
  const [heartbeatUtc, setHeartbeatUtc] = useState<string | null>(null);

  useEffect(() => {
    if (!symbol) return;
    let active = true;
    let ws: WebSocket | null = null;
    let connectTimer: number | null = null;
    let retryTimer: number | null = null;

    function connect(attempt = 0) {
      if (!active) return;
      setWsStatus("connecting");
      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      const url = `${proto}//${window.location.host}/api/v1/markets/ws/quotes/${encodeURIComponent(symbol)}`;
      const socket = new WebSocket(url);
      ws = socket;

      socket.onopen = () => {
        if (!active) {
          socket.close();
          return;
        }
        setWsStatus("connected");
      };
      socket.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "quote" && active) {
            setLiveQuote(msg.quote);
            setHeartbeatUtc(msg.heartbeat_utc);
          }
        } catch {
          // ignore malformed frame
        }
      };
      socket.onerror = () => {
        if (socket.readyState === WebSocket.OPEN) {
          socket.close();
        }
      };
      socket.onclose = () => {
        if (!active) return;
        setWsStatus("disconnected");
        const delay = Math.min(30000, 2000 * Math.pow(2, attempt));
        retryTimer = window.setTimeout(() => connect(attempt + 1), delay);
      };
    }

    // Defer slightly so React StrictMode double-mount cancels before opening a throwaway socket
    connectTimer = window.setTimeout(() => connect(), 60);
    return () => {
      active = false;
      if (connectTimer) window.clearTimeout(connectTimer);
      if (retryTimer) window.clearTimeout(retryTimer);
      if (ws && ws.readyState === WebSocket.OPEN) {
        ws.close();
      }
    };
  }, [symbol]);

  return { liveQuote, wsStatus, heartbeatUtc };
}
