import { AxiosError } from 'axios';

interface ApiErrorBody {
  error?: {
    code?: string;
    message?: string;
    details?: { field?: string; message?: string }[];
  };
}

export interface ApiError {
  status: number;
  code: string;
  message: string;
  fields: { field: string; message: string }[];
}

const FALLBACK = 'Something went wrong. Please try again.';

export function toApiError(error: unknown): ApiError {
  if (error instanceof AxiosError) {
    const body = error.response?.data as ApiErrorBody | undefined;
    const status = error.response?.status ?? 0;
    if (status === 0) {
      return {
        status,
        code: 'network_error',
        message: 'We could not reach the server. Check your connection.',
        fields: [],
      };
    }
    return {
      status,
      code: body?.error?.code ?? 'error',
      message: body?.error?.message ?? FALLBACK,
      fields:
        body?.error?.details?.map((detail) => ({
          field: detail.field ?? '',
          message: detail.message ?? '',
        })) ?? [],
    };
  }
  return { status: 0, code: 'error', message: FALLBACK, fields: [] };
}

export function errorMessage(error: unknown): string {
  return toApiError(error).message;
}

export function isSubscriptionError(error: unknown): boolean {
  return toApiError(error).code === 'subscription_required';
}
