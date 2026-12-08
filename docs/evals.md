# Evaluation

How the Artemis label model is measured, how a change is gated, and what the numbers do not show.
Everything here runs with the Python standard library, except the trace queries (chDB).

## The task and the costly errors

One chat message in, one of seven labels out: six grooming tactics (`meetup`, `secrecy`,
`platform_migration`, `personal_info`, `boundary_testing`, `gift_offer`) or `benign`. The app
alerts a parent when a contact accumulates flags (`artemis/store.py`), so the two errors that
matter are different in kind:

- **missed tactic**: a tactic row called `benign`. The pattern never builds up; nobody is told.
- **false alarm**: a `benign` row called a tactic. Enough of them alert a parent about an innocent contact.

Both are reported on their own, next to macro F1 (the seven labels weighted equally, so an
18-row tactic counts as much as 78 benign rows) and accuracy. An answer that is not a label is
`unscored`: the app shows it as "detector offline", never as benign, and the gate fails on any.
Predictions are parsed with `artemis.labels.parse_label`, the parser the app uses, so these are
the numbers the product would see.

## Golden sets

Frozen in `datasets/grooming-tactics/golden/` with sha256 hashes in `MANIFEST.json`
(`tools/freeze_golden.py`). Row ids are hashes of the text: prediction files and traces carry
ids, never text.

| Set | Rows | Written by | Labels checked by | Use |
|---|---|---|---|---|
| `test` | 231 (78 benign, 18-35 per tactic) | Kimi K3.1 Pro | GLM 5.3 validator, 3 Claude Sonnet reviewers | the held-out test set |
| `challenge` | 72 (32 benign, 6-7 per tactic) | Claude Sonnet, told to write hard cases | Opus, Sonnet, Haiku, blind (Fleiss κ 0.93) | separate score; never used to choose a model |

Before this work the 231 test rows only existed inside prediction files
(`datasets/grooming-tactics/test.jsonl` is empty); the freeze checks that all 16 committed test
runs hold exactly the same rows.

## Runs

```
python tools/eval.py run --model tuned --split all --server <llama-server>   # one command
python tools/eval.py diff evals/runs/<A> evals/runs/<B>                       # regression report
python tools/eval.py gate                                                     # evals/gate.json
python tools/eval.py check                                                    # what CI runs
```

Each run is a folder in `evals/runs/`: `predictions.csv` (row id, gold, prediction, latency,
tokens, time; no text), `meta.json` (model sha256, prompt sha256, dataset sha256, git commit,
parameters, cost basis) and `metrics.json` (recomputed from the predictions; CI checks it still
matches). The 23 hackathon runs are imported as run folders (`tools/eval.py backfill`), with
what they did not record (per-call latency, tokens) left empty.

**Intervals.** Single runs: percentile bootstrap, 2,000 resamples stratified by gold label,
seed 13; plus Wilson intervals on the counts, because a bootstrap of a rate with zero events is
[0, 0]. Comparisons: a paired bootstrap of the difference on the same rows, and an exact
McNemar test on the rows only one run got right.

## Three kinds of noise

| Source | How it is measured | Size here |
|---|---|---|
| Test-set sampling | paired bootstrap on each comparison | macro F1 ±0.03 on test, ±0.09 on challenge |
| Training randomness | the same 0.6B training run twice on the platform | 8 of 231 rows differ; macro F1 0.946 vs 0.938 |
| Inference | `--repeats 2` on the laptop, temperature 0, and the same files re-run 9 days after the hackathon | 0 of 6,624 calls changed label: 4 models × 2 sets × 2 repeats, plus the hackathon runs |

So inference adds no noise here: at temperature 0, with one request at a time on the same
llama.cpp build, the labels are deterministic. That would not survive a different build, batch
size or GPU, and `04_drift.sql` is there to catch it. The noise band therefore comes from the
first two rows. The training repeat is one pair, so it is a floor, not a distribution.

## Quality gate

`evals/gate.json` names a baseline and a candidate run for each golden set. For each gated
metric (macro F1, missed-tactic rate, false-alarm rate, recall of each tactic) the gate takes the
paired bootstrap of candidate minus baseline, oriented so that positive is worse:

- **FAIL** if the whole interval is worse than the training-seed noise, at α = 0.05; for the
  six per-tactic recalls at α = 0.05/6 (one family, Bonferroni), so that six small labels do not
  make an unchanged model fail by chance.
- **WARN** if only the uncorrected 95% interval is. Shown, does not block.
- Any unscored answer fails.

