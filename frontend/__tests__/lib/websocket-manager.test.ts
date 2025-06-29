import { describe, it, expect, vi, beforeEach } from "vitest";
import { WebSocketManager } from "@/lib/websocket-manager";

// Mock WebSocket
class MockWebSocket {
  static OPEN = 1;
  static CLOSED = 3;

  readyState = MockWebSocket.OPEN;
  onopen: (() => void) | null = null;
  onclose: (() => void) | null = null;
  onmessage: ((event: { data: string }) => void) | null = null;
  onerror: (() => void) | null = null;
  sent: string[] = [];

  constructor(public url: string) {
    // Auto-trigger onopen in next tick
    setTimeout(() => this.onopen?.(), 0);
  }

  send(data: string) {
    this.sent.push(data);
  }

  close() {
    this.readyState = MockWebSocket.CLOSED;
    this.onclose?.();
  }
}

vi.stubGlobal("WebSocket", MockWebSocket);

describe("WebSocketManager", () => {
  let manager: WebSocketManager;

  beforeEach(() => {
    manager = new WebSocketManager("/test");
  });

  it("starts in disconnected state", () => {
    expect(manager.status).toBe("disconnected");
  });

  it("transitions to connecting on connect()", () => {
    manager.connect();
    expect(manager.status).toBe("connecting");
  });

  it("calls status handlers on status change", () => {
    const handler = vi.fn();
    manager.onStatusChange(handler);
    manager.connect();
    expect(handler).toHaveBeenCalledWith("connecting");
  });

  it("unsubscribes status handler on cleanup", () => {
    const handler = vi.fn();
    const unsubscribe = manager.onStatusChange(handler);
    unsubscribe();
    manager.connect();
    // Handler should not be called after unsubscribe
    expect(handler).not.toHaveBeenCalled();
  });

  it("transitions to disconnected on disconnect()", () => {
    manager.connect();
    manager.disconnect();
    expect(manager.status).toBe("disconnected");
  });

  it("calls message handlers on incoming messages", async () => {
    const handler = vi.fn();
    manager.onMessage(handler);
    manager.connect();

    // Wait for onopen
    await new Promise((r) => setTimeout(r, 10));

    // Simulate incoming message
    const ws = (manager as unknown as { ws: MockWebSocket }).ws;
    ws.onmessage?.({ data: JSON.stringify({ type: "test" }) });

    expect(handler).toHaveBeenCalledWith({ type: "test" });
  });
});
