import { CheckCircle2, Info, TriangleAlert, XCircle } from 'lucide-react';
import { create } from 'zustand';

import { cn } from '../../lib/cn';

type Tone = 'success' | 'error' | 'info' | 'warning';

interface Toast {
  id: number;
  tone: Tone;
  message: string;
}

interface ToastState {
  toasts: Toast[];
  push: (tone: Tone, message: string) => void;
  dismiss: (id: number) => void;
}

let nextId = 0;

const useToastStore = create<ToastState>((set) => ({
  toasts: [],
  push(tone, message) {
    const id = ++nextId;
    set((state) => ({ toasts: [...state.toasts, { id, tone, message }] }));
    setTimeout(() => set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) })), 5000);
  },
  dismiss(id) {
    set((state) => ({ toasts: state.toasts.filter((t) => t.id !== id) }));
  },
}));

export const toast = {
  success: (message: string) => useToastStore.getState().push('success', message),
  error: (message: string) => useToastStore.getState().push('error', message),
  info: (message: string) => useToastStore.getState().push('info', message),
  warning: (message: string) => useToastStore.getState().push('warning', message),
};

const TONES: Record<Tone, { className: string; Icon: typeof Info }> = {
  success: { className: 'border-success/30 bg-success-soft text-success', Icon: CheckCircle2 },
  error: { className: 'border-danger/30 bg-danger-soft text-danger', Icon: XCircle },
  warning: { className: 'border-warning/30 bg-warning-soft text-warning', Icon: TriangleAlert },
  info: { className: 'border-info/30 bg-info-soft text-info', Icon: Info },
};

export function Toaster() {
  const { toasts, dismiss } = useToastStore();
  return (
    <div
      aria-live="polite"
      className="pointer-events-none fixed inset-x-3 bottom-3 z-50 flex flex-col items-center gap-2 sm:inset-x-auto sm:right-4 sm:bottom-4 sm:items-end"
    >
      {toasts.map(({ id, tone, message }) => {
        const { className, Icon } = TONES[tone];
        return (
          <button
            key={id}
            type="button"
            onClick={() => dismiss(id)}
            className={cn(
              'pointer-events-auto flex w-full max-w-sm items-start gap-2.5 rounded-xl border px-4 py-3 text-left text-sm shadow-md',
              className,
            )}
          >
            <Icon className="mt-0.5 size-4 shrink-0" aria-hidden />
            <span className="flex-1">{message}</span>
          </button>
        );
      })}
    </div>
  );
}
