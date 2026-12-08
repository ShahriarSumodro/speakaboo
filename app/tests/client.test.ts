import { afterEach, describe, expect, it, vi } from 'vitest';

vi.mock('react-native', () => ({ Platform: { OS: 'web' } }));
vi.mock('expo-constants', () => ({ default: { expoConfig: {} } }));
vi.mock('expo-secure-store', () => ({}));
vi.mock('expo/fetch', () => ({ fetch: vi.fn() }));

const { client, ApiError } = await import('../src/api/client');

const reply = (status: number, body: unknown) => vi.fn(async () => new Response(JSON.stringify(body), { status, headers: { 'Content-Type': 'application/json' } }));

afterEach(() => {
  vi.unstubAllGlobals();
  client.setToken(null);
  client.onUnauthorized = null;
});

describe('api client', () => {
  it('sends the bearer token and parses json', async () => {
    const f = reply(200, { ok: true });
    vi.stubGlobal('fetch', f);
    client.setToken('abc');
    expect(await client.json('GET', '/api/x')).toEqual({ ok: true });
    expect((f.mock.calls[0] as any)[1].headers.Authorization).toBe('Bearer abc');
  });
  it('turns server details into readable errors', async () => {
    vi.stubGlobal('fetch', reply(402, { detail: { code: 'pass_required', message: 'Day 15 needs the pass.' } }));
    await expect(client.json('GET', '/api/x')).rejects.toMatchObject({ status: 402, code: 'pass_required', message: 'Day 15 needs the pass.' });
    vi.stubGlobal('fetch', reply(400, { detail: 'Please enter a valid email address.' }));
    await expect(client.json('POST', '/api/x', {})).rejects.toBeInstanceOf(ApiError);
  });
  it('explains when the server cannot be reached', async () => {
    vi.stubGlobal('fetch', vi.fn(async () => { throw new TypeError('failed'); }));
    await expect(client.json('GET', '/api/x')).rejects.toMatchObject({ code: 'network' });
  });
  it('retries once with a fresh token after a 401', async () => {
    const f = vi.fn()
      .mockResolvedValueOnce(new Response('{}', { status: 401 }))
      .mockResolvedValueOnce(new Response(JSON.stringify({ ok: 1 }), { status: 200 }));
    vi.stubGlobal('fetch', f);
    client.onUnauthorized = async () => 'fresh-token';
    expect(await client.json('GET', '/api/x')).toEqual({ ok: 1 });
    expect(f).toHaveBeenCalledTimes(2);
    expect((f.mock.calls[1] as any)[1].headers.Authorization).toBe('Bearer fresh-token');
  });
});

import { checkAi } from '../src/lib/serverStatus';
describe('checkAi', () => {
  const real = { status: 'ok', environment: 'debug', providers: { stt: { provider: 'groq' }, llm: { provider: 'groq' }, tts: { provider: 'groq' } } };
  it('is fine when the real providers are connected', () => expect(checkAi(real).ok).toBe(true));
  it('flags offline test mode and mock providers', () => {
    const r = checkAi({ ...real, environment: 'test', providers: { ...real.providers, stt: { provider: 'mock' } } });
    expect(r.ok).toBe(false);
    expect(r.problems[0]).toContain('offline test mode');
    expect(r.problems.some((p) => p.includes('Voice detection'))).toBe(true);
  });
});
