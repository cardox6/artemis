# Artemis

**On-device grooming-tactic detection. The model reads the messages so nobody else has to.**

Built at BIG BERLIN HACK, 28–29 November 2026, for the distil labs **Going Offline** track.

**[Watch the video presentation on Loom (1:53)](https://www.loom.com/share/633df8e083c441e4a448848af714ffe8)** · [Full project description](docs/DESCRIPTION.md)

> **Status, 29 Nov 2026.** Two students are trained, run on a laptop CPU and are measured against their stock versions and the
> teacher. The model was trained and scored on synthetic messages. One check on real chats, PAN-2012 counts, shows it alerts far too often there. Details: [`docs/results.md`](docs/results.md).

## Quick start

Needs a model file (see [Setup](#setup-and-installation)). With two model servers running, and **Wi-Fi off if you like**:

```
python tools/compare_base_tuned.py      # stock model vs ours on held-out messages (Python only, no packages)
python tools/demo_offline.py            # the whole app: model, chDB, 3-day rule, alert text (needs chDB)
```

## The problem

Grooming is not one message. It is a pattern that accumulates — a request for secrecy, a
nudge to a more private app, a probe for when the child is home alone, flattery about being
mature for their age. Each line is individually unremarkable. That is what makes it work,
and it is why keyword filters fail: they either miss the pattern or drown parents in false
alarms until the tool gets uninstalled.

The usual fix is to ship every message a child sends to a cloud classifier. That solves
detection by destroying privacy, and a teenager who knows their parent can read everything
simply moves to a device their parent cannot see.

## How Artemis works

A distilled **0.6B or 0.8B** model runs locally on the child's device and labels **one message at a
time** — which grooming tactic it uses, if any. The label goes into an on-device
**chDB** table. The message text does not.

![Pipeline, animated](docs/demo/pipeline.gif)

```mermaid
flowchart LR
  subgraph inet_in [Internet]
    TG[Telegram<br/>MTProto servers]
  end
  subgraph device ["Child's device: runs with no internet"]
    AD[Telethon adapter<br/>adapters/telegram.py]
    Q[Scheduler<br/>asyncio queue, text in RAM only]
    LS[llama-server 127.0.0.1:8080<br/>tuned Qwen3 GGUF, Q8_0<br/>client accepts 7 labels, else unscored]
    DB[("chDB (ClickHouse)<br/>artemis.events: ts, contact_id, known, label<br/>no text column")]
    RR{Risk rule<br/>SQL per contact, last 3 days}
    DA[Dashboard :3000<br/>GET /state, counts only]
    AL[alert.py]
  end
  subgraph inet_out [Internet]
    GR[Gradium ASR<br/>optional, voice notes only]
    VO[Vonage SMS API]
  end
  P[Parent's phone]
  subgraph build [Build time]
    DL[distil labs<br/>GLM 5.3 teacher, synthetic rows, LoRA student]
    AK[Aikido<br/>repo scan]
  end

  TG -->|MTProto over TLS| AD
  AD -.->|voice-note audio, HTTPS| GR
  GR -.->|transcript| AD
  AD -->|text| Q
  Q -->|POST /v1/chat/completions| LS
  LS -->|one label, or unscored| Q
  Q -->|INSERT label, text dropped| DB
  DB -->|SELECT, 3-day window| RR
  DB -->|counts| DA
  RR -->|over the threshold| AL
  AL -->|HTTPS: signals and counts, no text| VO
  VO -->|SMS| P
  DL -.->|GGUF file| LS
  AK -.->|scans the code| device
```

Solid lines run on every message. Dashed lines are optional (Gradium) or happen once at build time (distil labs, Aikido).
Only three things cross the device boundary: Telegram in, the SMS out, and voice-note audio if a Gradium key is set.

Three deliberate splits:

- **The model only reads text.** It does not infer who sent a message or how old they are.
  Known-versus-unknown comes from the child's saved contacts and only changes the alert threshold; nobody is exempt.
- **Accumulation is SQL, not inference.** The 3-day window, the thresholds and the
  per-contact grouping are a chDB query. One message never raises an alert.
- **Only derived signals leave the device.** The alert carries tactic names, counts and a dashboard link.

## What the parent sees

> *Artemis: 3 safety flags from one contact in the last 3 days - asked to keep the
> conversation secret; pushed to move to another app; asked when they are home alone.* (plus a dashboard link)

**Not** the transcript. The parent never reads their child's messages, and neither do we.
A monitor that shows parents everything gets uninstalled by the child within a week; one
that surfaces only risk signals is something a 14-year-old can live with.

## Demo versus product

The demo reads a **test account's own Telegram chats** (through MTProto, no bot in the chat) or replays a file, because that is
observable on stage in a weekend — and because game-adjacent group chats are a real
grooming vector, not a contrivance.

In production this is a **local agent on the child's device** reading their message store.
Same model, same chDB, same alert path; different source of messages. We are not pretending
the demo is the product.

## Side tracks

What the code does today; facts and file paths are in [`docs/TOOLS.md`](docs/TOOLS.md).

| Partner | Role in Artemis |
|---|---|
| **distil labs** | Training data, training and evaluation of the classifier. The result runs offline through llama.cpp (GGUF). |
| **ClickHouse** | chDB, embedded in the app, stores labels only. The alert rule is one SQL query. |
| **Vonage** | One SMS per contact per 3-day window. Without a key the text is printed instead. |
| **Gradium** | Optional speech-to-text for voice notes. **Cloud**, off unless a key is set: it is the one path where message audio leaves the device. The demo video's narration is Gradium Phonon (open weights), run on the laptop; Phonon is not in the app. |
| **Aikido** | Scanned this repo; code changed for all four findings of the first scan, see [`docs/TOOLS.md`](docs/TOOLS.md). |

```sql
SELECT contact_id, min(known) AS known, uniqExact(label) AS distinct_tactics, count() AS total_flags
FROM artemis.events
WHERE label IN ('meetup', 'secrecy', 'platform_migration', 'personal_info', 'boundary_testing', 'gift_offer')
  AND ts > toDateTime(<now>) - INTERVAL 3 DAY
GROUP BY contact_id
HAVING known = 1 AND (distinct_tactics >= 3 OR total_flags >= 4)
    OR known = 0 AND (distinct_tactics >= 2 OR total_flags >= 3)
ORDER BY contact_id
```

## Results

Strict exact match, Q8_0 on a laptop CPU. Test: 231 easy synthetic messages. Challenge: 72 hard ones.

| Model | Size | Test | Missed tactics | False alarms | Challenge | Missed | False alarms |
|---|---|---|---|---|---|---|---|
| Qwen3-0.6B, stock | 767 MB | 78 (34%) | 153/153 | 0/78 | 31 (43%) | 40/40 | 1/32 |
| **Qwen3-0.6B, ours** | 610 MB | **218 (94%)** | 10/153 | 0/78 | **54 (75%)** | 4/40 | 10/32 |
| Qwen3.5-0.8B, stock | 795 MB | 130 (56%) | 2/153 | 50/78 | 26 (36%) | 0/40 | 26/32 |
| **Qwen3.5-0.8B, ours** | 774 MB | **220 (95%)** | 9/153 | 0/78 | **63 (88%)** | 2/40 | 5/32 |
| Teacher, GLM 5.3 (cloud) | - | 230 and 231 | 1 and 0 | 0 | 68 (94%) | 0/40 | 1/32 |

About 270 to 380 ms per message (median) on an 8-core laptop, with other work running; 67 ms median on an Apple M1 (30 calls, tuned 0.6B). The stock 0.6B calls almost everything benign,
so its 34% is just the share of benign messages. The platform scores the stock 0.8B 100 instead of 130; we don't know why yet.

![Base, tuned and teacher](docs/demo/base_tuned_teacher.png)

## Evaluation

Details, method and limits: [`docs/evals.md`](docs/evals.md). Standard library only, except the chDB traces.

```
python tools/eval.py run --model tuned --split all --server <llama-server>   # score a model, write a run folder
python tools/eval.py diff evals/runs/<A> evals/runs/<B>                       # what changed, row by row
python tools/eval.py gate                                                     # fail on a regression beyond noise
python tools/eval.py check                                                    # evidence still matches the code
```

- **Golden sets, frozen**: 231 test and 72 challenge messages with sha256 hashes
  (`datasets/grooming-tactics/golden/`). Runs store row ids, never message text.
- **Every number is traceable**: each run in `evals/runs/` records the model's sha256, the prompt's, the dataset's and the git
  commit; `metrics.json` is recomputed in CI. The 23 hackathon runs are imported in the same format.
- **Per label**: precision, recall, F1, confusion matrix, missed tactics, false alarms, with bootstrap and Wilson intervals.
- **Noise**: test sampling (paired bootstrap), training randomness (two identical trainings differ on 8 of 231 rows), inference
  (temperature 0: two repeats, and a re-run nine days later, gave identical labels on every row).
- **Gate** (`evals/gate.json`, CI): fails when a metric is worse than baseline beyond sampling and seed noise; per-tactic recall
  is Bonferroni-corrected, with a non-blocking WARN tier. It fails the stock model, passes a second identical training, and flags
  iteration 2 of the 0.8B with a WARN: three challenge gift offers it now calls benign. CI runs no model (the GGUFs are not
  published), but it fails if the prompt changes without a new run.
- **Traces in chDB**: `tools/traces.py` and five queries in `evals/sql/` (failing labels, latency p50/p95, unscored rate,
  drift, cost per 1,000 messages).
- **Synthetic vs real**: on PAN-2012, `platform_migration` fires more often in normal chats than in predator messages and is in
  56 of 63 false alerts; `boundary_testing` is in all of them. The synthetic sets cannot show this, because every message was
  written from a label and filtered to be decidable. [`docs/evals.md`](docs/evals.md#synthetic-test-vs-real-chats)

## Limits and ethics

- The messages are synthetic and **no person has read the test set yet**. The challenge set was written and judged by Claude models.
  The PAN-2012 check below is the only result on real chats, and it is poor.
- On hard harmless messages our models raise false alarms (10 and 5 of 32). The per-contact rule is there because single labels can be wrong.
- One label per message, English, gaming chat. Explicit messages and extortion are out of scope and would probably be called benign.
- The dashboard has no login and listens on all network interfaces. Use it on a trusted network only.
- Voice notes, if switched on, send audio to a cloud service. Text never leaves the device for scoring. The SMS carries tactic names, counts and a dashboard link.
- No sexual or explicit content was generated. PAN-2012 is not used for training. **A local check on it (counts only, 180 conversations) failed:** 38 of 60 predator conversations were alerted, but so were 63 of 120 normal ones. Full numbers: [`docs/results.md`](docs/results.md).

## Setup and installation

**1. The model** (any system): [`docs/TEAM.md`](docs/TEAM.md) has both ways to get it. The model files are not in this repo.
On macOS, `brew install llama.cpp` gives `llama-server` and `llama-quantize`; then run TEAM.md's three manual build steps
(tested on an Apple M1 on 29 Nov: about 2 minutes after the downloads; the file is a few bytes off the Windows build but labels the same).

**2. Serve it** (two terminals; `tools/serve_model.ps1` does the same on Windows). 8080 is the default port; the laptop in our video used 8090,
because 8080 was taken by another program when we set it up. `ARTEMIS_MODEL_URL` points the app anywhere else:

```
llama-server -m Qwen3-0.6B-tuned-Q8_0.gguf --host 127.0.0.1 --port 8080 --jinja --chat-template-kwargs '{"enable_thinking": false}' -c 4096 -np 1
llama-server -m Qwen3-0.6B-base-Q8_0.gguf  --host 127.0.0.1 --port 8081 --jinja --chat-template-kwargs '{"enable_thinking": false}' -c 4096 -np 1
```

**3a. The app on macOS or Linux** (Python 3.12; tested on macOS, Apple M1, on 29 Nov: 92 tests pass and live Telegram messages are scored; Linux not tested):

```
git clone https://github.com/sneharao/artemis && cd artemis
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env          # ARTEMIS_MODEL_URL is already 8080; the other keys are optional
set -a; source .env; set +a
.venv/bin/python tools/demo_offline.py
.venv/bin/python -m artemis.app --replay demo.jsonl --delay 2     # or --telegram; dashboard on port 3000
```

**3b. The app on Windows** (chDB runs in a Linux container; run from the repo root in PowerShell; tested on 29 Nov: 92 tests pass):

```
docker build -t artemis-app tools/app-docker
docker run --rm -v ${PWD}:/work artemis-app python tools/demo_offline.py
docker run --rm -v ${PWD}:/work artemis-app python -m pytest -q
docker run --rm -p 127.0.0.1:3000:3000 -v ${PWD}:/work artemis-app python -m artemis.app --replay demo.jsonl --delay 2
```

`demo.jsonl` holds the four scripted demo lines. A replay file has one JSON object per line: `{"contact_id": 7, "text": "...", "known": false}`. Without `VONAGE_API_KEY` the SMS is printed.

## Training with distil labs

- **Task:** one message in, one of 7 labels out: `meetup`, `secrecy`, `platform_migration`, `personal_info`, `boundary_testing`, `gift_offer`, `benign`.
- **Prompt:** `task_description` in `datasets/grooming-tactics/job_description.json`, frozen before training (tag `prompt-freeze`).
- **Data:** GLM 5.3 wrote the training messages and Kimi K3.1 Pro the test messages, so the test does not reward copying one writer.
  1,510 rows in iteration 1. Every run, row and setting is in `datasets/grooming-tactics/runs/`.
- **Students:** Qwen3-0.6B and Qwen3.5-0.8B, LoRA, 3 epochs. How and why: [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md).

## Training data

**100% synthetic, generated on the distil labs platform.** No real victim data is used for training.

Research corpora in this area (PAN12, ChatCoder2, PANC) are redistribution-restricted and
contain sexual content directed at purported minors. None of them is used for training,
uploaded anywhere, or kept in this repo. (The check on PAN-2012 ran on one local machine, reporting counts only; see
[`docs/results.md`](docs/results.md).) Labels are **non-explicit behavioural tactics** —
meet-up requests, secrecy requests, platform migration, personal-information probing,
boundary testing, gift offers — never sexual content.

## Repo layout

```
datasets/grooming-tactics/   prompt, training and test settings, seeds
  runs/                      every generation, training and laptop run, with its rows and log
  challenge/                 72 hard messages, a separate score
artemis/                     labels, model client, scheduler, chDB store, alert, dashboard server, voice notes
adapters/                    Telegram (MTProto) and file replay
dashboard/                   the parent page
tests/                       unit tests
tools/                       data QA, benchmarks, model build, serving, comparison and offline demo
docs/                        project description, results, architecture, tools, team guide, research, recording guide
```

## Team

Sneha Rao ([sneharao](https://github.com/sneharao)), Janine Magayanes and Matias Cardone ([cardox6](https://github.com/cardox6)).
Much of the code, data checking and documentation was written with Claude Code.

## Licence

TBD before submission: no licence file yet.
