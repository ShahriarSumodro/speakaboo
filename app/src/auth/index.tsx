import React, { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState } from 'react';
import { api, client, Profile, Session } from '../api';
import { storage } from '../lib/storage';

type Status = 'loading' | 'signedOut' | 'ready';

interface AuthValue {
  status: Status;
  userId: string;
  profile: Profile | null;
  hasAccount: boolean;
  email: string;
  hasPass: boolean;
  continueAsGuest: () => Promise<void>;
  signUp: (email: string, password: string, name: string) => Promise<void>;
  signIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  saveProfile: (u: Partial<Profile>) => Promise<void>;
  refresh: () => Promise<void>;
}

const AuthContext = createContext<AuthValue | null>(null);

function uuid(): string {
  const c = globalThis.crypto as Crypto | undefined;
  if (c?.randomUUID) return c.randomUUID();
  return 'dev-' + Math.random().toString(36).slice(2) + Date.now().toString(36);
}

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [status, setStatus] = useState<Status>('loading');
  const [userId, setUserId] = useState('');
  const [profile, setProfile] = useState<Profile | null>(null);
  const [hasAccount, setHasAccount] = useState(false);
  const [email, setEmail] = useState('');
  const [plan, setPlan] = useState('free');
  const deviceId = useRef<string>('');

  const adopt = useCallback(async (s: Session, account: boolean, mail = '') => {
    client.setToken(s.token);
    await storage.set('token', s.token);
    await storage.set('user_id', s.user_id);
    await storage.set('has_account', account ? '1' : '0');
    setUserId(s.user_id);
    setProfile(s.profile);
    setHasAccount(account);
    setEmail(mail);
    setPlan(s.plan);
    setStatus('ready');
  }, []);

  const guestSession = useCallback(async () => {
    if (!deviceId.current) {
      deviceId.current = (await storage.get('device_id')) ?? uuid();
      await storage.set('device_id', deviceId.current);
    }
    return api.deviceAuth(deviceId.current);
  }, []);

  // A token that expired: guests quietly sign in again; accounts have to log in.
  useEffect(() => {
    client.onUnauthorized = async () => {
      const wasAccount = (await storage.get('has_account')) === '1';
      if (wasAccount) {
        client.setToken(null);
        setStatus('signedOut');
        return null;
      }
      try {
        const s = await guestSession();
        await adopt(s, false);
        return s.token;
      } catch {
        return null;
      }
    };
  }, [adopt, guestSession]);

  useEffect(() => {
    (async () => {
      await client.loadOverride();
      const token = await storage.get('token');
      if (!token) return setStatus('signedOut');
      client.setToken(token);
      try {
        const [p, me] = await Promise.all([api.profile(), api.me()]);
        setUserId(p.user_id);
        setProfile(p);
        setHasAccount(me.has_account);
        setEmail(me.email);
        setStatus('ready');
      } catch {
        // The server could not confirm the saved login (it may be offline or the token expired).
        client.setToken(null);
        setStatus('signedOut');
      }
    })();
  }, []);

  const value = useMemo<AuthValue>(
    () => ({
      status,
      userId,
      profile,
      hasAccount,
      email,
      hasPass: plan !== 'free',
      continueAsGuest: async () => adopt(await guestSession(), false),
      signUp: async (mail, password, name) => {
        if (!deviceId.current) deviceId.current = (await storage.get('device_id')) ?? '';
        const s = await api.register({ email: mail, password, display_name: name, device_id: deviceId.current || undefined });
        await adopt(s, true, mail.trim().toLowerCase());
      },
      signIn: async (mail, password) => adopt(await api.login(mail, password), true, mail.trim().toLowerCase()),
      signOut: async () => {
        client.setToken(null);
        for (const k of ['token', 'user_id', 'has_account']) await storage.remove(k);
        setProfile(null);
        setUserId('');
        setHasAccount(false);
        setStatus('signedOut');
      },
      saveProfile: async (u) => setProfile(await api.updateProfile(u)),
      refresh: async () => {
        const [p, me] = await Promise.all([api.profile(), api.me()]);
        setProfile(p);
        setHasAccount(me.has_account);
        setEmail(me.email);
      },
    }),
    [status, userId, profile, hasAccount, email, plan, adopt, guestSession],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}

export function useAuth(): AuthValue {
  const v = useContext(AuthContext);
  if (!v) throw new Error('useAuth must be used inside AuthProvider');
  return v;
}
