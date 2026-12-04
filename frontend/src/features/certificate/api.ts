import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';

import { api } from '../../lib/api/client';

export interface Certificate {
  id: string;
  verify_code: string;
  full_name: string;
  rci_score: number;
  max_score: number;
  level: string;
  cefr: string;
  /** Only the dimensions a module feeds (older certificates carry all eight). */
  dimensions: Record<string, number>;
  /** Missing on certificates issued before the communication / placement split. */
  communication_score: number | null;
  placement_score: number | null;
  issued_at: string;
}

export type PublicCertificate = Omit<Certificate, 'id'> & { valid: boolean };

/** The learner's RCI as it stands now. */
export interface RciPreview {
  rci_score: number;
  max_score: number;
  communication_score: number;
  communication_max: number;
  placement_score: number;
  placement_max: number;
  level: string;
  cefr: string;
  dimensions: Record<string, number>;
  interviews_percent: number | null;
  tests_percent: number | null;
}

export interface RciEligibility {
  eligible: boolean;
  completed_modules: number;
  total_modules: number;
  remaining: string[];
  placement_done: number;
  placement_needed: number;
  next_certificate_at: string | null;
  preview: RciPreview;
  latest_certificate: Certificate | null;
}

export async function verifyCertificate(code: string): Promise<PublicCertificate> {
  const { data } = await api.get<PublicCertificate>(`/rci/verify/${encodeURIComponent(code)}`);
  return data;
}

export async function fetchEligibility(): Promise<RciEligibility> {
  const { data } = await api.get<RciEligibility>('/rci/eligibility');
  return data;
}

export async function fetchMyCertificates(): Promise<Certificate[]> {
  const { data } = await api.get<Certificate[]>('/rci/certificates');
  return data;
}

export async function issueCertificate(): Promise<Certificate> {
  const { data } = await api.post<Certificate>('/rci/certificates');
  return data;
}

export function useEligibility() {
  return useQuery({ queryKey: ['rci', 'eligibility'], queryFn: fetchEligibility });
}

export function useMyCertificates() {
  return useQuery({ queryKey: ['rci', 'certificates'], queryFn: fetchMyCertificates });
}

export function useIssueCertificate() {
  const client = useQueryClient();
  return useMutation({
    mutationFn: issueCertificate,
    onSuccess: () => void client.invalidateQueries({ queryKey: ['rci'] }),
  });
}
