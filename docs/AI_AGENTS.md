# AI agents: Rhetora's side

The AI agents are built and hosted by a separate team, in their own application. Rhetora
calls them over an API.

- **What we asked for** (what each agent must do, how sessions end, acceptance checks; no technical details):
  [AGENT_REQUIREMENTS.md](AGENT_REQUIREMENTS.md). That is the document to hand to the
  agent builder team.
- **This file** covers only Rhetora's side: what runs today, and what we change in
  Rhetora when the agent APIs arrive.

| Agent | Replaces in Rhetora |
|---|---|
| Answer scorer | TF `/exam/evaluate`, TF's six scoring agents and the generic rubric agent, for all 14 AI question types |
| HR interviewer | The Claude calls in `interview/service.py` (questions, answer scoring, summary) |
| Group discussion agent | The Claude calls in `discussions/service.py` and `discussions/evaluation.py` |

## 1. What runs today (until the agents exist)

- **Question scoring** (`app/ai/agent_platform.py`, `questions/evaluation.py`):
  - first TF's service (`/exam/evaluate` for written answers, one TF agent per spoken
    type). The five types no TF scorer fits (email, passage recall, repeat sentence,
    fill missing word, error correction) go instead to TF's generic rubric agent
    (`generic-question-rubric-evaluator`, the one TF's Placement service uses), told the
    type's marking rules and its answer key, sentence or passage (`app/ai/rubric_agent.py`);
  - then Claude directly;
  - then the offline scorer.

  Status per type: [QUESTION_EVALUATION.md](QUESTION_EVALUATION.md).
- **HR interview: connected to the HR agent** (`rhetora-hr-interview`, docs:
  Rhetora-HR-and-GD-API; `interview/agent.py`). One question at a time: the agent asks the
  opening question, then scores each answer and asks the next main question or one
  cross-question. Rhetora enforces the plan (7 main questions, at most 3 cross-questions,
  one per main question, none after the introduction). Scores are kept and shown only
  after `final`, which adds readiness and five criteria. The resume profile comes from
  the agent's `read_resume`. If the agent cannot be reached when an interview starts,
  that interview runs as a planned round (`interview/fallback.py`: Claude, then offline).
- **Group discussion: connected to the GD agent** (`rhetora-gd`, `discussions/agent.py`).
  Rhetora picks who speaks (`speak_as`); the agent writes those lines (never the
  student's, wrong-role lines dropped) and scores the six criteria on `final`. Missing
  lines come from Claude, then canned lines; a missing score from Claude, then offline.
  Known agent issue: the opening ignores `topic`, so Rhetora keeps the agent's opening
  only when it names the topic.
- **Settings:** `RHETORA_AGENTS_URL` / `RHETORA_AGENTS_API_KEY` (empty: the TF agents URL
  and key), `RHETORA_HR_AGENT`, `RHETORA_GD_AGENT`.
- **Speech to text** stays in Rhetora: Whisper, English only (`WHISPER_MODEL=base.en`),
  `POST /api/v1/speech/transcribe`. The audio is never stored. The agents always receive
  text.

The fallbacks stay after the agents arrive. If an agent API fails or times out, Rhetora
uses Claude, then the offline path. It never makes up a score.

## 2. Changes in Rhetora when the APIs arrive

### 2.1 Settings (`backend/.env`, `.env.example`, `core/config.py`)

| Setting | Meaning |
|---|---|
| `AGENT_API_URL` | Base URL of the agent application |
| `AGENT_API_KEY` | Its API key (a secret: `.env` only, never committed or logged) |
| `AGENT_API_TIMEOUT_SECONDS` | 30 |
| `AGENT_SCORER_PATH`, `AGENT_HR_PATH`, `AGENT_GD_PATH` | Endpoint paths, e.g. `/v1/answer-scorer`. Empty = agent not available, so the fallback is used |
| `GD_PERSONAS` | `against,neutral,for` (`against,neutral` is the minimum) |

### 2.2 Answer scorer

- **New client:** one function in a new `app/ai/agents_api.py` replaces
  `evaluate_written` and `evaluate_spoken` for all 14 types.
- **Request fields, taken from the stored question:**
  - `question_title` + `question_description` → `question`
  - `instructions`
  - `reference_text` → `reference_text`, or for listening types the question's
    `resource.audio_script`
  - for READ_ALOUD and PASSAGE_RECALL, the linked passage text → `reference_text`
  - accepted answers → `answer_key`, only for FILL_MISSING_WORD and ERROR_CORRECTION
  - `rubric.criteria` / `rubric.instructions` → `rubric`
  - `exam` = `ielts` for questions in the IELTS pool
- **Image (DESCRIBE_IMAGE):** the agent gets `image_url`, so Rhetora needs short-lived
  signed media links (10 minutes). Today the image bytes are uploaded with the request.
- **Response:** `overall_band / 9` gives the mark. `scores` map onto Rhetora's
  dimensions:
  - content → thoroughness
  - organisation → writing
  - grammar
  - vocabulary
  - fluency

  `feedback`, `strengths`, `improvements` and `model_answer` fill the evaluation panel.
  `key_answer_correct` is shown with the answer key.
- **IELTS bands:** the IELTS module can take `overall_band` directly instead of
  converting a percentage.

### 2.3 HR interviewer

- **Turn by turn:** the interview moves from "7 questions written at the start" to turn
  by turn.
  - `start` calls `next_turn` with an empty history and stores the first question.
  - Each answer calls `next_turn`. Its `last_answer` is stored on that question, and its
    `next` is appended as a new question.
  - `next.kind = end` (or the student pressing Finish) calls `final_report`.
- **Question document:** each question gets `kind` (`main` / `follow_up`), `topic`, and
  `parent` (the index of the main question a cross-question belongs to).
- **Frontend:** the interview screen must show questions as they arrive, not as a fixed
  list. It also shows the "readiness" label.
- **Enforced in Rhetora as well:** the cross-question limits, and the ±10 rule on
  `overall_score` (clamp it).
- **Fallback:** if `next_turn` fails, the next main question comes from the offline bank
  and the answer is scored offline. Cross-questions need the agent.
- **Analytics:** one `item_results` row per answered question (pillar `interview`).
  Cross-questions get their own row.

### 2.4 Group discussion agent

- **Personas:** participants become persona keys (`against`, `neutral`, `for`,
  `moderator`) with display names. Existing discussions keep their old speaker keys for
  history.
- **Queue:** the turn queue moves into `discussions/service.py`, as described in the
  requirements (6.2):
  - after a student turn: `against`, then `neutral` or `for` (rotating);
  - after a pass: the two personas that spoke least;
  - no persona twice in a row;
  - the moderator invites the student after 2 silent rounds;
  - limits: 6 student turns, 40 lines.
- **Checking replies:** each `speak` response must have exactly the requested speakers,
  in order. The length rules apply, and offline lines fill any gap.
- **Scoring:** `evaluate` already matches the shape Rhetora stores (`GDEvaluation`). The
  offline scorer remains the fallback.

### 2.5 Optional timers and endings (new in Rhetora, needed with the agents)

Timers are **optional**. A session is timed only when:
- the student chooses a timed interview or GD; or
- an admin or trainer schedules one with a time limit.

Otherwise there is no countdown: the student presses **Submit** to finish (or the
interview runs out of questions, or the GD out of turns).
- **Start options:** a "Timed" switch with minutes, for the student. Scheduled sessions
  (interviews and GDs assigned by staff, with a time limit) need a small scheduling
  screen and their own permission feature. The suggested defaults (interview 20 min, GD
  10 min) are settings, not code.
- **Countdown:** only on timed sessions. At zero, the browser stops recording, sends what
  was said, and calls finish.
- **The server enforces it too:** start time plus the limit. A late answer or turn is
  refused, and finish works after time is up.
- **Submit:** a "Submit" button on every session, timed or not, which calls finish. The
  existing Finish / End discussion buttons become this.
- **Endings:** each interview or GD stores how it ended: `completed`, `submitted` or
  `time_over`. The agent receives this, and the result screen shows it.
- **Time left:** each `next_turn` and `speak` call sends whether the session is timed and
  the time left, so the agent can wrap up in time.

### 2.6 Tests to add (`backend/tests/`)

- Parsing each agent's response, including a bad or partial response, which must fall
  back.
- The HR flow: cross-question limits, the `end` handling, the ±10 clamp, and finishing
  after time is up.
- The GD queue: order, no repeats, the moderator nudge, the turn limits.
- No personal data in any request (security). The answer key goes only to the scorer:
  that is server to server, and it never reaches the browser.
