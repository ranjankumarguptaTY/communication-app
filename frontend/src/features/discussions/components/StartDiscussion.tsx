import { useMutation } from '@tanstack/react-query';
import { useState } from 'react';
import { useNavigate } from 'react-router';

import { ROUTES } from '../../../app/routes';
import { Button } from '../../../components/ui/Button';
import { Input, Select } from '../../../components/ui/Field';
import { LoadingBlock } from '../../../components/ui/States';
import { toast } from '../../../components/ui/Toast';
import { errorMessage } from '../../../lib/api/errors';
import { startDiscussion, useDiscussionOptions } from '../api';
import { Avatar } from './Avatar';

const CUSTOM = '__custom__';

/** Pick a topic from the bank (or type one) and meet the other participants. */
export function StartDiscussion() {
  const navigate = useNavigate();
  const options = useDiscussionOptions();
  const [topic, setTopic] = useState('');
  const [custom, setCustom] = useState('');

  const start = useMutation({
    mutationFn: startDiscussion,
    onSuccess: (discussion) => navigate(ROUTES.discussion(discussion.id)),
    onError: (error) => toast.error(errorMessage(error)),
  });

  if (options.isPending) return <LoadingBlock />;
  const data = options.data;
  const topicValue = topic || data?.topics[0]?.key || '';
  const isCustom = topicValue === CUSTOM;
  const ready = !isCustom || custom.trim().length >= 10;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <Select
          label="Topic"
          value={topicValue}
          onChange={(value) => setTopic(value)}
          options={[
            ...(data?.topics ?? []).map((t) => ({ value: t.key, label: `${t.title} (${t.category})` })),
            { value: CUSTOM, label: 'Type my own topic...' },
          ]}
        />
        {isCustom && (
          <Input
            label="Your topic"
            value={custom}
            maxLength={data?.custom_topic_max ?? 150}
            onChange={(e) => setCustom(e.target.value)}
            hint="At least 10 characters."
          />
        )}
      </div>
      <div>
        <p className="mb-2 text-sm font-medium text-fg">You will discuss with</p>
        <ul className="grid grid-cols-1 gap-2 lg:grid-cols-3">
          {(data?.participants ?? []).map((p) => (
            <li key={p.key} className="flex items-start gap-2.5 rounded-xl border border-border bg-surface-2 p-3">
              <Avatar speaker={p.key} name={p.name} />
              <div className="min-w-0">
                <p className="text-sm font-semibold text-fg">{p.name}</p>
                <p className="text-xs text-fg-muted">{p.stance}</p>
              </div>
            </li>
          ))}
        </ul>
        <p className="mt-2 text-xs text-fg-subtle">
          You get up to {data?.max_turns ?? 6} turns. Open the discussion, build on others' points, and try to sum up at the end.
        </p>
      </div>
      <Button
        block
        className="sm:w-auto"
        disabled={!ready}
        loading={start.isPending}
        onClick={() => start.mutate(isCustom ? { custom_topic: custom.trim() } : { topic_key: topicValue })}
      >
        Start group discussion
      </Button>
    </div>
  );
}
