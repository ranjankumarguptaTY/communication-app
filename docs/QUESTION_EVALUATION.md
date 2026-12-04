# Question types and how each is evaluated

Rhetora has **32 question types**: 18 are scored by rules and 14 by AI. The scoring code
is `backend/app/modules/questions/evaluation.py`. Marks always come from the stored
question.

**Scoring order for AI types:** TF's AI service first (`backend/app/ai/agent_platform.py`,
the same endpoints and agents TF uses), then Claude directly, then the offline scorer
(word counts, keywords, overlap with the reference text).

**TF has no fitting scorer for five types** (checked in TF's code): its voice scorer never
gets the accepted answer, repeat sentence falls through to the retell-lecture scorer, and its
written examiner has no rules for email or passage recall. Rhetora sends these five to TF's
generic rubric agent instead (`generic-question-rubric-evaluator`, the one TF's Placement
service uses, `backend/app/ai/rubric_agent.py`), with the type's marking rules and its
answer key, sentence or passage written into the request. It runs on the same agents server
and key as the spoken agents. It is a stopgap: the proper answer is the agent in
[AGENT_REQUIREMENTS.md](AGENT_REQUIREMENTS.md).

**Status today:** no AI service is working. TF's written-answer server (port 6565)
can't be reached, TF's agents server (port 8005) rejects the API key copied from TF's
config, and no Claude key (`ANTHROPIC_API_KEY`) is set. Until one works, every AI type
gets the offline scorer's rough score.

## How an AI result becomes marks (as in TF)

- **Any reply shape is accepted.** Rhetora takes a score from wherever it is in the reply,
  plus any feedback, strengths and improvements (`backend/app/ai/reply.py`).
- **Written answers:** the examiner's score out of its maximum, scaled to the question's marks.
- **Spoken answers:** the band (0-9) as a share of 9, times the question's marks. TF uses the
  band as the marks directly, capped at the question's marks; that is the same when a question
  is worth 9 marks, and keeps a 2-mark question from getting full marks for band 2. As in TF,
  the question's marks are sent as the target band.
- **Pass:** an answer counts as right at 50%, as in TF (PASS / ACCEPTED); 40-49% is partly right.
- **Differences kept on purpose:** when every AI service fails TF gives 60% anyway; Rhetora
  falls back to Claude, then the offline scorer, and never makes up a mark. TF stores the
  recording; Rhetora never does. Rhetora also shows the strengths and improvements TF keeps
  but does not show.

## All question types

| # | Question type | Group | Evaluation handled? | How it's handled / why not |
|---|---|---|---|---|
| 1 | MCQ | Choice | Yes | Rules. One correct answer: right or wrong. Several: partial marks, minus wrong picks. |
| 2 | Identifying information (True/False/Not given) | Choice | Yes | Rules: right or wrong against the stored answer. |
| 3 | Reading comprehension | Choice | Yes | Rules, same as MCQ. |
| 4 | Select in passage | Choice | Yes | Rules: the chosen sentence is compared with the stored answer. |
| 5 | Blanks | Typed blanks | Yes | Rules: each blank earns its share. Ignores case and extra spaces. Alternate answers count. |
| 6 | Note completion | Typed blanks | Yes | Rules, same as Blanks. |
| 7 | Sentence completion | Typed blanks | Yes | Rules, same as Blanks. |
| 8 | Summary completion | Typed blanks | Yes | Rules, same as Blanks. |
| 9 | Table completion | Typed blanks | Yes | Rules, same as Blanks. |
| 10 | Short answers | Typed blanks | Yes | Rules, same as Blanks. |
| 11 | Fill in the blanks (options per blank) | Blanks with options | Yes | Rules: each blank's chosen option is checked and earns its share. |
| 12 | Summary completion (word bank) | Blanks with options | Yes | Rules, same as 11. |
| 13 | Multiple sentence endings | Blanks with options | Yes | Rules, same as 11. |
| 14 | Flow-chart completion | Blanks with options | Yes | Rules, same as 11. |
| 15 | Match the following | Matching | Yes | Rules: each correct pair earns its share. |
| 16 | Matching features | Matching | Yes | Rules, same as 15. |
| 17 | Plan/map/diagram labelling | Matching | Yes | Rules, same as 15. |
| 18 | Jumbled sentences | Ordering | Yes | Rules: credit for the pieces already in the right order. |
| 19 | Descriptive | Writing | Not yet | Wired to TF's `/exam/evaluate`, but that server can't be reached and no Claude key is set. Offline scorer meanwhile. |
| 20 | Essay | Writing | Not yet | Same as Descriptive. |
| 21 | Email | Writing | Not yet | Wired to TF's generic rubric agent, told to check purpose, every point, tone, greeting, sign-off and length (TF's examiner has no email rules). Waits for a working TF key; offline scorer meanwhile. |
| 22 | Passage recall | Writing | Not yet | Wired to TF's generic rubric agent with the passage, told to check main ideas in order and nothing added. (TF itself only puts the passage inside the question text.) Waits for a working TF key. |
| 23 | Read aloud | Speaking | Partly | The word-by-word comparison with the passage works now: missed, substituted and extra words. TF's reading agent is wired, but TF rejects the key. |
| 24 | Repeat sentence | Speaking | Partly | The word-by-word comparison works now. Wired to TF's generic rubric agent with the sentence; its mark never goes above the share of the sentence repeated. (TF itself sends it to the retell-lecture agent, which judges a summary.) |
| 25 | Retell lecture | Speaking | Not yet | Wired to TF's `ielts-retell-lecture-scorer`, but TF rejects the key. Offline scorer meanwhile. |
| 26 | Describe image | Speaking | Not yet | Wired to TF's `ielts-image-description-scorer` (the image is sent too), but TF rejects the key. The offline scorer can't see the image, so its score means little. |
| 27 | Cue card | Speaking | Not yet | Wired to TF's `ielts-describe-scorer`, but TF rejects the key. Offline scorer meanwhile. |
| 28 | Discussion | Speaking | Not yet | Wired to TF's `ielts-discussion-scorer`, but TF rejects the key. Offline scorer meanwhile. |
| 29 | Listen and answer | Speaking | Not yet | Wired to TF's `svar-voice-question-scorer`, but TF rejects the key. Offline scoring only works if the question has reference text. |
| 30 | Conversation response | Speaking | Not yet | Same as Listen and answer. |
| 31 | Fill missing word | Speaking | Not yet | Wired to TF's generic rubric agent with the accepted answers and what the student heard; a wrong word gets at most a third of the marks. (TF's voice scorer never receives the answer.) Waits for a working TF key. |
| 32 | Error correction | Speaking | Not yet | Same as Fill missing word, with the corrected sentence. |

