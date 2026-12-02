import { useCallback, useEffect, useRef, useState } from 'react';

import {
  getSpeechRecognition,
  SPEECH_ERRORS,
  type SpeechRecognitionErrorEvent,
  type SpeechRecognitionEvent,
  type SpeechRecognitionLike,
} from './types';

export interface SpeechRecorder {
  supported: boolean;
  recording: boolean;
  transcript: string;
  interim: string;
  elapsed: number;
  error: string | null;
  start: () => void;
  stop: () => void;
  reset: () => void;
  setTranscript: (value: string) => void;
}

/**
 * Browser speech-to-text. Audio never leaves the browser — only the transcript
 * is sent to the API for scoring.
 */
export function useSpeechRecorder(maxSeconds?: number): SpeechRecorder {
  const [supported] = useState(() => getSpeechRecognition() !== null);
  const [recording, setRecording] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [interim, setInterim] = useState('');
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const startedAtRef = useRef<number>(0);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    setRecording(false);
  }, []);

  // Tick the timer and auto-stop at the limit.
  useEffect(() => {
    if (!recording) return;
    const id = window.setInterval(() => {
      const seconds = (Date.now() - startedAtRef.current) / 1000;
      setElapsed(seconds);
      if (maxSeconds && seconds >= maxSeconds) stop();
    }, 200);
    return () => window.clearInterval(id);
  }, [recording, maxSeconds, stop]);

  useEffect(() => () => recognitionRef.current?.abort(), []);

  const start = useCallback(() => {
    const Recognition = getSpeechRecognition();
    if (!Recognition) {
      setError('This browser cannot transcribe speech. Try Chrome, Edge or Safari.');
      return;
    }
    setError(null);
    setTranscript('');
    setInterim('');
    setElapsed(0);

    const recognition = new Recognition();
    recognition.lang = 'en-IN';
    recognition.continuous = true;
    recognition.interimResults = true;
    recognition.maxAlternatives = 1;

    recognition.onresult = (event: SpeechRecognitionEvent) => {
      let finalChunk = '';
      let interimChunk = '';
      for (let i = event.resultIndex; i < event.results.length; i += 1) {
        const result = event.results[i];
        if (!result) continue;
        const text = result[0]?.transcript ?? '';
        if (result.isFinal) finalChunk += `${text} `;
        else interimChunk += text;
      }
      if (finalChunk) setTranscript((current) => `${current}${finalChunk}`);
      setInterim(interimChunk);
    };

    recognition.onerror = (event: SpeechRecognitionErrorEvent) => {
      if (event.error === 'aborted') return;
      setError(SPEECH_ERRORS[event.error] ?? 'Recording failed. Please try again.');
      setRecording(false);
    };

    recognition.onend = () => {
      setInterim('');
      setRecording(false);
    };

    recognitionRef.current = recognition;
    startedAtRef.current = Date.now();
    try {
      recognition.start();
      setRecording(true);
    } catch {
      setError('Recording could not start. Close other tabs using the microphone and retry.');
    }
  }, []);

  const reset = useCallback(() => {
    recognitionRef.current?.abort();
    setRecording(false);
    setTranscript('');
    setInterim('');
    setElapsed(0);
    setError(null);
  }, []);

  return { supported, recording, transcript, interim, elapsed, error, start, stop, reset, setTranscript };
}
