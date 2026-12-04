import { api } from '../../lib/api/client';

export interface TranscriptResult {
  text: string;
  engine: string;
}

/** Whisper (English) on the server. The recording is not stored. */
export async function transcribeAudio(audio: Blob): Promise<TranscriptResult> {
  const form = new FormData();
  form.append('audio', audio, 'answer.webm');
  const { data } = await api.post<TranscriptResult>('/speech/transcribe', form);
  return data;
}
