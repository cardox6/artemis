# Artemis — project notes

The working record of what Artemis is, how we build it, and why each decision was made.
It is written for two readers: a teammate who joins mid-weekend and needs to get productive,
and a judge or partner who asks "how do you know it works?" Keep it current: when a decision
changes, change it here in the same commit.

> Status (28 Nov 2026, 22:50): test set built, prompt frozen, both students trained, iteration 1 complete (see results.md).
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

1. **Privacy by architecture, not by policy.** Artemis never sends the text anywhere and
   never stores it. Only the label is written, so there is no transcript to leak.
2. **A small model is enough, and we can prove it.** We measure the tuned 0.6B student
   against its untuned base and against large teacher models on a held-out test set.
3. **100% synthetic training data.** No real victim conversations are used to train the
   model. That is an ethical line and a pitch point.

### Why it matters

- **65%** of 1,200 US minors aged 9–17 had been invited to move a conversation to a private
  chat on another platform
  ([Thorn 2022](https://info.thorn.org/hubfs/Research/2022_Online_Grooming_Report.pdf)).
- **32%** of 5,455 NCMEC online-enticement reports had meeting in person as the offender's
  motive
  ([NCMEC](https://cf.missingkids.org/content/dam/missingkids/pdfs/ncmec-analysis/Online%20Enticement%20Pre-Travel1.pdf)).
- **45 minutes** is the average time for a social-gaming conversation to reach high risk
  ([WeProtect](https://weprotect.org/thematic/online-grooming)), so help has to be real-time,
  which means on the device.
- **82.1%** of offenders who used flattery started it in the first segment of the chat
  ([Black](https://socialmedialab.sites.stanford.edu/sites/g/files/sbiybj22976/files/media/file/black-can-a-lingusitic-analysis.pdf)),
  so the early moves are there to be caught.

Most coded grooming chats in research are decoys, adults posing as children. Say so if asked.
[`research.md`](research.md) has the caveats and every source.

### The gap

| Product | Where it runs | Reads chat text? | Notes |
|---|---|---|---|
| Bark | Cloud, using the child's account logins | Yes, across 30+ apps | Can't read texts on iOS; $99 a year ([security.org](https://www.security.org/parental-controls/bark/)) |
| Apple Communication Safety | On the device | No, images and video only | Doesn't automatically alert parents ([Apple](https://support.apple.com/en-euro/105069)) |
| SafeToNet HarmBlock | On the device | No, images and video only | ([SafeToNet](https://safetonet.com/harmblock/how-harmblock-works/)) |
| Google Family Link, Apple Screen Time, Microsoft Family Safety | Built into the OS | No | Time limits, app approvals, web filters, location ([TechRadar](https://www.techradar.com/pro/best-built-in-parental-control-app)) |
| Roblox Sentinel | Roblox's own systems, Roblox chat only | Yes | Open-sourced in 2025; scores chats over time, not per message ([Roblox](https://about.roblox.com/newsroom/2025/08/open-sourcing-roblox-sentinel-preemptive-risk-detection)) |
| **Artemis** | **On the device, offline** | **Yes, one message at a time, never stored** | Stores labels only; alerts on a per-contact pattern |

Today's tools either read everything in the cloud or don't read chats at all. Artemis reads
on the device and keeps only the labels.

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

**Why these labels.** They are the non-explicit moves that recur across the grooming
literature: arranging contact, secrecy, moving off-platform, gathering information and
checking supervision, flattery, and incentives. [`research.md`](research.md) gives the
evidence for each, and the tactics we deliberately leave out for now (photo requests,
isolation and guilt, age deception). We deliberately **exclude anything sexual**:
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
   Minecraft servers, clan groups). Generated as a small smoke, checked, then grown to 239
   rows (8 held out for the demo, 231 to score).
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
5. **Iteration 1:** ~1,500 generated train rows after two training smokes, both students at once,
   then the offline PAN-2012 replay (§ 5) to see how it behaves on real text.
6. **Iterate on the data**, one change at a time, driven by error analysis. Training data
   only grows; top-ups target one failure mode (300–700 rows).
7. **Cap:** at most 3,000 generated training rows in total.

A separate **challenge set** (`datasets/grooming-tactics/challenge/`, 72 hard messages) is its own score,
never used for training or choosing a model. Claude models wrote and judged it; no person has checked it yet.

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
  outputs stay in the git-ignored `data/` folder. The script is `tools/pan12_replay.py`.
  *Status: the re-downloaded corpus is verified; the replay waits for the first trained model.*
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
| Spent so far | about $3.93 by dry-run prices (see `results.md`); the balance still shows $200.00 |

## 7. Working setup (for teammates)

The `distil` CLI only runs on Linux/macOS. On Windows we run it in a small Docker image, so no
WSL install or admin rights are needed:

```powershell
# one-time: build the image
docker build -t artemis-distil tools/distil-docker

# every command: sign-in and skill persist in two named volumes
docker run --rm -v distil-config:/home/distil/.config/distillabs -v distil-skill:/home/distil/.agents `
  -v ${PWD}:/work -w /work artemis-distil distil <args>
```

Sign in once with `distil auth` (device-code flow in the browser). Check credit with
`distil billing balance`.

**Where things live**

| Path | What | In git? |
|---|---|---|
| `datasets/grooming-tactics/` | canonical job description, training config, seeds, test split | yes |
| `datasets/grooming-tactics/test-gen/` | test-split-only generation settings | yes |
| `artemis/labels.py` | the label contract: names, priority order, parent phrasing (plan T1.1) | yes |
| `tests/test_labels.py` | checks `labels.py` against the model's prompt: `python -m unittest discover -s tests` | yes |
| `tools/qa_rows.py` | local QA for any split file; reads the labels from `job_description.json` (stdlib only) | yes |
| `tools/score_labels.py` | per-label errors from platform predictions, and the laptop-vs-platform parity check (stdlib only) | yes |
| `tools/merge_lora.py` | superseded by `examples/tools/merge.py` in the distil hackathon repo: this one can't load Qwen3.5 | yes |
| `tools/pan12_replay.py` | offline PAN-2012 replay, aggregate counts only (stdlib only) | yes |
| `tools/distil-docker/` | the Dockerfile for running the distil CLI on Windows | yes |
| `docs/` | this file, `research.md` (evidence and sources) and `results.md` | yes |
| `datasets/grooming-tactics/runs/` | rows, settings, QA and reviews of each test run, plus a copy of the run log | yes |
| `data/run/` | working copies: run log, job inputs and outputs, reviews | no |
| `data/skill/` | local copy of the distil skill | no |

The **run log** (`data/run/grooming-tactics/log.md`) is the source of truth for every
platform id, price, score and decision. This document summarises it; the log has the detail.

## 8. Talking points for judges

- *"Why not a keyword list?"* Keywords fire on "dont tell my mum I failed maths" and miss
  "ur so much more grown up than the others here". The tactic is in the intent, not the words,
  and keyword lists are known for "a high false positive rate"
  ([Tech Coalition](https://technologycoalition.org/wp-content/uploads/Research-Paper-Online-Grooming-Considerations-for-Detection-Response-and-Prevention-of-Online-Grooming.pdf)).
- *"Why on-device?"* Because the alternative is uploading a child's private messages to a
  server. A teenager who knows that simply moves to a device their parent cannot see.
- *"How do you know the small model is good?"* Held-out test set written by a different
  teacher family, blind-reviewed, team-checked; base vs tuned vs teacher scores in
  `results.md`; per-label error counts so we show where it fails, not just an average.
- *"Isn't synthetic data a weakness?"* No open dataset labels these tactics, and the real
  corpora are restricted and full of explicit material, so synthetic is the only data we can
  use ethically and legally. We mitigate the risk: separate test teacher, hard negatives,
  surface-cue checks, and a local real-text sanity check that never leaves the machine.
- *"What does the parent actually see?"* "3 safety flags from an unknown contact in the last
  3 days — asked to keep the conversation secret; pushed to move to another app; asked when
  they are home alone." Never the transcript.

## 9. Known limitations (say them before a judge does)

- The test set is synthetic too; scores on it are an upper bound on real-world quality.
- English only, gaming-chat register.
- One message at a time: a tactic spread across several messages is caught by accumulation
  in SQL, not by the model.
- The model labels behaviour, not identity or age; a friendly adult relative can trigger
  labels. Known-contact lookup is what keeps that from alerting. The flip side: a groomer who
  is on the approved list is never alerted on.
- **Explicit or extortion messages are out of scope by design.** The model has never seen
  one, so it will likely call them `benign`. Some offenders skip grooming entirely, so a
  product needs a separate explicit-content filter next to Artemis.
- No label yet for photo, selfie or camera requests, which appear early in grooming. It is
  the strongest candidate for the next label (see [`research.md`](research.md)).
- Isolation, guilt and sympathy moves are only partly covered, by the "special bond" case.
- The PAN-2012 check uses 2000s chat logs in which adult volunteers posed as children, so it
  is a sanity check, not ground truth.
- On that check, `platform_migration` fires more often in normal chats than in predator
  messages and is in 56 of 63 false alerts; the synthetic sets cannot show this because every
  message was written from a label. How it is measured and gated: [`evals.md`](evals.md).

## 10. Demo flow and judging map

The distil labs track asks for a small fine-tuned model that runs locally, beats its base
model on held-out examples, and holds up against a big cloud model.

| Criterion | Weight | What we show |
|---|---|---|
| Technical execution | 40% | The tuned 0.6B model running offline; base vs tuned vs a big cloud model on a held-out test set from a different teacher family; per-label errors; the PAN-2012 replay if it runs in time |
| Usefulness | 30% | A gap mainstream parental controls leave open; privacy families can accept, because no text is stored; few false alarms, thanks to hard negatives and per-contact accumulation |
| Creativity | 30% | Tactic labels from the research literature, accumulated per contact in plain SQL; 100% synthetic training data grounded in that literature, including disguised app names and adults imitating teens |

**Draft demo, about 2.5 minutes.** Adjust it to what the bot and dashboard show.

1. **The problem (15 s).** One number from § 1, then the gap in one line.
2. **Runs on the laptop (30 s).** Messages arrive in the Telegram clan group and each gets a
   label in TBD ms from llama-server on localhost, with no cloud API key. Show the chDB table:
   time, contact, label, confidence, and no text column. Telegram itself needs a connection,
   so to prove "offline", replay a scripted chat through the classifier with Wi-Fi off.
3. **No false alarm (20 s).** The child writes "dont tell anyone i bombed the maths test my
   mum will actually end me". It is `benign`, and nothing fires.
4. **The pattern (30 s).** One unknown contact, with timestamps spread over three days: a gift
   offer, then "keep this between us", then "what's your snap". The SQL window crosses the
   threshold, the parent gets the SMS, and the dashboard reads it aloud.
5. **The scoreboard (30 s).** From [`results.md`](results.md): base vs tuned vs big cloud
   model on the held-out test set.
6. **Real chats (15 s).** The PAN-2012 replay numbers, with the decoy caveat.
7. **Close (10 s).** "Trained only on synthetic data. Runs offline. Never stores a word of
   the chat."

**Update 09:25, 29 Nov.** Iteration 2 (one aimed change, 426 extra rows) scores 226 (0.6B) and 228 (0.8B) of 231 on the platform, from 219 and 219. The rows were used to pick the change, so this is not a clean held-out gain. The app passes its 92 tests on Windows in Docker.

**Update 09:46, 29 Nov.** Iteration 2 on the challenge set: 0.6B 54 to 58, 0.8B 63 to 59 of 72 (p = 0.34 each). It improved the rows it was built from and did not clearly improve hard messages. Demo numbers stay at iteration 1.

**Update 10:24, 29 Nov. PAN-2012 replay (0.8B, 180 conversations, counts only):** 38 of 60 predator conversations alerted, 63 of 120 normal ones too. The synthetic-data model does not carry over to this corpus.

**Update, 29 Nov, afternoon.** Video presentation published on [Loom](https://www.loom.com/share/633df8e083c441e4a448848af714ffe8) (1:53). Submission text in [`DESCRIPTION.md`](DESCRIPTION.md). Aikido: the two findings left open earlier are changed in code; no re-scan recorded. No scores changed.
