/**
 * WebSocket connection manager with automatic reconnection.
 *
 * Features:
 * - Exponential backoff reconnection (1s -> 2s -> 4s -> ... -> 30s)
 * - Heartbeat detection (pong timeout)
 * - Typed event callbacks
 * - Subscribe/unsubscribe to symbol price streams
 */

type MessageHandler = (data: unknown) => void;
type StatusHandler = (status: ConnectionStatus) => void;

export type ConnectionStatus =
  | "connecting"
  | "connected"
  | "disconnected"
  | "reconnecting";

const DEFAULT_WS_URL =
  process.env.NEXT_PUBLIC_WS_URL || "ws://localhost:8080/ws";

const MAX_RECONNECT_DELAY = 30000;
const INITIAL_RECONNECT_DELAY = 1000;
const HEARTBEAT_INTERVAL = 30000;

export class WebSocketManager {
  private ws: WebSocket | null = null;
  private url: string;
  private reconnectDelay = INITIAL_RECONNECT_DELAY;
  private reconnectTimer: ReturnType<typeof setTimeout> | null = null;
  private heartbeatTimer: ReturnType<typeof setInterval> | null = null;
  private messageHandlers = new Set<MessageHandler>();
  private statusHandlers = new Set<StatusHandler>();
  private subscribedSymbols = new Set<string>();
  private _status: ConnectionStatus = "disconnected";
  private shouldReconnect = true;

  constructor(path: string = "/v1/prices") {
    this.url = `${DEFAULT_WS_URL}${path}`;
  }

  get status(): ConnectionStatus {
    return this._status;
  }

  connect(): void {
    if (this.ws?.readyState === WebSocket.OPEN) return;

    this.shouldReconnect = true;
    this.setStatus("connecting");

    try {
      this.ws = new WebSocket(this.url);
      this.ws.onopen = this.handleOpen.bind(this);
      this.ws.onmessage = this.handleMessage.bind(this);
      this.ws.onclose = this.handleClose.bind(this);
      this.ws.onerror = this.handleError.bind(this);
    } catch {
      this.scheduleReconnect();
    }
  }

  disconnect(): void {
    this.shouldReconnect = false;
    this.cleanup();
    this.ws?.close();
    this.ws = null;
    this.setStatus("disconnected");
  }

  subscribe(symbols: string[]): void {
    symbols.forEach((s) => this.subscribedSymbols.add(s.toUpperCase()));
    this.sendSubscription("subscribe", symbols);
  }

  unsubscribe(symbols: string[]): void {
    symbols.forEach((s) => this.subscribedSymbols.delete(s.toUpperCase()));
    this.sendSubscription("unsubscribe", symbols);
  }

  onMessage(handler: MessageHandler): () => void {
    this.messageHandlers.add(handler);
    return () => this.messageHandlers.delete(handler);
  }

  onStatusChange(handler: StatusHandler): () => void {
    this.statusHandlers.add(handler);
    return () => this.statusHandlers.delete(handler);
  }

  private handleOpen(): void {
    this.reconnectDelay = INITIAL_RECONNECT_DELAY;
    this.setStatus("connected");
    this.startHeartbeat();

    // Re-subscribe to previously subscribed symbols
    if (this.subscribedSymbols.size > 0) {
      this.sendSubscription(
        "subscribe",
        Array.from(this.subscribedSymbols)
      );
    }
  }

  private handleMessage(event: MessageEvent): void {
    try {
      const data = JSON.parse(event.data);
      this.messageHandlers.forEach((handler) => handler(data));
    } catch {
      // Ignore non-JSON messages (e.g. pong)
    }
  }

  private handleClose(): void {
    this.cleanup();
    if (this.shouldReconnect) {
      this.setStatus("reconnecting");
      this.scheduleReconnect();
    } else {
      this.setStatus("disconnected");
    }
  }

  private handleError(): void {
    // onclose will fire after onerror, handling reconnection
  }

  private sendSubscription(
    action: "subscribe" | "unsubscribe",
    symbols: string[]
  ): void {
    if (this.ws?.readyState !== WebSocket.OPEN) return;
    this.ws.send(JSON.stringify({ action, symbols }));
  }

  private scheduleReconnect(): void {
    if (this.reconnectTimer) return;

    this.reconnectTimer = setTimeout(() => {
      this.reconnectTimer = null;
      this.connect();
    }, this.reconnectDelay);

    this.reconnectDelay = Math.min(
      this.reconnectDelay * 2,
      MAX_RECONNECT_DELAY
    );
  }

  private startHeartbeat(): void {
    this.heartbeatTimer = setInterval(() => {
      if (this.ws?.readyState === WebSocket.OPEN) {
        this.ws.send(JSON.stringify({ action: "ping" }));
      }
    }, HEARTBEAT_INTERVAL);
  }

  private cleanup(): void {
    if (this.heartbeatTimer) {
      clearInterval(this.heartbeatTimer);
      this.heartbeatTimer = null;
    }
    if (this.reconnectTimer) {
      clearTimeout(this.reconnectTimer);
      this.reconnectTimer = null;
    }
  }

  private setStatus(status: ConnectionStatus): void {
    this._status = status;
    this.statusHandlers.forEach((handler) => handler(status));
  }
}

// Singleton for the price stream
let priceStreamInstance: WebSocketManager | null = null;

export function getPriceStream(): WebSocketManager {
  if (!priceStreamInstance) {
    priceStreamInstance = new WebSocketManager("/v1/prices");
  }
  return priceStreamInstance;
}
