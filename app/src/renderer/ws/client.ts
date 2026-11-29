import type { BackendConnection } from '../../shared/bridge';
import { makeMessage, parseIncoming, type IncomingMessage, type UserTextMsg } from './protocol';

export type ConnectionState = 'connecting' | 'connected' | 'disconnected' | 'unauthorized';

/** Close codes sent by the backend (backend/ved/server.py). */
export const CLOSE_UNAUTHORIZED = 4401;

export interface ClientEvents {
  onMessage: (msg: IncomingMessage) => void;
  onState: (state: ConnectionState) => void;
}

export type SocketFactory = (url: string) => WebSocket;

const INITIAL_RETRY_MS = 250;

/**
 * Single connection to the local backend. Sends `hello` with the startup token on open and
 * reconnects with backoff (the backend may still be booting), except after an auth rejection.
 * The connection counts as established once the backend sends its first message after hello.
 */
export class VedClient {
  private socket: WebSocket | null = null;
  private connected = false;
  private stopped = false;
  private retryMs = INITIAL_RETRY_MS;
  private retryTimer: ReturnType<typeof setTimeout> | null = null;

  constructor(
    private readonly conn: BackendConnection,
    private readonly events: ClientEvents,
    private readonly createSocket: SocketFactory = (url) => new WebSocket(url),
    private readonly maxRetryMs = 4000,
  ) {}

  get isConnected(): boolean {
    return this.connected;
  }

  connect(): void {
    this.stopped = false;
    this.events.onState('connecting');
    const ws = this.createSocket(this.conn.url);
    this.socket = ws;

    ws.onopen = () => {
      const hello = makeMessage('hello', {
        token: this.conn.token,
        app_version: this.conn.appVersion,
      });
      ws.send(JSON.stringify(hello));
    };

    ws.onmessage = (ev: MessageEvent) => {
      if (typeof ev.data !== 'string') return;
      const msg = parseIncoming(ev.data);
      if (!msg) return;
      if (!this.connected) {
        this.connected = true;
        this.retryMs = INITIAL_RETRY_MS;
        this.events.onState('connected');
      }
      this.events.onMessage(msg);
    };

    ws.onclose = (ev: CloseEvent) => {
      this.socket = null;
      this.connected = false;
      if (ev.code === CLOSE_UNAUTHORIZED) {
        this.events.onState('unauthorized');
        return;
      }
      this.events.onState('disconnected');
      this.scheduleReconnect();
    };
  }

  sendText(text: string): boolean {
    if (!this.socket || !this.connected) return false;
    this.socket.send(JSON.stringify(makeMessage<UserTextMsg>('user_text', { text })));
    return true;
  }

  close(): void {
    this.stopped = true;
    if (this.retryTimer) clearTimeout(this.retryTimer);
    this.socket?.close();
  }

  private scheduleReconnect(): void {
    if (this.stopped) return;
    const delay = this.retryMs;
    this.retryMs = Math.min(this.retryMs * 2, this.maxRetryMs);
    this.retryTimer = setTimeout(() => this.connect(), delay);
  }
}
