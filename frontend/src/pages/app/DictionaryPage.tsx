import { useQuery } from '@tanstack/react-query';
import { Search, Volume2 } from 'lucide-react';
import { useState, type FormEvent } from 'react';

import { Badge } from '../../components/ui/Badge';
import { Button } from '../../components/ui/Button';
import { Card } from '../../components/ui/Card';
import { Input } from '../../components/ui/Field';
import { EmptyState, LoadingBlock } from '../../components/ui/States';
import { IconButton } from '../../components/ui/IconButton';
import { speak } from '../../features/speech/speak';
import { api } from '../../lib/api/client';
import { PageHeader } from './components/PageHeader';

interface Sense {
  definition: string;
  example: string | null;
}

interface Meaning {
  part_of_speech: string;
  senses: Sense[];
  synonyms: string[];
  antonyms: string[];
}

interface Entry {
  word: string;
  phonetic: string | null;
  audio_url: string | null;
  meanings: Meaning[];
}

async function lookup(word: string): Promise<Entry> {
  const { data } = await api.get<Entry>(`/dictionary/${encodeURIComponent(word)}`);
  return data;
}

export default function DictionaryPage() {
  const [input, setInput] = useState('');
  const [query, setQuery] = useState('');

  const { data, isFetching, isError } = useQuery({
    queryKey: ['dictionary', query],
    queryFn: () => lookup(query),
    enabled: query.length > 0,
    retry: false,
  });

  const onSubmit = (event: FormEvent) => {
    event.preventDefault();
    setQuery(input.trim().toLowerCase());
  };

  const play = () => {
    if (!data) return;
    if (data.audio_url) void new Audio(data.audio_url).play().catch(() => speak(data.word));
    else speak(data.word);
  };

  return (
    <div className="mx-auto max-w-2xl">
      <PageHeader
        title="Vocabulary"
        description="Look up a word, hear how it is pronounced, and see it used in a sentence."
      />

      <form onSubmit={onSubmit} className="flex flex-col gap-3 sm:flex-row sm:items-end">
        <Input
          label="Word"
          placeholder="e.g. articulate"
          value={input}
          maxLength={40}
          autoComplete="off"
          autoCapitalize="none"
          onChange={(event) => setInput(event.target.value)}
        />
        <Button type="submit" className="sm:shrink-0" disabled={!input.trim()}>
          <Search className="size-4" aria-hidden /> Look up
        </Button>
      </form>

      {isFetching && <LoadingBlock label="Looking it up..." />}

      {isError && query && (
        <div className="mt-4">
          <EmptyState
            title={`No entry for "${query}"`}
            description="Check the spelling, or try a different word."
          />
        </div>
      )}

      {data && !isFetching && (
        <Card className="mt-4">
          <div className="flex flex-wrap items-center gap-3">
            <h2 className="font-display text-3xl font-semibold text-fg">{data.word}</h2>
            {data.phonetic && <span className="text-sm text-fg-muted">{data.phonetic}</span>}
            <IconButton icon={Volume2} label={`Hear ${data.word}`} tone="primary" onClick={play} />
          </div>

          <div className="mt-4 space-y-4">
            {data.meanings.map((meaning) => (
              <section key={meaning.part_of_speech}>
                <h3 className="text-sm font-semibold text-primary italic">{meaning.part_of_speech}</h3>
                <ol className="mt-2 space-y-2.5">
                  {meaning.senses.map((sense) => (
                    <li key={sense.definition} className="text-sm text-fg">
                      {sense.definition}
                      {sense.example && (
                        <p className="mt-1 text-sm text-fg-subtle italic">"{sense.example}"</p>
                      )}
                    </li>
                  ))}
                </ol>
                {meaning.synonyms.length > 0 && (
                  <div className="mt-3 flex flex-wrap items-center gap-1.5">
                    <span className="text-xs text-fg-subtle">Similar:</span>
                    {meaning.synonyms.slice(0, 6).map((word) => (
                      <button key={word} type="button" onClick={() => { setInput(word); setQuery(word); }}>
                        <Badge tone="accent">{word}</Badge>
                      </button>
                    ))}
                  </div>
                )}
              </section>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
