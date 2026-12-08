import { Platform } from 'react-native';
import Constants from 'expo-constants';
import { fetch as expoFetch } from 'expo/fetch';
import { storage } from '../lib/storage';

export class ApiError extends Error {
  status: number;
  code?: string;
  constructor(message: string, status: number, code?: string) {
    super(message);
    this.status = status;
    this.code = code;
  }
}

/** Where the backend lives. In development this is worked out for you; no address to type. */
export function detectBaseUrl(): string {
  const fromEnv = process.env.EXPO_PUBLIC_API_URL;
  if (fromEnv) return fromEnv.replace(/\/$/, '');
  if (Platform.OS === 'web') {
    const loc = globalThis.location;
    if (!loc) return 'http://localhost:8000';
    const devPorts = ['8081', '19006', '3000'];
    // Deployed website: the API is served from the same address. Dev: the backend runs next door on :8000.
    return devPorts.includes(loc.port) || loc.hostname === 'localhost' ? `http://${loc.hostname}:8000` : loc.origin;
  }
  const hostUri: string | undefined = (Constants.expoConfig as any)?.hostUri ?? (Constants as any).expoGoConfig?.debuggerHost;
  const host = hostUri?.split(':')[0];
  if (host) return `http://${host}:8000`;
  return Platform.OS === 'android' ? 'http://10.0.2.2:8000' : 'http://localhost:8000';
}

type Unauthorized = () => Promise<string | null>;

class Client {
  baseUrl = detectBaseUrl();
  token: string | null = null;
  onUnauthorized: Unauthorized | null = null;

  async loadOverride() {
    const saved = await storage.get('server_url');
    if (saved) this.baseUrl = saved.replace(/\/$/, '');
  }

  setToken(token: string | null) {
    this.token = token;
  }

  private async send(method: string, path: string, body: any, isForm: boolean, retry: boolean): Promise<Response> {
    const headers: Record<string, string> = { Accept: 'application/json' };
    if (this.token) headers.Authorization = `Bearer ${this.token}`;
    if (body !== undefined && !isForm) headers['Content-Type'] = 'application/json';
    let res: Response;
    try {
      // Uploads of recorded files go through Expo's fetch on phones: React Native's own fetch cannot always read a recording file.
      const doFetch: typeof fetch = isForm && Platform.OS !== 'web' ? (expoFetch as any) : fetch;
      res = await doFetch(`${this.baseUrl}${path}`, { method, headers, body: body === undefined ? undefined : isForm ? body : JSON.stringify(body) });
    } catch (e) {
      const why = e instanceof Error && e.message ? ` (${e.message})` : '';
      throw new ApiError(`Cannot reach the Speakaboo server at ${this.baseUrl}. Is it running, and are you online?${why}`, 0, 'network');
    }
    if (res.status === 401 && retry && this.onUnauthorized) {
      const fresh = await this.onUnauthorized();
      if (fresh) {
        this.token = fresh;
        return this.send(method, path, body, isForm, false);
      }
    }
    return res;
  }

  private async fail(res: Response): Promise<never> {
    let message = `Request failed (${res.status})`;
    let code: string | undefined;
    try {
      const data = await res.json();
      const d = data?.detail;
      if (typeof d === 'string') message = d;
      else if (d && typeof d === 'object') {
        message = d.message ?? message;
        code = d.code;
      } else if (Array.isArray(d) && d[0]?.msg) message = d[0].msg;
    } catch {
      /* body was not JSON; keep the generic message */
    }
    throw new ApiError(message, res.status, code);
  }

  async json<T>(method: string, path: string, body?: unknown): Promise<T> {
    const res = await this.send(method, path, body, false, true);
    if (!res.ok) await this.fail(res);
    return (await res.json()) as T;
  }

  async form<T>(path: string, form: FormData): Promise<T> {
    const res = await this.send('POST', path, form, true, true);
    if (!res.ok) await this.fail(res);
    return (await res.json()) as T;
  }

  async blob(method: string, path: string, body?: unknown): Promise<Blob> {
    const res = await this.send(method, path, body, false, true);
    if (!res.ok) await this.fail(res);
    return res.blob();
  }

  /** Raw bytes (used to play WAV audio the server builds). */
  async bytes(method: string, path: string, body?: unknown): Promise<Uint8Array> {
    const res = await this.send(method, path, body, false, true);
    if (!res.ok) await this.fail(res);
    return new Uint8Array(await res.arrayBuffer());
  }
}

export const client = new Client();
