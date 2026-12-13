import { useEffect, useState } from "react";

export function useQuoteSocket(symbol: string) {
  const [liveQuote, setLiveQuote] = useState<any>(null);
  const [wsStatus, setWsStatus] = useState<"connecting" | "connected" | "disconnected">("connecting");
  const [heartbeatUtc, setHeartbeatUtc] = useState<string | null>(null);

  useEffect(() => {
    if (!symbol) return;
    let active = true;
    let ws: WebSocket | null = null;
    let retryTimer: number | null = null;

    function connect(attempt = 0) {
      if (!active) return;
      setWsStatus("connecting");
      const proto = window.location.protocol === "https:" ? "wss:" : "ws:";
      const url = `${proto}//${window.location.host}/api/v1/markets/ws/quotes/${encodeURIComponent(symbol)}`;
      ws = new WebSocket(url);

      ws.onopen = () => {
        if (active) setWsStatus("connected");
      };
      ws.onmessage = (ev) => {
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
      ws.onerror = () => {
        ws?.close();
      };
      ws.onclose = () => {
        if (!active) return;
        setWsStatus("disconnected");
        const delay = Math.min(30000, 2000 * Math.pow(2, attempt));
        retryTimer = window.setTimeout(() => connect(attempt + 1), delay);
      };
    }

    connect();
    return () => {
      active = false;
      if (retryTimer) window.clearTimeout(retryTimer);
      ws?.close();
    };
  }, [symbol]);

  return { liveQuote, wsStatus, heartbeatUtc };
}
