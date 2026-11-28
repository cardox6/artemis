# Artemis

**On-device grooming-tactic detection. The model reads the messages so nobody else has to.**

Built at BIG BERLIN HACK, 28–29 November 2026, for the distil labs **Going Offline** track.

> ⚠️ **Status: in progress.** The model is not trained yet. This README describes the
> system being built this weekend; nothing here is a measured claim until the
> base-vs-tuned scores land in [`docs/results.md`](docs/results.md).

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

A distilled **0.6B** model runs locally on the child's device and labels **one message at a
time** — which grooming tactic it uses, if any. The label goes into an on-device
**chDB** table. The message text does not.

```
message arrives
      │
      ▼
  llama-server  ·  Qwen3-0.6B tuned on distil labs  ·  ~35 ms  ·  610 MB  ·  offline
      │
      ▼  (timestamp, contact_id, label, confidence)        ← text is never written to disk
  chDB on device
      │
      ▼  SQL: 3-day rolling window, per contact
  threshold crossed?
      │
      ▼
  Vonage SMS → parent's phone        Gradium Phonon speaks the finding aloud
```

Three deliberate splits:

- **The model only reads text.** It does not infer who sent a message or how old they are.
  Known-versus-unknown contact is a lookup against a parent-approved list, not a prediction.
- **Accumulation is SQL, not inference.** The 3-day window, the thresholds and the
  per-contact grouping are a chDB query. One message never raises an alert.
- **Only derived signals leave the device.** The alert carries tactic names and counts.

## What the parent sees

> *3 safety flags from an unknown contact in the last 3 days — asked to keep the
> conversation secret; pushed to move to another app; asked when they are home alone.*

**Not** the transcript. The parent never reads their child's messages, and neither do we.
A monitor that shows parents everything gets uninstalled by the child within a week; one
that surfaces only risk signals is something a 14-year-old can live with.

## Demo versus product

The demo runs as a **bot inside a gaming-clan group chat** on Telegram, because that is
observable on stage in a weekend — and because game-adjacent group chats are a real
grooming vector, not a contrivance.

In production this is a **local agent on the child's device** reading their message store.
Same model, same chDB, same alert path; different source of messages. We are not pretending
the bot is the product.

## Partner tracks

| Partner | Role in Artemis |
|---|---|
| **distil labs** | Trains the 0.6B tactic classifier. Runs offline via llama.cpp (GGUF). |
| **ClickHouse** | chDB on the child's device holds the labels; the 3-day window is SQL. |
| **Vonage** | SMS alert to the parent; Verify as the 2FA gate on the dashboard. |
| **Gradium** | Phonon 31M (Apache 2.0) speaks the alert on the parent dashboard — the second on-device model, so the pipeline stays local. |
| **Aikido** | Scans this repo: SCA, SAST and secrets. A product that reads children's messages and has not been scanned is a bad product. |

## Training data

**100% synthetic, generated on the distil labs platform.** No real victim data is used for training.

Research corpora in this area (PAN12, ChatCoder2, PANC) are redistribution-restricted and
contain sexual content directed at purported minors. None of them is used for training,
uploaded anywhere, or kept in this repo. (A planned offline sanity check may replay the
trained model over PAN-2012 on one local machine, reporting aggregate counts only; see
[`docs/PROJECT.md`](docs/PROJECT.md) § 5.) Labels are **non-explicit behavioural tactics** —
meet-up requests, secrecy requests, platform migration, personal-information probing,
boundary testing, gift offers — never sexual content.

## Repo layout

```
datasets/grooming-tactics/   distil labs dataset: config, job description, seeds, test split
  test-gen/                  test-split-only generation settings (different teacher)
tools/qa_rows.py             local QA for generated rows (schema, safety, leakage, shortcuts)
docs/PROJECT.md              how and why we build it: labels, pipeline, safety, pitch notes
docs/research.md             evidence behind each label, with sources
docs/results.md              scores and error counts as they come in
tools/distil-docker/         Dockerfile for running the distil CLI on Windows
artemis/                     labels, chDB store, classifier client, alert, voice
bot/                         Telegram group bot (long-polling)
dashboard/                   parent dashboard
docs/results.md              base-vs-tuned scores, per-label errors, iteration log
.github/workflows/           Aikido scan
```

## Licence

TBD before submission.
