import { useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';
import type { Level } from '../practice/bankApi';

export interface LevelChange {
  level: Level;
  at: string;
  /** start | test | staff */
  source: string;
}

/** What the profile screen adds to the signed-in user (/auth/me). */
export interface Profile {
  batches: string[];
  level_history: LevelChange[];
}

export function useMyProfile() {
  return useQuery({
    queryKey: ['profile', 'me'],
    queryFn: async () => (await api.get<Profile>('/users/me/profile')).data,
  });
}
