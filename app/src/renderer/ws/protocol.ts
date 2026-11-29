/**
 * WebSocket message types (spec section 9).
 * Keep in sync with backend/ved/protocol.py; both sides must change together.
 */

export interface Envelope<T extends string = string, D = unknown> {
  type: T;
  id: string;
  ts: number;
  data: D;
}

// frontend -> backend
export type HelloMsg = Envelope<'hello', { token: string; app_version: string }>;
export type UserTextMsg = Envelope<'user_text', { text: string }>;
export type OutgoingMessage = HelloMsg | UserTextMsg;

// backend -> frontend
export type ReplyChunkMsg = Envelope<
  'reply_chunk',
  { text: string; final: boolean; reply_to?: string }
>;
export type ErrorMsg = Envelope<'error', { message: string }>;
export type IncomingMessage = ReplyChunkMsg | ErrorMsg | Envelope;

let counter = 0;

export function newId(): string {
  counter += 1;
  return `msg_${Date.now().toString(36)}_${counter}`;
}

export function makeMessage<M extends OutgoingMessage>(type: M['type'], data: M['data']): M {
  return { type, id: newId(), ts: Math.floor(Date.now() / 1000), data } as M;
}

function isRecord(v: unknown): v is Record<string, unknown> {
  return typeof v === 'object' && v !== null && !Array.isArray(v);
}

/** Parse and validate an incoming frame. Returns null for anything that isn't a valid envelope. */
export function parseIncoming(raw: string): IncomingMessage | null {
  let value: unknown;
  try {
    value = JSON.parse(raw);
  } catch {
    return null;
  }
  if (
    !isRecord(value) ||
    typeof value['type'] !== 'string' ||
    typeof value['id'] !== 'string' ||
    typeof value['ts'] !== 'number' ||
    !isRecord(value['data'])
  ) {
    return null;
  }
  const data = value['data'];
  if (value['type'] === 'reply_chunk' && typeof data['text'] !== 'string') return null;
  if (value['type'] === 'error' && typeof data['message'] !== 'string') return null;
  return value as unknown as IncomingMessage;
}

export function isReplyChunk(m: IncomingMessage): m is ReplyChunkMsg {
  return m.type === 'reply_chunk';
}

export function isError(m: IncomingMessage): m is ErrorMsg {
  return m.type === 'error';
}
