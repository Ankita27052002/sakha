import { afterEach, describe, expect, it, vi } from 'vitest';
import { CLOSE_UNAUTHORIZED, VedClient, type ConnectionState } from './client';
import type { IncomingMessage } from './protocol';

class FakeSocket {
  sent: string[] = [];
  onopen: (() => void) | null = null;
  onmessage: ((ev: { data: unknown }) => void) | null = null;
  onclose: ((ev: { code: number }) => void) | null = null;
  send(data: string): void {
    this.sent.push(data);
  }
  close(): void {
    this.onclose?.({ code: 1000 });
  }
}

const conn = { url: 'ws://127.0.0.1:1/ws', token: 'secret-token', appVersion: '0.1.0' };
const greeting = JSON.stringify({
  type: 'reply_chunk',
  id: 'm',
  ts: 1,
  data: { text: 'Hey', final: true },
});

function setup() {
  const sockets: FakeSocket[] = [];
  const states: ConnectionState[] = [];
  const messages: IncomingMessage[] = [];
  const client = new VedClient(
    conn,
    { onState: (s) => states.push(s), onMessage: (m) => messages.push(m) },
    () => {
      const s = new FakeSocket();
      sockets.push(s);
      return s as unknown as WebSocket;
    },
  );
  return { client, sockets, states, messages };
}

afterEach(() => vi.useRealTimers());

describe('VedClient', () => {
  it('sends hello with the token on open and becomes connected on first message', () => {
    const { client, sockets, states, messages } = setup();
    client.connect();
    const ws = sockets[0]!;
    ws.onopen?.();

    const hello = JSON.parse(ws.sent[0]!);
    expect(hello.type).toBe('hello');
    expect(hello.data.token).toBe('secret-token');
    expect(client.sendText('too early')).toBe(false);

    ws.onmessage?.({ data: greeting });
    expect(states).toEqual(['connecting', 'connected']);
    expect(messages).toHaveLength(1);
    expect(client.sendText('hi')).toBe(true);
    expect(JSON.parse(ws.sent[1]!).type).toBe('user_text');
  });

  it('reconnects with backoff after a normal close', () => {
    vi.useFakeTimers();
    const { client, sockets } = setup();
    client.connect();
    sockets[0]!.onclose?.({ code: 1006 });
    expect(sockets).toHaveLength(1);
    vi.advanceTimersByTime(250);
    expect(sockets).toHaveLength(2);
    sockets[1]!.onclose?.({ code: 1006 });
    vi.advanceTimersByTime(250);
    expect(sockets).toHaveLength(2); // backoff doubled to 500 ms
    vi.advanceTimersByTime(250);
    expect(sockets).toHaveLength(3);
  });

  it('does not reconnect after an auth rejection', () => {
    vi.useFakeTimers();
    const { client, sockets, states } = setup();
    client.connect();
    sockets[0]!.onclose?.({ code: CLOSE_UNAUTHORIZED });
    vi.advanceTimersByTime(10_000);
    expect(sockets).toHaveLength(1);
    expect(states.at(-1)).toBe('unauthorized');
  });
});
