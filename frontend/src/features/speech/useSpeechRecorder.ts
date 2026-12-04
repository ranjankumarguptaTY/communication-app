import { useCallback, useEffect, useRef, useState } from 'react';

import { transcribeAudio } from './api';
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
  /** Whisper is turning the recording into text. */
  transcribing: boolean;
  /** Recording or transcribing: answers must wait. */
  busy: boolean;
  transcript: string;
  interim: string;
  elapsed: number;
  error: string | null;
  start: () => void;
  stop: () => void;
  reset: () => void;
  setTranscript: (value: string) => void;
}

const MIN_AUDIO_BYTES = 1024;

function canRecordAudio(): boolean {
  return typeof window !== 'undefined' && 'MediaRecorder' in window && !!navigator.mediaDevices?.getUserMedia;
}

/**
 * Speech to text in two passes: the browser's recogniser shows words live while
 * the student speaks, and the audio goes to Whisper (English) on the server
 * when they stop, whose text replaces the live one. If Whisper is unavailable
 * the live text stays. The server does not keep the recording.
 */
export function useSpeechRecorder(maxSeconds?: number): SpeechRecorder {
  const [supported] = useState(() => getSpeechRecognition() !== null || canRecordAudio());
  const [recording, setRecording] = useState(false);
  const [transcribing, setTranscribing] = useState(false);
  const [transcript, setTranscript] = useState('');
  const [interim, setInterim] = useState('');
  const [elapsed, setElapsed] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const recognitionRef = useRef<SpeechRecognitionLike | null>(null);
  const mediaRef = useRef<MediaRecorder | null>(null);
  const startedAtRef = useRef<number>(0);
  // Bumped by reset/start so a late Whisper reply for an old take is ignored.
  const takeRef = useRef(0);

  const stop = useCallback(() => {
    recognitionRef.current?.stop();
    if (mediaRef.current?.state === 'recording') mediaRef.current.stop();
    setRecording(false);
  }, []);

  /** Records the audio for Whisper; resolves false when the microphone is unavailable. */
  const startAudio = useCallback(async (take: number): Promise<boolean> => {
    if (!canRecordAudio()) return false;
    let stream: MediaStream;
    try {
      stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      return false;
    }
    const chunks: Blob[] = [];
    const media = new MediaRecorder(stream);
    media.ondataavailable = (event) => {
      if (event.data.size > 0) chunks.push(event.data);
    };
    media.onstop = () => {
      stream.getTracks().forEach((track) => track.stop());
      const blob = new Blob(chunks, { type: media.mimeType || 'audio/webm' });
      if (blob.size < MIN_AUDIO_BYTES || take !== takeRef.current) return;
      setTranscribing(true);
      transcribeAudio(blob)
        .then(({ text }) => {
          if (take === takeRef.current && text.trim()) setTranscript(`${text.trim()} `);
        })
        .catch(() => undefined) // keep the browser's live transcript
        .finally(() => {
          if (take === takeRef.current) setTranscribing(false);
        });
    };
    mediaRef.current = media;
    media.start();
    return true;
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

  useEffect(
    () => () => {
      takeRef.current += 1;
      recognitionRef.current?.abort();
      if (mediaRef.current?.state === 'recording') mediaRef.current.stop();
    },
    [],
  );

  const start = useCallback(() => {
    const Recognition = getSpeechRecognition();
    if (!Recognition && !canRecordAudio()) {
      setError('This browser cannot record speech. Try Chrome, Edge or Safari.');
      return;
    }
    takeRef.current += 1;
    const take = takeRef.current;
    setError(null);
    setTranscript('');
    setInterim('');
    setElapsed(0);
    setTranscribing(false);

    if (!Recognition) {
      // No live recogniser: record for Whisper only.
      void startAudio(take).then((ok) => {
        if (!ok) {
          setError('Recording could not start. Allow the microphone and retry.');
          return;
        }
        startedAtRef.current = Date.now();
        setRecording(true);
      });
      return;
    }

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
      // The recogniser can stop by itself (long silence); the audio take ends with it.
      if (take === takeRef.current && mediaRef.current?.state === 'recording') mediaRef.current.stop();
    };

    recognitionRef.current = recognition;
    startedAtRef.current = Date.now();
    try {
      recognition.start();
      setRecording(true);
      void startAudio(take);
    } catch {
      setError('Recording could not start. Close other tabs using the microphone and retry.');
    }
  }, [startAudio]);

  const reset = useCallback(() => {
    takeRef.current += 1;
    recognitionRef.current?.abort();
    if (mediaRef.current?.state === 'recording') mediaRef.current.stop();
    setRecording(false);
    setTranscribing(false);
    setTranscript('');
    setInterim('');
    setElapsed(0);
    setError(null);
  }, []);

  return {
    supported,
    recording,
    transcribing,
    busy: recording || transcribing,
    transcript,
    interim,
    elapsed,
    error,
    start,
    stop,
    reset,
    setTranscript,
  };
}
