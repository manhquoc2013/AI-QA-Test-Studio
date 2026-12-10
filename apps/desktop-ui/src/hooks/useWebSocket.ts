import { useCallback, useEffect, useRef, useState } from "react";
import type { WsEvent, WsEventName } from "../types/sop";
import { WS_EVENT_NAMES } from "../types/sop";

export type WsConnectionState = "connecting" | "open" | "closed";

type EventListener = (event: WsEvent) => void;

const BASE_BACKOFF_MS = 500;
const MAX_BACKOFF_MS = 15_000;

function isEventName(name: unknown): name is WsEventName {
  return (
    typeof name === "string" &&
    (WS_EVENT_NAMES as readonly string[]).includes(name)
  );
}

/**
 * Parses one inbound WS message into a typed §10.1 event.
 * Unknown event names, malformed JSON and non-object payloads are ignored
 * (F-025-BR-1 / AC-20): returns null instead of throwing.
 */
export function parseWsEvent(raw: string): WsEvent | null {
  let parsed: unknown;
  try {
    parsed = JSON.parse(raw);
  } catch {
    return null;
  }
  if (typeof parsed !== "object" || parsed === null) return null;
  const candidate = parsed as { event?: unknown; payload?: unknown };
  if (!isEventName(candidate.event)) return null;
  const payload =
    typeof candidate.payload === "object" && candidate.payload !== null
      ? candidate.payload
      : {};
  // Only the 8 §10.1 names ever reach here (isEventName); the cast is closed.
  return { event: candidate.event, payload } as WsEvent;
}

export interface UseWebSocketResult {
  connectionState: WsConnectionState;
  /** Subscribe to typed §10.1 events; returns an unsubscribe function. */
  subscribe: (listener: EventListener) => () => void;
  /** Send a JSON message. On a closed socket this is a no-op — never throws (AC-18). */
  send: (message: string) => void;
}

/**
 * Connects to the orchestrator WebSocket bridge, dispatches exactly the 8
 * events (the 7 §10.1 events plus M-015 `settings.changed`), and reconnects
 * with increasing backoff. Never throws when the
 * socket is closed (AC-18): send/close failures are swallowed by design.
 */
export function useWebSocket(
  url: string,
  token: string | null = null,
): UseWebSocketResult {
  const [connectionState, setConnectionState] =
    useState<WsConnectionState>("connecting");
  const listenersRef = useRef<Set<EventListener>>(new Set());
  const socketRef = useRef<WebSocket | null>(null);
  const attemptRef = useRef(0);
  const timerRef = useRef<ReturnType<typeof setTimeout> | null>(null);
  const disposedRef = useRef(false);

  const subscribe = useCallback((listener: EventListener) => {
    listenersRef.current.add(listener);
    return () => {
      listenersRef.current.delete(listener);
    };
  }, []);

  const send = useCallback((message: string) => {
    const socket = socketRef.current;
    // AC-18: sending on a closed/absent socket is handled, not thrown.
    if (!socket || socket.readyState !== WebSocket.OPEN) return;
    try {
      socket.send(message);
    } catch {
      // A send that races a close must not crash the UI.
    }
  }, []);

  useEffect(() => {
    disposedRef.current = false;

    const dispatch = (event: WsEvent) => {
      for (const listener of listenersRef.current) {
        try {
          listener(event);
        } catch {
          // A broken listener must not kill the socket loop.
        }
      }
    };

    const scheduleReconnect = () => {
      if (disposedRef.current) return;
      const delay = Math.min(
        BASE_BACKOFF_MS * 2 ** attemptRef.current,
        MAX_BACKOFF_MS,
      );
      attemptRef.current += 1;
      timerRef.current = setTimeout(connect, delay);
    };

    const connect = () => {
      if (disposedRef.current) return;
      setConnectionState("connecting");
      let socket: WebSocket;
      try {
        socket = new WebSocket(url);
      } catch {
        scheduleReconnect();
        return;
      }
      socketRef.current = socket;

      socket.onopen = () => {
        attemptRef.current = 0;
        // Handshake order (app/api/server.py): Origin -> accept -> token. The
        // shipped transport sends the token as the first frame.
        if (token) {
          try {
            socket.send(JSON.stringify({ token }));
          } catch {
            // A send racing a close must not break the reconnect loop.
          }
        }
        setConnectionState("open");
      };

      socket.onmessage = (msg: MessageEvent<string>) => {
        if (typeof msg.data !== "string") return;
        const event = parseWsEvent(msg.data);
        // AC-20: unknown or malformed events are ignored, never thrown.
        if (event) dispatch(event);
      };

      socket.onerror = () => {
        // Close always follows error; reconnect is handled there.
      };

      socket.onclose = () => {
        socketRef.current = null;
        setConnectionState("closed");
        // AC-17: reconnect with increasing backoff (delay grows per attempt).
        scheduleReconnect();
      };
    };

    connect();

    return () => {
      disposedRef.current = true;
      if (timerRef.current !== null) {
        clearTimeout(timerRef.current);
        timerRef.current = null;
      }
      const socket = socketRef.current;
      socketRef.current = null;
      if (socket) {
        try {
          socket.onclose = null;
          socket.close();
        } catch {
          // Closing a dead socket must not throw on unmount.
        }
      }
      listenersRef.current.clear();
    };
  }, [url, token]);

  return { connectionState, subscribe, send };
}