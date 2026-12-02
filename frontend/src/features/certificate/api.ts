import { useQuery } from '@tanstack/react-query';

import { api } from '../../lib/api/client';

export interface Certificate {
  id: string;
  verify_code: string;
  full_name: string;
  aps_score: number;
  max_score: number;
  level: string;
  cefr: string;
  dimensions: Record<string, number>;
  issued_at: string;
}

export type PublicCertificate = Omit<Certificate, 'id'> & { valid: boolean };

export interface ApsEligibility {
  eligible: boolean;
  completed_modules: number;
  total_modules: number;
  remaining: string[];
  latest_certificate: Certificate | null;
}

export async function verifyCertificate(code: string): Promise<PublicCertificate> {
  const { data } = await api.get<PublicCertificate>(`/aps/verify/${encodeURIComponent(code)}`);
  return data;
}

export async function fetchEligibility(): Promise<ApsEligibility> {
  const { data } = await api.get<ApsEligibility>('/aps/eligibility');
  return data;
}

export async function fetchMyCertificates(): Promise<Certificate[]> {
  const { data } = await api.get<Certificate[]>('/aps/certificates');
  return data;
}

export function useEligibility() {
  return useQuery({ queryKey: ['aps', 'eligibility'], queryFn: fetchEligibility });
}

export function useMyCertificates() {
  return useQuery({ queryKey: ['aps', 'certificates'], queryFn: fetchMyCertificates });
}