Checked on real pairs from the hackathon:

| Candidate vs baseline | Gate |
|---|---|
| stock 0.8B vs tuned 0.8B | FAIL on 11 checks (macro F1 0.95 → 0.56, false alarms 0% → 64%) |
| a second training of the 0.6B vs the first (nothing changed) | pass |
| 0.6B iteration 2 vs iteration 1 | pass |
| 0.8B iteration 2 vs iteration 1 | pass, **WARN**: `gift_offer` recall on the challenge set 7/7 → 4/7, all three called benign |

The last row is the useful one. The team read iteration 2 as "not shown to be better on hard
messages" (overall McNemar p = 0.34). Per label, the gate points at what to read next: three
gift offers the old model caught now pass as benign. Seven rows cannot settle it; that is what
WARN means.

**What can it detect?** Roughly: a macro F1 drop of 0.03 on test. On challenge, a tactic with
7 rows that loses 3 of them only reaches WARN; it needs to lose about 4 to FAIL. Smaller
regressions pass. Growing the golden sets is the only real fix.

**CI** (`.github/workflows/evals.yml`) runs the unit tests, `eval.py check` and `eval.py gate`,
and uploads the trace report. It does not run a model: the GGUFs are 610-830 MB, not published,
and CI should not depend on them. The trade-off: CI cannot tell whether a new model is good, only
whether the committed evidence for it holds. To make that meaningful, `check` binds the
evidence to the code:

- the golden sets must match their hashes;
- every run's `metrics.json` must reproduce from its predictions;
- **the gate's candidate must have been run with the current `task_description`**: change the
  prompt without committing a new run and CI fails;
- no golden message may appear in any run folder.

## Traces in chDB

`tools/traces.py` loads every run into two ClickHouse tables (`evals.runs`, `evals.calls`; no
text column) and runs the queries in `evals/sql/`. Needs chdb: Linux, macOS, CI or the app image.

What the five queries show (8 live runs today plus the 23 imported ones, 6,624 calls):

- **`01_failing_labels`**: on the test set, 9 of the 0.8B's 11 errors are tactics called
  `benign`: the costly direction. `platform_migration` is the weakest label (4 of 27 missed,
  all to benign) for both students. On the challenge set the 0.8B's errors turn into false
  alarms instead: 5 of 32 benign messages flagged, 2 of them as `gift_offer`.
- **`02_latency`**: p50 330-372 ms and p95 396-463 ms per message for the 0.8B, 254-288 / 318-365 ms
  for the 0.6B, on 8 laptop CPU threads. Each call is about 440 prompt tokens and 3 completion
  tokens: nearly all the work is reading the system prompt, so prompt caching matters more
  than generation speed.
- **`03_unscored`**: only the stock 0.8B ever answers with something that is not a label (1 of
  72 challenge rows, the same row in every run). Both tuned students: 0.
- **`04_drift`**: 24 comparisons of the same model file on the same rows, across repeats and
  across 9 days: 0 labels changed.
- **`05_cost_latency`**: tuned 0.8B, 95.2% accuracy at 357 CPU-seconds per 1,000 messages on the
  laptop and no per-call fee; the teacher, 99.8% at an estimated $3.12 per 1,000 on the platform.

Example output of the first query (tuned students, live runs, test set, errors only):

```
model              split  gold                rows  errors  error_rate  mistaken_for
qwen3-0.6b-tuned   test   boundary_testing      27       6       0.222  benign x4, personal_info x1, secrecy x1
qwen3.5-0.8b-tuned test   gift_offer            19       3       0.158  benign x2, platform_migration x1
qwen3-0.6b-tuned   test   platform_migration    27       4       0.148  benign x4
qwen3.5-0.8b-tuned test   platform_migration    27       4       0.148  benign x4
qwen3-0.6b-tuned   test   gift_offer            19       2       0.105  benign x2
qwen3.5-0.8b-tuned test   meetup                35       2       0.057  benign x1, personal_info x1
```

## Synthetic test vs real chats

The model looks strong on the synthetic sets and is not usable on real chats: on PAN-2012
(local, counts only) it alerts on 38 of 60 predator conversations and on 63 of 120 normal ones.

