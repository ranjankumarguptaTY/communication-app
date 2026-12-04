import { useCallback, useEffect, useRef, useState } from 'react';

import { isAnswered, type Answer } from '../questions/types';
import { saveItem, type Attempt } from './api';

export type PaletteState = 'answered' | 'marked' | 'answered_marked' | 'not_answered' | 'not_visited';

interface ItemState {
  answer: Answer;
  marked: boolean;
  visited: boolean;
}

const SAVE_DELAY = 800;

/**
 * Local answers for a running attempt, saved to the server per question
 * (debounced while typing, flushed when moving on or submitting) so a reload
 * or a dropped connection loses at most the last keystrokes.
 */
export function useAttemptAnswers(attempt: Attempt) {
  const [items, setItems] = useState<ItemState[]>(() =>
    attempt.items.map((item, i) => ({ answer: item.answer ?? {}, marked: item.marked, visited: item.visited || i === 0 })),
  );
  const [saving, setSaving] = useState(0);
  const [failed, setFailed] = useState(false);
  const pending = useRef(new Map<number, number>());
  const latest = useRef(items);
  useEffect(() => {
    latest.current = items;
  }, [items]);

  const send = useCallback(
    async (index: number, body: Parameters<typeof saveItem>[2]) => {
      setSaving((n) => n + 1);
      try {
        await saveItem(attempt.id, index, body);
        setFailed(false);
      } catch {
        setFailed(true);
      } finally {
        setSaving((n) => n - 1);
      }
    },
    [attempt.id],
  );

  const flush = useCallback(async () => {
    const jobs = [...pending.current.entries()].map(([index, timer]) => {
      window.clearTimeout(timer);
      return send(index, { answer: latest.current[index]?.answer ?? null });
    });
    pending.current.clear();
    await Promise.all(jobs);
  }, [send]);

  useEffect(() => () => void flush(), [flush]);

  // The first question is on screen as soon as the test opens.
  useEffect(() => {
    if (attempt.items[0] && !attempt.items[0].visited) void saveItem(attempt.id, 0, { visited: true }).catch(() => undefined);
  }, [attempt]);

  const setAnswer = (index: number, answer: Answer) => {
    setItems((all) => all.map((item, i) => (i === index ? { ...item, answer, visited: true } : item)));
    const timer = pending.current.get(index);
    if (timer) window.clearTimeout(timer);
    pending.current.set(
      index,
      window.setTimeout(() => {
        pending.current.delete(index);
        void send(index, { answer: latest.current[index]?.answer ?? null });
      }, SAVE_DELAY),
    );
  };

  const toggleMark = (index: number) => {
    const marked = !items[index]?.marked;
    setItems((all) => all.map((item, i) => (i === index ? { ...item, marked } : item)));
    void send(index, { marked });
  };

  const visit = (index: number) => {
    if (items[index]?.visited) return;
    setItems((all) => all.map((item, i) => (i === index ? { ...item, visited: true } : item)));
    void send(index, { visited: true });
  };

  const stateOf = (index: number): PaletteState => {
    const item = items[index];
    if (!item) return 'not_visited';
    const answered = isAnswered(item.answer);
    if (answered && item.marked) return 'answered_marked';
    if (item.marked) return 'marked';
    if (answered) return 'answered';
    return item.visited ? 'not_answered' : 'not_visited';
  };

  const counts = attempt.items.reduce(
    (acc, _, i) => {
      const s = stateOf(i);
      if (s === 'answered' || s === 'answered_marked') acc.answered += 1;
      else acc.unanswered += 1;
      if (s === 'marked' || s === 'answered_marked') acc.marked += 1;
      return acc;
    },
    { answered: 0, unanswered: 0, marked: 0 },
  );

  return { items, setAnswer, toggleMark, visit, stateOf, counts, flush, saving: saving > 0, failed };
}
