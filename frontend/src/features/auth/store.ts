import { create } from 'zustand';

import { onUnauthenticated, setAccessToken } from '../../lib/api/client';
import { authApi } from './api';
import type { Credentials, RegisterPayload, User } from './types';

interface AuthState {
  user: User | null;
  status: 'loading' | 'authenticated' | 'anonymous';
  login: (credentials: Credentials) => Promise<User>;
  register: (payload: RegisterPayload) => Promise<User>;
  logout: () => Promise<void>;
  restore: () => Promise<void>;
  refreshUser: () => Promise<void>;
  clear: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  status: 'loading',

  async login(credentials) {
    const response = await authApi.login(credentials);
    setAccessToken(response.access_token);
    set({ user: response.user, status: 'authenticated' });
    return response.user;
  },

  async register(payload) {
    const response = await authApi.register(payload);
    setAccessToken(response.access_token);
    set({ user: response.user, status: 'authenticated' });
    return response.user;
  },

  async logout() {
    try {
      await authApi.logout();
    } finally {
      setAccessToken(null);
      set({ user: null, status: 'anonymous' });
    }
  },

  /** Called once on boot: the refresh cookie decides whether a session exists. */
  async restore() {
    try {
      const response = await authApi.refresh();
      setAccessToken(response.access_token);
      set({ user: response.user, status: 'authenticated' });
    } catch {
      setAccessToken(null);
      set({ user: null, status: 'anonymous' });
    }
  },

  async refreshUser() {
    try {
      set({ user: await authApi.me() });
    } catch {
      /* the interceptor handles an expired session */
    }
  },

  clear() {
    setAccessToken(null);
    set({ user: null, status: 'anonymous' });
  },
}));

// When a refresh finally fails, drop the session so routing sends the user to sign-in.
onUnauthenticated(() => useAuthStore.getState().clear());