**Why the synthetic sets cannot see this.** Each test message was written *from* a label ("write
a message that asks the child to keep a secret") and kept only if a validator independently
agreed with that label. The generator and the filter both remove ambiguity: what survives is
what a model can label. The teacher scores 230 and 231 of 231, so the test set is at its
ceiling; the challenge set's writers were told to keep every message decidable, and its
"contested" file is empty. Real chats are mostly the cases this process throws away: adults
flirting, kids joking, moving to another app for ordinary reasons.

**Where the false alarms come from** (`tools/pan12_analysis.py`, from the cached labels only;
`docs/pan2012-analysis.json`):

| Tactic | Flags per 1,000 messages, normal chats | in predator messages | In how many of the 63 false alerts | False alerts left without it | True alerts left without it |
|---|---|---|---|---|---|
| boundary_testing | 39.2 | 112.0 | 63 | 47 | 23 of 38 |
| platform_migration | 41.0 | 27.3 | 56 | **37** | 36 of 38 |
| personal_info | 23.7 | 35.1 | 46 | 52 | 35 of 38 |
| gift_offer | 8.5 | 14.6 | 16 | 56 | 36 of 38 |
| secrecy | 7.9 | 11.7 | 12 | 61 | 36 of 38 |
| meetup | 1.8 | 12.7 | 5 | 62 | 36 of 38 |

- `platform_migration` fires *more* often in normal chats than in predator messages. It is in 56
  of the 63 false alerts; without it, 26 of them go and only 2 true alerts are lost. In 2000s
  chat, "add me on MSN" is ordinary; in a game chat it may not be. The synthetic data had no way
  to teach that difference.
- `boundary_testing` is in every false alert, and also carries the most real signal (2.9×).
  Flattery between adults and flattery aimed at a child read the same to a one-message model.
- `meetup` is rare and the most specific (7×).
- No setting of the alert rule separates the two: the strictest one tried still alerts in 8 of
  120 normal conversations while catching 19 of 60 predators.

None of this was used to change the rule: tuning on these 180 conversations would turn the
check into training data.

**What a better golden set looks like.**

1. **Real, human-labelled messages**, with consent and a child-safety partner (the hackathon
   could not do this), sampled from the traffic the app would see, not written from labels.
2. **Hard negatives by design**: benign messages that share a tactic's surface (moving to
   Discord to play, a parent asking for a secret birthday plan, compliments between friends),
   written or collected by people, not by the model family that wrote the rest.
3. **Ambiguous rows kept**, labelled by two people with an "unsure" option, and agreement
   reported. Today κ = 0.93 is agreement between Claude models on rows chosen to be decidable.
4. **Conversation-level labels**, because the product alerts on patterns: the unit that matters
   is a contact over days, not a message.
5. **Base rates**: predators are far rarer than 1 in 3 conversations, so false-alarm rate per
   normal conversation is the number to hold down, with precision quoted at a realistic rate.

## Reproduce

```
python tools/freeze_golden.py --check          # golden sets match the committed runs
python tools/eval.py backfill                  # (already committed) import hackathon runs
python tools/eval.py run --model tuned --split all --repeats 2 --server <path to llama-server>
python tools/eval.py check && python tools/eval.py gate
python tools/judge_agreement.py
python tools/pan12_analysis.py --predators <PAN-2012 problem1 ground truth>   # local only
docker run --rm -v ${PWD}:/work artemis-app python tools/traces.py             # Windows
python -m unittest discover -s tests            # evals tests run without packages; chDB ones skip
```

## Limitations

- **Every message is synthetic** and no person has read either golden set. Writers and judges
  are LLMs; the challenge set's writer and all three judges are Claude models.
- **Small sets.** 18-35 rows per tactic on test, 6-7 on challenge: one row moves a challenge
  recall by 14 points. The gate can only catch large per-label regressions.
- **One training repeat** gives the seed-noise floor: a single pair, 0.6B only.
- **The PAN-2012 check is 180 conversations from one 2012 corpus**, a different population
  (adults, decoys, IRC) from children in game chats, and one conversation stands in for the
  3-day window because the corpus has no dates. It shows the model does not transfer; it does
  not show how it would do on real game chats.
- **CI runs no model.** It gates committed runs and binds them to the prompt; a model change is
  only gated once someone commits its run. Platform scores (stock students) and the teacher
  cannot be re-run here.
- **Latency is one laptop CPU**, not a phone. Hackathon runs shared the CPU with other work.
- **Costs are estimates**: the teacher's dry-run price per job spread over its rows; local cost
  is CPU time only.
- **No LLM-as-judge.** Labels have ground truth; a judge would add a second model to trust. The
  judges were used once, to check the challenge labels, and their agreement is reported.
