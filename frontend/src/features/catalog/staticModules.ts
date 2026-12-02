/**
 * The module list shown on public marketing pages, where there is no session
 * to call the API with. Kept in step with the backend catalogue.
 */
import type { Module } from './api';

export const PUBLIC_MODULES: Module[] = [
  {
    key: 'sentence_repeating',
    title: 'Sentence Repeating',
    description: 'Listen to a sentence once, then repeat it from memory.',
    skill: 'speaking',
    kind: 'speech_match',
    tags: ['Pronunciation', 'Memory', 'Fluency'],
    dimensions: ['pronunciation', 'fluency', 'attention'],
  },
  {
    key: 'short_stories',
    title: 'Short Stories',
    description: 'Read a short story and answer questions about it.',
    skill: 'reading',
    kind: 'mcq',
    tags: ['Comprehension', 'Vocabulary', 'Reading'],
    dimensions: ['comprehension', 'vocabulary'],
  },
  {
    key: 'just_a_minute',
    title: 'Just a Minute',
    description: 'Speak for up to a minute on an open-ended question.',
    skill: 'speaking',
    kind: 'ai_open',
    tags: ['Critical Thinking', 'Fluency', 'Confidence'],
    dimensions: ['fluency', 'thoroughness', 'vocabulary', 'grammar'],
  },
  {
    key: 'sentence_reading',
    title: 'Sentence Reading',
    description: 'Read sentences aloud with clear pronunciation and intonation.',
    skill: 'speaking',
    kind: 'speech_match',
    tags: ['Pronunciation', 'Fluency', 'Accuracy'],
    dimensions: ['pronunciation', 'fluency'],
  },
  {
    key: 'passage_comprehension',
    title: 'Passage Comprehension',
    description: 'Read a passage and answer comprehension questions.',
    skill: 'reading',
    kind: 'mcq',
    tags: ['Comprehension', 'Analysis', 'Attention'],
    dimensions: ['comprehension', 'attention'],
  },
  {
    key: 'grammar',
    title: 'Grammar',
    description: 'Practise grammar rules with targeted questions and explanations.',
    skill: 'grammar',
    kind: 'mcq',
    tags: ['Grammar', 'Syntax', 'Accuracy'],
    dimensions: ['grammar'],
  },
  {
    key: 'essay_writing',
    title: 'Essay Writing',
    description: 'Write a structured essay on a given topic.',
    skill: 'writing',
    kind: 'ai_open',
    tags: ['Writing', 'Organization', 'Grammar'],
    dimensions: ['writing', 'grammar', 'thoroughness', 'vocabulary'],
  },
  {
    key: 'jumbled_sentences',
    title: 'Jumbled Sentences',
    description: 'Rearrange words into a meaningful, grammatical sentence.',
    skill: 'grammar',
    kind: 'ordering',
    tags: ['Grammar', 'Syntax', 'Logic'],
    dimensions: ['grammar', 'attention'],
  },
  {
    key: 'story_retelling',
    title: 'Story Retelling',
    description: 'Listen to a story, then retell it in your own words.',
    skill: 'listening',
    kind: 'ai_open',
    tags: ['Comprehension', 'Fluency', 'Memory'],
    dimensions: ['comprehension', 'fluency', 'thoroughness'],
  },
  {
    key: 'email_writing',
    title: 'Email Writing',
    description: 'Compose professional emails for real workplace scenarios.',
    skill: 'writing',
    kind: 'ai_open',
    tags: ['Writing', 'Professional Tone', 'Grammar'],
    dimensions: ['writing', 'grammar'],
  },
  {
    key: 'error_identification',
    title: 'Error Identification',
    description: 'Spot the grammatical error in a sentence, or judge that there is none.',
    skill: 'grammar',
    kind: 'mcq',
    tags: ['Grammar', 'Attention to Detail', 'Accuracy'],
    dimensions: ['grammar', 'attention'],
  },
];

export const DIMENSION_LABELS: Record<string, string> = {
  fluency: 'Fluency',
  pronunciation: 'Pronunciation',
  grammar: 'Grammar',
  vocabulary: 'Vocabulary',
  comprehension: 'Comprehension',
  writing: 'Writing',
  thoroughness: 'Thoroughness',
  attention: 'Attention',
};

export const DIMENSION_ORDER = Object.keys(DIMENSION_LABELS);
