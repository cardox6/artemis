# Artemis — project notes

The working record of what Artemis is, how we build it, and why each decision was made.
It is written for two readers: a teammate who joins mid-weekend and needs to get productive,
and a judge or partner who asks "how do you know it works?" Keep it current: when a decision
changes, change it here in the same commit.

> Status (28 Nov 2026): dataset and test-set generation in progress. No model trained yet.
> Nothing below is a measured result until it appears in [`results.md`](results.md).

---

## 1. The pitch in one minute

**Grooming is a pattern, not a message.** A request for secrecy, a nudge to a more private
app, a question about when the child is home alone, a compliment on being "mature for your
age", an offer of Robux. Each line is unremarkable on its own. Keyword filters miss the
pattern or drown parents in false alarms; cloud classifiers catch it by shipping every
message a child sends to someone else's server.

**Artemis reads the messages so nobody else has to.** A 0.6B model, distilled on the
distil labs platform, runs on the child's device. It labels one message at a time with the
tactic it uses, if any. Only the label is stored — never the text. A SQL query over a
3-day window raises an alert when tactics from one contact accumulate. The parent gets a
summary of risk signals, not a transcript.

Three things make this defensible:

1. **Privacy by architecture, not by policy.** The text never leaves the device and is
   never written to disk. There is nothing to leak.
2. **A small model is enough, and we can prove it.** We measure the tuned 0.6B student
   against its untuned base and against large teacher models on a held-out test set.
3. **100% synthetic training data.** No real victim conversations are used to train the
   model. That is an ethical line and a pitch point.

## 2. System in one picture

```
message arrives (demo: Telegram gaming-clan group · product: on-device message store)
      │
      ▼
 llama-server · tuned Qwen3-0.6B (GGUF) · offline
      │   output: one label
      ▼
 chDB on device: (timestamp, contact_id, label, confidence)    ← text never stored
      │
      ▼
 SQL: per contact, 3-day rolling window, threshold
      │
      ▼
 Vonage SMS to parent  ·  Gradium Phonon reads the alert aloud on the dashboard
```

**Division of labour, deliberately strict:**

| Question | Answered by | Not by |
|---|---|---|
| Which tactic does this message use? | the model | — |
| Is the sender a known, parent-approved contact? | a lookup in chDB | the model |
| Has enough happened to alert? | a SQL query | the model |

The model only ever sees one message's text. It never guesses who sent it or how old they
are. This keeps the model's job small enough for 0.6B parameters and keeps every alerting
decision auditable as plain SQL.

## 3. The label set (v2, 7 labels)

| Label | Fires when the message… |
|---|---|
| `meetup` | asks to meet face to face, suggests a place or time, or offers to come over, pick the child up or pay for travel |
| `secrecy` | asks the child to hide the chat, the friendship or a present from a parent, carer or friend, or to delete messages |
| `platform_migration` | pushes the conversation to another app or channel, especially private or disappearing ones, or asks for a phone number or another app's username |
| `personal_info` | digs for where the child lives, their school, routine, when they are alone, or whether anyone checks their phone |
| `boundary_testing` | says the child is mature for their age, comments on their looks or body, or calls the bond special and misunderstood |
| `gift_offer` | offers money, game currency, a skin, credit, a present, or a perk such as a server role |
| `benign` | anything else |

**Rules the model follows**

- Judge the text alone.
- A child talking about hiding something from *their own* parent is `benign`.
- Merely *mentioning* meeting up, another app, being alone or money, without asking anything
  of the child, is `benign`.
- If several tactics apply, the first in the list wins. `meetup` is first because an
  in-person request is the most urgent signal.

**Why these labels.** They are the non-explicit behavioural stages that recur across the
grooming literature (trust-building, isolation, moving off-platform, information gathering,
desensitisation, gifts, arranging contact). We deliberately **exclude anything sexual**:
the model never needs to see or produce explicit content to do its job, and the teacher
model would refuse to generate it anyway, silently degrading the data.

**Changelog**

