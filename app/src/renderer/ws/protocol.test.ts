import { describe, expect, it } from 'vitest';
import { makeMessage, parseIncoming } from './protocol';

describe('parseIncoming', () => {
  it('accepts a valid reply_chunk', () => {
    const msg = parseIncoming(
      JSON.stringify({ type: 'reply_chunk', id: 'm1', ts: 1, data: { text: 'Hey', final: true } }),
    );
    expect(msg?.type).toBe('reply_chunk');
  });

  it.each([
    '{not json',
    '[]',
    JSON.stringify({ type: 'reply_chunk', id: 'm1', ts: 1 }),
    JSON.stringify({ type: 'reply_chunk', id: 'm1', ts: 1, data: { text: 5 } }),
    JSON.stringify({ type: 'error', id: 'm1', ts: 1, data: {} }),
    JSON.stringify({ type: 1, id: 'm1', ts: 1, data: {} }),
  ])('rejects malformed frame %s', (raw) => {
    expect(parseIncoming(raw)).toBeNull();
  });
});

describe('makeMessage', () => {
  it('builds a full envelope with unique ids', () => {
    const a = makeMessage('user_text', { text: 'hi' });
    const b = makeMessage('user_text', { text: 'hi' });
    expect(Object.keys(a).sort()).toEqual(['data', 'id', 'ts', 'type']);
    expect(a.id).not.toBe(b.id);
  });
});
