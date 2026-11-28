# Artemis — results

Last updated: 2026-11-28 (no model trained yet; every value below is TBD)

Scores come from the distil labs platform runs logged in the local run log. Each table says
which test-split Dataset it was measured on, because scores on different test sets are not
comparable. The test set is synthetic (written by a different teacher family from the
training rows); treat every score as an upper bound on real-world quality.

## Teacher rounds

Each round scores the teacher twice on the agreed test set. The spread between the two runs
is the evaluation noise. `task_description` is frozen on the best round, not the last.

| Round | Run A | Run B | Mean | What it got wrong |
|---|---|---|---|---|
| 1 | TBD | TBD | TBD | TBD |
| 2 | TBD | TBD | TBD | TBD |
| 3 | TBD | TBD | TBD | TBD |

## Student scores on the test split

Primary metric: exact label match.

| Model | Base | Tuned | Test Dataset id |
|---|---|---|---|
| Qwen3-0.6B | TBD | TBD | TBD |
| Qwen3.5-0.8B | TBD | TBD | TBD |

## Per-label errors

Hand-counted from `predictions.jsonl` (the platform's binary metric gives no per-class
breakdown).

| Label | Test rows | Errors (base) | Errors (tuned) | Most common wrong label (tuned) |
|---|---|---|---|---|
| meetup | TBD | TBD | TBD | TBD |
| secrecy | TBD | TBD | TBD | TBD |
| platform_migration | TBD | TBD | TBD | TBD |
| personal_info | TBD | TBD | TBD | TBD |
| boundary_testing | TBD | TBD | TBD | TBD |
| gift_offer | TBD | TBD | TBD | TBD |
| benign | TBD | TBD | TBD | TBD |

## Big cloud model comparison

The same test set, scored with large hosted models as the bar the student is measured against.

| Model | Score | Notes |
|---|---|---|
| TBD | TBD | TBD |

## PAN-2012 offline replay

A sanity check on real text, run on one local machine only after training. **Only aggregate
counts are reported here.** No message text is printed, logged, stored or shared, and the
corpus is never uploaded or committed.

| Metric | Value |
|---|---|
| Recall (predator conversations that reach an alert) | TBD |
| Median messages until alert | TBD |
| False-alarm rate on normal chats | TBD |
| Settings (model, alert threshold, window) | TBD |

## Generator refusals

Rows the teacher refused or the validator rejected, with the reason where the job log gives it.

| Run | Requested | Kept | Refused / rejected | Reason |
|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD |
