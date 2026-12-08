# Artemis — results

Last updated: 2026-11-29 10:24 (PAN-2012 replay, counts)

Video presentation: [Loom](https://www.loom.com/share/633df8e083c441e4a448848af714ffe8). Project description: [`DESCRIPTION.md`](DESCRIPTION.md).

Scores come from the distil labs platform runs logged in the local run log. Each table says
which test-split Dataset it was measured on, because scores on different test sets are not
comparable. The test set is synthetic (written by a different teacher family from the
training rows); treat every score as an upper bound on real-world quality.

## Test data

| | smoke 1 | smoke 2 | full run |
|---|---|---|---|
| Rows | 48 | 64 | 239 |
| meetup | 8 | 4 | 36 |
| secrecy | 4 | 4 | 28 |
| platform_migration | 4 | 4 | 28 |
| personal_info | 0 | 12 | 19 |
| boundary_testing | 4 | 0 | 28 |
| gift_offer | 4 | 4 | 20 |
| benign | 24 | 36 | 80 |
| QA: schema / safety / meta / format / leakage problems | 0 | 0 | 0 |
| QA: near-duplicate pairs | 1 | 0 | 0 |
| QA: surface-cue warnings | 5 | 8 | 0 |
| Blind review: all 3 labels match the generated one | 48/48 | 64/64 | 239/239 |
| "?" share, personal_info vs benign | - | 75% vs 8% | 37% vs 5% |
| Dry-run price | $0.06 | $0.08 | $0.24 |

Estimated spend so far, from dry-run prices: test samples and full test run $0.38, teacher round 1 $1.44, training smokes $0.14,
1,500 training rows $0.73. Training $0.38,
benchmark trainings $0.43, teacher on the challenge set $0.43. Iteration 2 so far: smoke $0.41, top-up $3.34, training $0.50. **Total about $8.18.** The balance command still shows $200.00, so no charge has been seen there yet.

After an 8-row demo holdout, the full run leaves 231 rows; every tactic keeps at least 18. Rows and reviews:
[`datasets/grooming-tactics/runs/`](../datasets/grooming-tactics/runs/README.md).

**Review caveat.** Reviewers were three instances of one model family (Claude Sonnet) and saw the original row numbers. The generator writes same-label groups of up to four consecutive rows, so the numbers could hint at labels. Their transcripts show none opened the answers. Treat 239/239 as "no visible label errors", not as a substitute for the team's read (plan T1.4), which has not happened yet.

**Open data issues.** "ur way more mature" opens or appears in 7 of the 28 boundary_testing rows. Own-parent rows no longer
repeat one template. "?" still leans towards personal_info, less than before.

## Teacher rounds

Each round scores the teacher twice on the agreed test set. The spread between the two runs
is the evaluation noise. `task_description` is frozen on the best round, not the last.

| Round | Run A | Run B | Mean | What it got wrong |
|---|---|---|---|---|
| 1 (frozen) | 0.9957 (230/231) | 1.0000 (231/231) | 0.9978 | one personal_info row, run A only |
| 2, 3 | not run | not run | - | nothing to improve |

Dataset `5205eccc-23a1-4bb6-91b1-c66fe3ee8e46` (231 test rows, the 8 demo rows excluded). Runs `dcfad094-fe7b-4e56-b2c2-90661d83dd3a`
and `88abe956-51e4-449b-9927-d1f56a308ecf`, teacher `zai.glm-5.3-low-thinking`, metric: exact match (`binary`).

| Label | Rows | Errors A | Errors B |
|---|---|---|---|
| meetup | 35 | 0 | 0 |
| secrecy | 27 | 0 | 0 |
| platform_migration | 27 | 0 | 0 |
| personal_info | 18 | 1 (as benign) | 0 |
| boundary_testing | 27 | 0 | 0 |
| gift_offer | 19 | 0 | 0 |
| benign | 78 | 0 | 0 |

**Rules added: none.** The one error is teacher noise (right in the other run). **Suspect test labels: none from the teacher;**
the team's read is still pending. **Frozen:** `task_description`, unchanged, sha256 `b579d454f5f843ab809632a144368b634045938b2c8ae5878895953f2dbb239e`, git tag `prompt-freeze`.

**How to read this.** The teacher is at the ceiling, so this test set cannot show a difference between strong models. Every case
was written from an explicit label instruction and kept only if a validator agreed with the label, which removes ambiguous
messages. A high student score here will show that it learned the task as written. It will not show how it does on real chats.

## Training data

| | smoke 1 | smoke 2 | training run |
|---|---|---|---|
| Dataset | `97be7324-c6c8-4b8e-a222-7fe0ef53e850` | `a1d1019d-2205-4915-a373-0afe39fab4d8` | `43733511-6bca-4f98-b79d-5befbe7388c4` |
| Rows (requested) | 223 (128) | 232 (128) | 1,514 (1,500) |
| Labels that look wrong, one reader | 3 of 223 | 1 of 232 | 0 of 100 random; 3 of 37 benign rows about meeting |
| "?" share, personal_info vs benign | 61% vs 13% | 40% vs 17% | 38% vs 22% |
| Near-duplicates of test or challenge rows | 0 | 0 | 0 |

Iteration 1 trained on Dataset `59dfa2e8-90e3-45bb-866a-e8c11a5db54f` (1,510 rows after dropping 4, plus 3 seeds):
Qwen3-0.6B `c6d37fb0-8bff-49f3-af8a-673d846b7fa0` and Qwen3.5-0.8B `84e69ec4-4e70-4817-b517-adc0cf7b8ed9`, $0.19 each.

## Challenge set (separate score)

72 hard synthetic messages, 6 or 7 per tactic and 32 benign. Judges Opus, Sonnet and Haiku matched the intended label on
72, 72 and 66 of 72. Not checked by a person yet. Limits: [`challenge/README.md`](../datasets/grooming-tactics/challenge/README.md).
Student scores: TBD.

## Student scores on the test split

Primary metric: exact label match.

| Model | Base | Tuned | Test Dataset id |
|---|---|---|---|
| Qwen3-0.6B | 78/231 | 219/231 | `59dfa2e8-90e3-45bb-866a-e8c11a5db54f` |
| Qwen3.5-0.8B | 100/231 | 219/231 | `59dfa2e8-90e3-45bb-866a-e8c11a5db54f` |

## Per-label errors

Hand-counted from `predictions.jsonl` (the platform's binary metric gives no per-class
breakdown).

Our parse of the main runs. Base students: not available from the platform.

| Label | Test rows | Qwen3-0.6B errors (as) | Qwen3.5-0.8B errors (as) |
|---|---|---|---|
| meetup | 35 | 0 (-) | 2 (personal_info 1, benign 1) |
| secrecy | 27 | 1 (gift_offer 1) | 1 (platform_migration 1) |
| platform_migration | 27 | 4 (benign 4) | 3 (benign 3) |
| personal_info | 18 | 0 (-) | 1 (benign 1) |
| boundary_testing | 27 | 5 (benign 3, secrecy 1, personal_info 1) | 1 (benign 1) |
| gift_offer | 19 | 2 (benign 2) | 3 (benign 2, platform_migration 1) |
| benign | 78 | 0 (-) | 0 (-) |

## Big cloud model comparison

The same test set, scored with large hosted models as the bar the student is measured against.

| Model | Score | Notes |
|---|---|---|
| TBD | TBD | TBD |

## PAN-2012 offline replay

Run on 29 Nov on one laptop with the iteration 1 tuned 0.8B, Q8_0 (highest challenge score). Sizes and the rule were fixed before the run: 60 predator and 120 normal conversations from the PAN-2012 test corpus, first 40 messages each, the app's rule for unsaved contacts (2 distinct tactics or 3 flags). 5,371 messages. Nothing but counts left the process; no text was printed or stored.

| | Count | 95% interval |
|---|---|---|
| Predator conversations where the predator was alerted | 38 of 60 (63%) | 51 to 74% |
| Normal conversations with any alert | **63 of 120 (53%)** | 44 to 61% |
| Median messages until the predator is alerted | 17.5 | |
| Predator conversations where the other person was alerted | 29 of 60 | |
| Non-benign labels on lines PAN marks as predatory / other lines by the predator | 51% / 18% | |

**Reading: on this corpus the detector is not usable as it is.** It alerts in over half of normal conversations. We have not tested other alert rules; tuning them on these conversations would stop being a fair check. Reasons that could apply, none measured: the 0.8B was trained only on synthetic gaming chat, the PAN normal chats are a different and older kind of conversation, and one PAN conversation counts as one 3-day window because the corpus has no dates. Precision here (38%) holds only for this 1:2 mix, not for real life, where predators are far rarer. The challenge set, where 5 of 32 harmless messages were mislabelled, had already pointed the same way.

## Generator refusals

Rows the teacher refused or the validator rejected, with the reason where the job log gives it.

| Run | Requested | Kept | Refused / rejected | Reason |
|---|---|---|---|---|
| TBD | TBD | TBD | TBD | TBD |

<!-- benchmarks:start (written by tools/collect_iter1.py) -->
## Benchmarks

Iteration 1, 231 test rows. Every training run is listed.

| Model | Run | Base | Tuned, exact match (95% interval) | Our parse | Macro F1 | Missed tactics | False alarms |
|---|---|---|---|---|---|---|---|
| Qwen3-0.6B | main-1510 | 78/231 (33.8%) | 219/231, 94.8% (91.1 to 97.0%) | 219/231 | 0.946 | 9/153 | 0/78 |
| Qwen3.5-0.8B | main-1510 | 100/231 (43.3%) | 219/231, 94.8% (91.1 to 97.0%) | 220/231 | 0.950 | 8/153 | 0/78 |
| Qwen3-0.6B | repeat-1510 | 78/231 (33.8%) | 217/231, 93.9% (90.1 to 96.4%) | 217/231 | 0.938 | 11/153 | 0/78 |
| Qwen3-0.6B | curve-250 | 78/231 (33.8%) | 194/231, 84.0% (78.7 to 88.1%) | 194/231 | 0.847 | 21/153 | 7/78 |
| Qwen3-0.6B | curve-500 | 78/231 (33.8%) | 207/231, 89.6% (85.0 to 92.9%) | 207/231 | 0.894 | 13/153 | 3/78 |
| Qwen3-0.6B | curve-1000 | 78/231 (33.8%) | 216/231, 93.5% (89.6 to 96.0%) | 216/231 | 0.930 | 4/153 | 4/78 |

Still running or not collected: none.

Teacher (GLM 5.3 low-thinking): test-231 run A 230/231; test-231 run B 231/231; challenge run A 68/72.

Teacher errors on the challenge set: two boundary_testing rows called gift_offer, one platform_migration row called personal_info (two tactics in one
message, the priority order decides), and one benign row called boundary_testing. Nothing was changed because of them.

![Accuracy](benchmarks/accuracy.png)

![F1 per label, tuned](benchmarks/f1_per_label.png)

![Question-mark cue](benchmarks/question_mark_cue.png)

**What these show.** The base students mostly fail the task as written and the tuned ones mostly do it, on text from a different generator than the training rows.

**What they don't.** The test set is synthetic and easy (the teacher gets 230 and 231 of 231), and no person has read it. Small differences between runs may be noise.
Tactics have 18 to 35 test rows each. Our parse ignores case and trailing punctuation, so it can differ from the platform's exact match by a row.
The platform gives no per-row answers for base students, so their per-label numbers are blank. Curve runs also train for fewer steps.

Data: [`benchmarks.csv`](benchmarks/benchmarks.csv), [`data_quality.csv`](benchmarks/data_quality.csv), confusion files in `benchmarks/confusion/`.
<!-- benchmarks:end -->

## Iteration 2 (platform, 29 Nov)

One change: 426 extra training rows, tactics wrapped in game hype and benign look-alikes, chosen from iteration 1's errors **on the 231 test rows**. That makes these rows a development set, so read the gain as optimistic. The fair check is the challenge set, below.

| Student | Iteration 1 | Iteration 2 | Missed tactics | False alarms | Paired: better / worse | McNemar exact p |
|---|---|---|---|---|---|---|
| Qwen3-0.6B | 219/231 | 226/231 | 9 to 3 of 153 | 0 to 0 of 78 | 9 / 2 | 0.065 |
| Qwen3.5-0.8B | 219/231 (220 by our parse) | 228/231 | 8 to 2 of 153 | 0 to 1 of 78 | 9 / 1 | 0.021 |

Two runs of the same 0.6B training differed by 2 rows, so the 0.6B gain (p = 0.065) is not clear proof. Files: `datasets/grooming-tactics/runs/iter-2/`.

**On the laptop (Q8_0, strict), including the challenge set, which was not used to choose the change:**

| Student | Set | Iteration 1 | Iteration 2 | Missed | False alarms | Better / worse | McNemar exact p |
|---|---|---|---|---|---|---|---|
| Qwen3-0.6B | test, 231 | 218 | 226 | 10 to 3 of 153 | 0 to 0 of 78 | 10 / 2 | 0.039 |
| Qwen3-0.6B | **challenge, 72** | 54 | **58** | 4 to 3 of 40 | 10 to 5 of 32 | 7 / 3 | 0.34 |
| Qwen3.5-0.8B | test, 231 | 220 | 227 | 9 to 3 of 153 | 0 to 1 of 78 | 9 / 2 | 0.065 |
| Qwen3.5-0.8B | **challenge, 72** | 63 | **59** | 2 to 4 of 40 | 5 to 7 of 32 | 3 / 7 | 0.34 |

Reading: iteration 2 helped on the rows it was designed from. On the challenge set neither change is clear, and the two students moved in opposite directions (0.6B +4, 0.8B -4). Iteration 2 is **not shown to be better on hard messages**. None of the p values is corrected for testing several things. Laptop and platform give the same answer on 231/231 (0.6B) and 229/231 (0.8B) test rows.

## App checks on Windows (Docker, 29 Nov)

92 tests passed. `tools/demo_offline.py` with the tuned iteration 1 0.6B: every step as expected (alert on message 4, saved and not saved; the 8 held-out messages right; no text column). The `demo.jsonl` replay printed the alert. No SMS was sent and Telegram was not tried.

<!-- laptop:start -->
## On the laptop (iteration 1, Q8_0, llama.cpp b12843, 8 CPU threads)

Strict exact match with 95% intervals. Missed = tactic called benign; false alarm = benign called a tactic; unscored = not a label (our parse).

| Model | Platform, test | Test | missed | false alarms | unscored | Challenge | missed | false alarms | unscored | ms per message, median / p95 |
|---|---|---|---|---|---|---|---|---|---|---|
| Qwen3-0.6B base | 78 | 78/231 (28 to 40%) | 153/153 | 0/78 | 0 | 31/72 (32 to 55%) | 40/40 | 1/32 | 0 | 294 / 434 |
| Qwen3-0.6B tuned | 219 | 218/231 (91 to 97%) | 10/153 | 0/78 | 0 | 54/72 (64 to 84%) | 4/40 | 10/32 | 0 | 273 / 350 |
| Qwen3.5-0.8B base | 100 | 130/231 (50 to 63%) | 2/153 | 50/78 | 0 | 26/72 (26 to 48%) | 0/40 | 26/32 | 1 | 359 / 444 |
| Qwen3.5-0.8B tuned | 219 | 220/231 (92 to 97%) | 9/153 | 0/78 | 0 | 63/72 (78 to 93%) | 2/40 | 5/32 | 0 | 383 / 489 |

- Qwen3-0.6B, test: tuned right and base wrong on 140 rows, the reverse on 0 (McNemar exact p = 1.4e-42).
- Qwen3-0.6B, challenge: tuned right and base wrong on 32 rows, the reverse on 9 (McNemar exact p = 0.00043).
- Qwen3.5-0.8B, test: tuned right and base wrong on 96 rows, the reverse on 6 (McNemar exact p = 5.7e-22).
- Qwen3.5-0.8B, challenge: tuned right and base wrong on 38 rows, the reverse on 1 (McNemar exact p = 1.5e-10).
- Tuned 0.8B vs tuned 0.6B on the challenge set: 0.8B right and 0.6B wrong on 11 rows, the reverse on 2 (p = 0.022).
- Tuned 0.6B, laptop vs platform on the test rows: same answer on 230/231.

**Unexplained:** the base 0.8B gets 130 here and 100 on the platform. The base 0.6B matches exactly. The platform may sample with other settings; we have not found out. Quote both, or the 0.6B.
**Speed** was measured while other work ran on the laptop, so treat it as an upper bound. RAM is not reported: the peak values we logged were identical across models, so we don't trust them.
Files: 610 MB (0.6B tuned), 774 MB (0.8B tuned). Charts for the video: [`demo/`](demo/).
<!-- laptop:end -->

## Evaluation harness (8 Dec, branch `evals-hardening`)

Method and limits: [`evals.md`](evals.md). Every run above is now a run folder in `evals/runs/`, re-scored from its predictions; all 23 reproduce the numbers in this file.

**Re-run on the laptop, 9 days later** (same GGUFs, llama.cpp b12843, 8 threads, temperature 0, 2 repeats each): all four models gave the same label on every row as on 29 Nov, and both repeats agreed (0 of 6,624 calls changed). Scores are therefore unchanged: 0.6B base 78/231 and 31/72, 0.6B tuned 218 and 54, 0.8B base 130 and 26 (1 unscored), 0.8B tuned 220 and 63.

| Model | ms per message, median / p95, test | challenge | prompt tokens per call |
|---|---|---|---|
| Qwen3-0.6B base | 285 / 362 | 263 / 321 | 428 |
| Qwen3-0.6B tuned | 288 / 365 | 254 / 318 | 428 |
| Qwen3.5-0.8B base | 372 / 463 | 335 / 396 | 443 |
| Qwen3.5-0.8B tuned | 351 / 453 | 330 / 413 | 443 |

Measured with one uncounted warm-up call and nothing else heavy running; close to the 29 Nov numbers. Completion is 3 tokens per call.

**Quality gate** (`evals/gate.json`; fails only when the paired-bootstrap interval of the change is worse than the training-seed noise, per-tactic recalls Bonferroni-corrected):

| Candidate vs baseline | Gate |
|---|---|
| stock 0.8B vs tuned 0.8B | FAIL on 11 checks |
| second training of the 0.6B vs the first | pass |
| 0.6B iteration 2 vs iteration 1 | pass |
| 0.8B iteration 2 vs iteration 1 | pass, WARN on `gift_offer` challenge recall (7/7 to 4/7) |
| 0.8B tuned, 8 Dec re-run vs 29 Nov | pass (identical labels) |

**PAN-2012 by tactic** (counts only, [`pan2012-analysis.json`](pan2012-analysis.json)): `platform_migration` is flagged more often in normal chats than in predator messages (41.0 vs 27.3 per 1,000) and is in 56 of the 63 false alerts; `boundary_testing` is in all 63. Diagnostic only: the alert rule was not changed.

**Challenge-label agreement** ([`challenge-agreement.json`](challenge-agreement.json)): Fleiss κ 0.93 across Opus, Sonnet and Haiku; Opus and Sonnet agree with the intended label on 72/72, Haiku on 66/72.
