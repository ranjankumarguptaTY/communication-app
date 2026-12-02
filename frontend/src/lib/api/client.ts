import axios, { AxiosError, type InternalAxiosRequestConfig } from 'axios';

import { API_BASE } from '../config';

/**
 * The access token lives in memory only — never localStorage — so an XSS
 * payload cannot read it from storage. The refresh token is an httpOnly
 * cookie the browser sends only to /auth routes.
 */
let accessToken: string | null = null;
let onSessionLost: (() => void) | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function onUnauthenticated(handler: () => void): void {
  onSessionLost = handler;
}

export const api = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
  timeout: 120_000,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  return config;
});

interface RetriableConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

let refreshing: Promise<string | null> | null = null;

async function refreshAccessToken(): Promise<string | null> {
  refreshing ??= api
    .post<{ access_token: string }>('/auth/refresh')
    .then((response) => {
      accessToken = response.data.access_token;
      return accessToken;
    })
    .catch(() => {
      accessToken = null;
      return null;
    })
    .finally(() => {
      refreshing = null;
    });
  return refreshing;
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetriableConfig | undefined;
    const isAuthCall = config?.url?.startsWith('/auth/');

    if (error.response?.status === 401 && config && !config._retried && !isAuthCall) {
      config._retried = true;
      const token = await refreshAccessToken();
      if (token) return api(config);
      onSessionLost?.();
    }
    return Promise.reject(error);
  },
);
