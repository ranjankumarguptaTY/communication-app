import { api } from '../../lib/api/client';
import type { Credentials, RegisterPayload, TokenResponse, User } from './types';

export const authApi = {
  async login(payload: Credentials): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/auth/login', payload);
    return data;
  },

  async register(payload: RegisterPayload): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/auth/register', payload);
    return data;
  },

  async refresh(): Promise<TokenResponse> {
    const { data } = await api.post<TokenResponse>('/auth/refresh');
    return data;
  },

  async me(): Promise<User> {
    const { data } = await api.get<User>('/auth/me');
    return data;
  },

  async logout(): Promise<void> {
    await api.post('/auth/logout');
  },

  async changePassword(currentPassword: string, newPassword: string): Promise<void> {
    await api.post('/auth/change-password', {
      current_password: currentPassword,
      new_password: newPassword,
    });
  },

  async updateProfile(fullName: string): Promise<void> {
    await api.patch('/users/me', { full_name: fullName });
  },
};
