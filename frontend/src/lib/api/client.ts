import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios';

import { API_BASE } from '../config';

/**
 * The access token lives in memory only - never localStorage - so an XSS
 * payload cannot read it from storage. The refresh token is an httpOnly
 * cookie the browser sends only to /auth routes.
 */
let accessToken: string | null = null;
let onSessionLost: (() => void) | null = null;
let refreshHandler: (() => Promise<string | null>) | null = null;

export function setAccessToken(token: string | null): void {
  accessToken = token;
}

/**
 * The course a student is working in, sent as `X-Course` on every call. The
 * server checks it against the student's approved enrollments.
 */
let courseKey: string | null = null;

export function setCourseKey(key: string | null): void {
  courseKey = key;
}

export function getAccessToken(): string | null {
  return accessToken;
}

export function onUnauthenticated(handler: () => void): void {
  onSessionLost = handler;
}

/**
 * Registers the one function allowed to spend the refresh cookie. Refresh
 * tokens rotate and reuse revokes the whole family, so every caller - the
 * interceptor below and the session restore on boot - must share a single
 * in-flight request. The auth feature owns it; this is where it plugs in.
 */
export function setTokenRefresher(handler: () => Promise<string | null>): void {
  refreshHandler = handler;
}

export const api = axios.create({
  baseURL: API_BASE,
  withCredentials: true,
  timeout: 120_000,
  headers: { 'Content-Type': 'application/json' },
});

api.interceptors.request.use((config: InternalAxiosRequestConfig) => {
  if (accessToken) config.headers.Authorization = `Bearer ${accessToken}`;
  if (courseKey) config.headers['X-Course'] = courseKey;
  return config;
});

interface RetriableConfig extends InternalAxiosRequestConfig {
  _retried?: boolean;
}

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetriableConfig | undefined;
    const isAuthCall = config?.url?.startsWith('/auth/');

    if (error.response?.status === 401 && config && !config._retried && !isAuthCall) {
      config._retried = true;
      const token = refreshHandler ? await refreshHandler() : null;
      if (token) return api(config);
      onSessionLost?.();
    }
    return Promise.reject(error);
  },
);