## Notes for all speaking types (23-32)

- **Speech to text works.** Whisper (English only, `base.en`) writes down what the student
  said, and that text is what gets scored. The audio is never stored.
- **The scorer knows what the clip said.** Listening types (retell lecture, listen and answer, conversation response, fill missing word, error correction) send the clip's
  text with the answer. Listening is text only: staff type what the student hears, the
  server reads it aloud (Piper voice, `backend/app/modules/speech/tts.py`) and the text never
  reaches the browser. Older questions that still have a recording are turned into text once,
  as TF does, and kept on the question (`clip_text`, `backend/app/modules/questions/clip_text.py`).
- **Agents get text only, never audio**, so pronunciation is not scored. For read aloud
  and repeat sentence, how well the transcript matches the text stands in for it.

## What fixes the "Not yet" rows

1. A valid TF key in `backend/.env` (`AGENT_PLATFORM_API_KEY`) and a reachable host for
   written answers, or a Claude key (`ANTHROPIC_API_KEY`). Either one gives all 14 AI
   types a real score straight away.
2. For fully proper scoring, one agent, the answer scorer, covers all 14 AI types,
   including the five that today use TF's generic rubric agent as a stopgap: repeat
   sentence, email, passage recall, fill missing word and error correction. It is built by a separate team; the requirements are in
   [AGENT_REQUIREMENTS.md](AGENT_REQUIREMENTS.md) (spoken answers are text only: 4.6), and
   Rhetora's side is in [AI_AGENTS.md](AI_AGENTS.md).