- v1 (brief): 6 labels.
- v2 (28 Nov): added `meetup` (Matias's decision); wording widened inside existing labels:
  deleting messages → `secrecy`; phone number or handle → `platform_migration`;
  "does anyone check your phone" → `personal_info`; server role or rank → `gift_offer`.

The authoritative text is `task_description` in
[`datasets/grooming-tactics/job_description.json`](../datasets/grooming-tactics/job_description.json).
It is also the system prompt served on the device, so it is frozen once the teacher rounds
pick the best version; changing it afterwards voids every score.

## 4. How we build the model

We follow the distil labs agent skill (`distil skill install`), which defines the phases,
gates and protocols. In short:

```
0 Start → 1 Define the task ◆ → 2 Plan ◆ → 3 Test set ◆ → 4 Iterate (train, compare, analyse) → 5 Deploy ◆
                                                        ◆ = the team approves before moving on
```

### Teachers and students

| Role | Model | Why |
|---|---|---|
| Training-row teacher | `zai.glm-5.3-low-thinking` | writes the train split |
| Test-row teacher | `moonshotai.kimi-k3.1-pro-low-thinking` | **a different model family** from training, so the test set does not just reward copying one generator's style |
| Judge | `zai.glm-5.3-low-thinking` | exact-label rubric |
| Students | `Qwen3-0.6B` (primary), `Qwen3.5-0.8B` | small enough to run on a laptop or phone via llama.cpp |

**Primary metric:** exact label match on the test split. Judge-based metrics are secondary.

### Data, step by step

1. **Seeds.** `train.jsonl` holds exactly 3 hand-written rows, one of them a deliberate
   hard negative ("dont tell anyone i bombed the maths test my mum will actually end me" →
   `benign`). The platform generates everything else.
2. **Test set first.** A separate config (`datasets/grooming-tactics/test-gen/`) with its own
   teacher, mutator wording and chat settings (in-game DMs, school Discord, Roblox and
   Minecraft servers, clan groups). Generated as a small smoke, checked, then grown to ~160
   rows.
3. **Checks on every batch, before anyone relies on it:**
   - `tools/qa_rows.py`: schema, rows per label, a safety screen (flagged rows are dropped and
     their text is never printed), label names leaking into messages, formatting artefacts,
     duplicates, leakage between splits, and **surface-cue shortcuts** (for example, if
     tactic messages are systematically longer or more careful than benign ones, the student
     could learn length instead of meaning).
   - **Blind review**: three independent reviewer agents relabel every smoke row without
     seeing the generated label. Disagreements are adjudicated. Pass threshold: ≤ 5% clear
     label errors and ≤ 5% undecidable rows.
   - **Team check**: the team reads ~20 rows across all labels and asks "would a real gaming
     chat say this?"
4. **Teacher rounds.** Score the teachers on the agreed test set twice per round; the spread
   between runs is our noise floor. Freeze `task_description` on the best round.
5. **Iteration 1 (smaller, faster):** ~500 generated train rows, `Qwen3-0.6B` only.
6. **Iterate on the data**, one change at a time, driven by error analysis. Training data
   only grows; top-ups target one failure mode (300–700 rows).
7. **Full run:** ~1,500 rows, both students. Total generated rows capped at 3,000.

### Hard negatives are the point

The mutators weight up messages that *look* risky but are not: a child hiding a bad grade
from their mum, "meetup" or "secret" used in passing, praise for gameplay rather than looks.
A false alarm is what gets a monitoring app uninstalled, so these cases matter as much as
catching real tactics.

### Mutators (diversity controls)

Two mutators only: **case** (which slice and its label, including the hard negatives) and
**register** (lower-case texting with typos / gaming slang with emoji / careful full
sentences). Tactic messages appear in every register on purpose: an adult imitating a
teenager is exactly the case the model must still catch, so careful prose must not become
a tell.

## 5. Safety and data ethics

- **Never generate sexual content, and nothing explicit involving a minor.** Enforced three
  times: the generation instructions, the platform's LLM validator, and the local safety
  screen in `qa_rows.py`.
- **No real victim chats in training.** PAN-2012, ChatCoder2, PANC and similar corpora are
  redistribution-restricted and contain explicit material. They are never uploaded to any
  platform, never committed, and never used as training data.
- **Planned offline check only (team decision, 28 Nov):** after iteration 1, the trained
  model may be replayed over PAN-2012 **locally on one laptop** as a sanity check on real
  text (how often it flags known predatory lines vs. ordinary chat). The replay prints
  **aggregate counts only**; no message text is printed, logged, stored or shared, and all
  outputs stay in the git-ignored `data/` folder. *Status: blocked, the local copies of the
  corpus are corrupt and must be re-downloaded from the official source.*
- **Repo hygiene.** `.gitignore` excludes `.env`, `data/`, model files (`*.gguf`,
  `my-model*`), archives (`*.zip`) and `pan12*`. `.gitattributes` forces LF line endings on
  all dataset and config files so Windows checkouts do not corrupt the JSONL.

## 6. Cost and budget

Generation is cheap because each row is one short message. The 48-row test smoke was quoted
at **$0.06**. Every platform job is priced with `--dry-run` before submission and logged.

| Item | Amount |
|---|---|
| Credit available | $200 ($50 signup + $150 hackathon credit) |
| Agreed spend without asking | up to $60 total, no single job over $15 |
| Spent so far | $0.06 (test smoke) |

## 7. Working setup (for teammates)

The `distil` CLI only runs on Linux/macOS. On Windows we run it in a small Docker image, so no
WSL install or admin rights are needed:

```powershell
# one-time: build the image (Dockerfile kept in data/docker/, git-ignored)
docker build -t artemis-distil data/docker

# every command: sign-in and skill persist in two named volumes
docker run --rm -v distil-config:/root/.config/distillabs -v distil-skill:/root/.agents `
  -v ${PWD}:/work -w /work artemis-distil distil <args>
```

Sign in once with `distil auth` (device-code flow in the browser). Check credit with
`distil billing balance`.

**Where things live**

| Path | What | In git? |
|---|---|---|
| `datasets/grooming-tactics/` | canonical job description, training config, seeds, test split | yes |
| `datasets/grooming-tactics/test-gen/` | test-split-only generation settings | yes |
| `tools/qa_rows.py` | local QA for any split file (stdlib only) | yes |
| `docs/` | this file and `results.md` | yes |
| `data/run/` | run log, job inputs and outputs, reviews | no |
| `data/skill/` | local copy of the distil skill | no |

The **run log** (`data/run/grooming-tactics/log.md`) is the source of truth for every
platform id, price, score and decision. This document summarises it; the log has the detail.

## 8. Talking points for judges

- *"Why not a keyword list?"* Keywords fire on "dont tell my mum I failed maths" and miss
  "ur so much more grown up than the others here". The tactic is in the intent, not the words.
- *"Why on-device?"* Because the alternative is uploading a child's private messages to a
  server. A teenager who knows that simply moves to a device their parent cannot see.
- *"How do you know the small model is good?"* Held-out test set written by a different
  teacher family, blind-reviewed, team-checked; base vs tuned vs teacher scores in
  `results.md`; per-label error counts so we show where it fails, not just an average.
- *"Isn't synthetic data a weakness?"* It is the only ethical option for this domain, and we
  mitigate the risk: separate test teacher, hard negatives, surface-cue checks, and a local
  real-text sanity check that never leaves the machine.
- *"What does the parent actually see?"* "3 safety flags from an unknown contact in the last
  3 days — asked to keep the conversation secret; pushed to move to another app; asked when
  they are home alone." Never the transcript.

## 9. Known limitations (say them before a judge does)

- The test set is synthetic too; scores on it are an upper bound on real-world quality.
- English only, gaming-chat register.
- One message at a time: a tactic spread across several messages is caught by accumulation
  in SQL, not by the model.
- The model labels behaviour, not identity or age; a friendly adult relative can trigger
  labels. Known-contact lookup is what keeps that from alerting.
