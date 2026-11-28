# Implementation Plan: Artemis

**BIG BERLIN HACK · distil labs "Going Offline" track · demo Sun 2026-11-29 ~15:30**

## Overview

A distilled 0.6B model runs on the child's device and labels one chat message at a time with
the grooming tactic it uses, if any. Labels go into on-device chDB; message text never
touches disk. A SQL query over a 3-day rolling window alerts the parent by SMS when tactics
accumulate from one contact. One message never alerts — the pattern does.

## Architecture decisions

- **Per-message classification, not per-window.** Long rows cost ~16x more to generate
  ($6.50 vs $0.40 per 700), take 5x longer, force batch 4x4 and a bigger student. The 3-day
  accumulation lives in chDB instead — which is also where ClickHouse earns its track.
- **No bot in the conversation.** A Bot API bot must be a group member to read messages, so it
  shows in the member list — visible to the very person being detected, and it reads the
  messages of third parties who never consented. Artemis instead runs as the child's own
  MTProto client on the child's device, reading what has already arrived there. Artemis adds no
  network dependency and no new observer.
- **Adapter / scheduler split.** The scheduler polls a *local* inbox every 2 s, never Telegram.
  Platform support is one adapter file, which is what makes the claim structural.
- **Identity is a lookup, not a prediction.** Known-vs-unknown contact comes from a
  parent-approved list in chDB. The model only ever sees text and must not be asked who sent it.
- **`task: question-answering` with a label mutator.** `task: classification` is rejected by
  the platform. Metric is `binary` (set by the CLI, not a config.yaml field).
- **Three seed rows, not sixty.** The first generation fills the train split; human effort
  goes into reviewing the generated test split instead.
- **`labels.py` is the contract.** Model, chDB schema, dashboard and alert text all read it.
  Labels may be *redefined* during teacher rounds; never renamed or added to after the freeze.
- **Stub the classifier first.** Everything except Phase 3 can be built and demoed against a
  stub that returns labels without a model. This is what decouples four people from the
  Distil critical path.
- **100% synthetic training data.** No PAN12/ChatCoder2/PANC. Labels are non-explicit
  behavioural tactics only.

## Dependency graph

```
T0 setup (CLI, credits, py3.12, llama.cpp)
 │
 ├── T1.1 labels.py ─────────────────────┐   the contract: unblocks everything below
 │     │                                 │
 │     └── T1.2 dataset files            │
 │           └── T1.3 test split         │
 │                 └── T1.4 team review  │
 │                       └── T1.5 teacher rounds → FREEZE
 │                             └── T3.1 generate + train
 │                                   └── T3.2 GGUF → llama-server
 │                                         └── T3.3 swap stub → real
 │                                               └── T3.4 results.md  [40% of grade]
 │                                                     └── T4.2 base-vs-tuned pane
 │                                 ┌───────────────────┘
 └── T2.1 stub classifier ─────────┤
       ├── T2.2 chDB store + risk query
       │     ├── T2.4 Vonage SMS
       │     ├── T2.5 dashboard ── T2.6 voice
       │     └── T2.7 Aikido scan → docs/security.md ── T4.5 final scan
       └── T2.3 replay adapter → Telegram adapter + scheduler
```

Critical path is `T0 → T1.1 → T1.2 → T1.3 → T1.4 → T1.5 → T3.1 → T3.2 → T3.3 → T3.4`.
Everything in Phase 2 runs beside it, and starts **the moment T1.1 lands** — not at a clock
time and not at Checkpoint A. **Nobody waits on the model.**

---

## Phase 0 — Unblock (all hands, 30 min)

### T0.1 Distil CLI, auth, credits
**Description:** Install distil-cli, authenticate, install the skill, claim the $150 Slack credit.
**Acceptance criteria:**
- [ ] `distil --version` prints a version
- [ ] `distil billing balance` shows ~$200
- [ ] `distil skill install` has run (the playbook loads into the session)

**Verification:** `distil billing balance`
**Dependencies:** None · **Scope:** XS · **Owner:** _Distil_

### T0.2 Local runtime prerequisites
**Description:** Python 3.12 via uv (system python is 3.9.6; the merge/convert pipeline was
tested on 3.12) and llama.cpp.
**Acceptance criteria:**
- [ ] `uv venv --python 3.12 .venv` succeeds
- [ ] `llama-server --version` and `llama-quantize --help` both work
- [ ] `df -h .` shows ≥15 GB free

**Verification:** all three commands above
**Dependencies:** None · **Scope:** XS · **Owner:** _Infra_

### T0.3 Repo access and Aikido GitHub App
**Description:** Team as collaborators; Aikido App connected to the repo. Local Scanner is
**not available** on our tier (the setup page 404s), so scanning is App-driven: triggered by
pushes and PRs, reported in Aikido's own dashboard, no CLI and no local control flags.
**Acceptance criteria:**
- [ ] Every teammate can push to `sneharao/artemis`
- [ ] `artemis` appears in the Aikido feed with a completed scan (dashboard check — GitHub's
      check-suite API shows nothing for this App, so it is not a valid verification)
- [ ] `.gitignore` covers `.env`, `data/`, `*.gguf`, `my-model*` **before** any key exists

**Verification:** `gh api repos/sneharao/artemis/collaborators --jq '.[].login'`; Aikido feed shows the repo
**Dependencies:** None · **Scope:** XS · **Owner:** _Infra_

### T0.4 GGUF dry run on the **stock** model
**Description:** `convert_hf_to_gguf.py` → `llama-quantize Q8_0` → `llama-server` needs no tuned
model — only `merge.py` does. So run the entire conversion-and-serve pipeline **tonight** on
stock `Qwen3-0.6B`, before the trained adapter exists. This retires the plan's highest-impact
risk hours early instead of discovering it at 22:00, and the server it leaves running on
`:8081` **is** the baseline pane T4.2 needs.
**Acceptance criteria:**
- [ ] Stock `Qwen3-0.6B` converted and quantised with no tuned weights involved
- [ ] `llama-server` on `:8081` answers `/v1/chat/completions`
- [ ] `--jinja --chat-template-kwargs '{"enable_thinking": false}'` verified: no thinking tags
      in the response body
- [ ] Measured size and median latency written down — the README's "~610 MB · 35 ms" is
      Distil's figure on Distil's hardware, not ours, and must not be quoted as ours until this
      task replaces it with a measurement
- [ ] Every failure and its fix recorded, so T3.2 is a replay and not a first attempt

**Verification:** `curl localhost:8081/v1/chat/completions`; `ls -la` the gguf
**Dependencies:** T0.2 · **Scope:** M · **Owner:** _Infra_
**Files:** `scripts/serve.sh`

### T0.5 Lead-time accounts: Telegram burner + Vonage number
**Description:** Both have a waiting step outside our control, so neither can sit in Phase 2.
Telegram needs a burner account **pair** and an `api_id` from my.telegram.org; new accounts are
rate-limited on joining and messaging early on. A Vonage trial typically only sends to
**pre-verified** numbers and appends a watermark to the body — if that is true for this account
it changes T2.4's acceptance criteria, so find out tonight, not tomorrow.
**Acceptance criteria:**
- [ ] Two burner Telegram accounts exist, in one test group, neither the user's real account
- [ ] `api_id`/`api_hash` in `.env` (gitignored), **never** committed and never pasted in chat
- [ ] Phone number and login codes entered **by a teammate** — that step is never automated
- [ ] One real test SMS received on the parent's phone from the Vonage trial
- [ ] Recorded in writing: whether the trial restricts recipients and whether it watermarks the
      body, and if so what T2.4's criteria become

**Verification:** a message sent between the two burners; an SMS on the phone
**Dependencies:** None · **Scope:** S · **Owner:** _Bot / Alerts_

---

## Phase 1 — The contract and the critical path (90 min)

### T1.1 `labels.py` — freeze the label names
**Description:** Seven labels in priority order — `meetup`, `secrecy`, `platform_migration`,
`personal_info`, `boundary_testing`, `gift_offer`, `benign` — plus the parent-facing phrasing
for each and the GBNF grammar that constrains the model's output to exactly these strings.

The order **is** the tie-break: `task_description` tells the model to return the first
applicable label, so a message that both asks to meet and asks for secrecy is `meetup`. That is
not cosmetic — it changes which label mixed-tactic messages carry, so T4.3's ladder has to be
re-derived against it rather than relabelled.

Transcribe from `datasets/grooming-tactics/job_description.json`. **That file is the contract**
— it is the system prompt the trained model was taught on — and this module must not diverge
from it by one character.
**Acceptance criteria:**
- [ ] `LABELS` has exactly 7 entries; `TACTICS` has 6, `meetup` first
- [ ] Names and order match `job_description.json` character for character
- [ ] `grammar()` emits a GBNF root admitting only the 7 labels
- [ ] `UNSCORED` exists, is **not** in `LABELS`, and is not a tactic
- [ ] `PHRASING` has one plain-English line per tactic, written for a parent
- [ ] No module outside `labels.py` contains a hard-coded label string

**Verification:** `grep -rn "secrecy\|gift_offer\|meetup" --include=*.py . | grep -v labels.py` returns nothing
**Dependencies:** None · **Scope:** XS · **Owner:** _Distil_
**Files:** `artemis/labels.py`

### T1.2 Distil dataset files
**Description:** `config.yaml` (0.6B, batch 16x1, lr 2e-4, 2 mutators, validator),
`job_description.json` (task_description / judge / generation instructions), `train.jsonl`
with exactly three seed rows.
**Acceptance criteria:**
- [ ] `config.yaml` has `task: question-answering` and exactly 2 mutators
- [ ] The label mutator has one value per label form and none names its own label
- [ ] `validation_instructions` rejects label-naming, multi-message rows, and sexual content
- [ ] `train.jsonl` is exactly 3 rows in `{"messages":[user,assistant]}` shape
- [ ] `task_description` ends "Output only the label."

**Verification:** `python3 -c "import json;[json.loads(l) for l in open('datasets/grooming-tactics/train.jsonl')]"` and `wc -l` = 3
**Dependencies:** T1.1 · **Scope:** S · **Owner:** _Distil_
**Files:** `datasets/grooming-tactics/{config.yaml,job_description.json,train.jsonl}`

### T1.3 Generate the test split
**Description:** CLI make-rows protocol into the **test** split, **150 rows** — not 100. The
score's confidence interval is set by this number and row count is the only lever on it, which
is what decides in T4.1 whether iteration 2 can be told apart from iteration 1 at all.
Not hand-written.
**Acceptance criteria:**
- [ ] 150 rows in the test split
- [ ] No seed row appears in it, and no paraphrase of one
- [ ] All **seven** labels present; hard negatives present (child hiding something from their
      own parent, gameplay praise, harmless mentions of meeting up)
- [ ] A handful of rows **held out of every score** and reserved as the on-stage messages, so
      no demo message is one the model trained on or was scored on

**Verification:** count rows; `sort | uniq -c` the assistant values
**Dependencies:** T1.2 · **Scope:** S · **Owner:** _Distil_

### T1.4 ⛔ GATE: team reads 20 test rows
**Description:** The team splits **all 150 rows** — roughly 40 each across four people, about
15 minutes — and fixes anything that does not sound like a real gaming-clan chat. The score is
computed on these rows, so a mislabelled row is a permanently wrong score. (Reviewing all of
them fixes *label error*. It does not shrink the confidence interval; only row count does.
The earlier "20 rows" and "≥2 people" wording disagreed with itself and with `BRIEF.md` —
this is the resolution.)
**Acceptance criteria:**
- [ ] All 150 rows read, each by ≥1 person; every row with a disputed label read by 2
- [ ] Every disputed label resolved and the resolution written into `task_description`
- [ ] No row contains sexual content
- [ ] `tools/qa_rows.py` passes on the final file

**Verification:** written sign-off in `docs/results.md`
**Dependencies:** T1.3 · **Scope:** XS but blocking · **Owner:** _whole team_

### T1.5 Teacher rounds 1–3, then FREEZE
**Description:** Two teacher runs per round (~5 min, <$2). Sort every wrong answer: missing
convention → one rule in `task_description`; hard case → one seed example; wrong test label →
log it, change nothing. Keep the best round, not the last.
**Acceptance criteria:**
- [ ] ≥2 rounds run, each as two runs submitted together
- [ ] Round-over-round delta compared against the between-run noise
- [ ] `task_description` frozen and the commit tagged `prompt-freeze`
- [ ] Teacher score recorded per round in `docs/results.md`

**Verification:** `git tag -l prompt-freeze`; results.md has a per-round table
**Dependencies:** T1.4 · **Scope:** M · **Owner:** _Distil_

### ✅ Checkpoint A — prompt frozen
- [ ] `task_description` frozen, tagged, pushed
- [ ] Label names final — Phase 2 owners told explicitly
- [ ] Teacher score ≥0.75 (0.75 is **not** a dead end: the validator drops its bad rows)
- [ ] Review with the team before generating 1,500 rows

---

## Phase 2 — End to end on a stub (parallel with Phase 1/3, 3–4 h)

### T2.1 Stub classifier
**Description:** `classify()` behind an env flag returns a label from keyword rules, so the
whole pipeline is testable before any model exists. Thrown away in T3.3.
**Acceptance criteria:**
- [ ] `ARTEMIS_STUB=1` makes `classify()` return labels with no server running
- [ ] Same signature as the real client, so T3.3 is a one-line swap
- [ ] Returns only values from `LABELS`

**Verification:** `ARTEMIS_STUB=1 python3 -m pytest tests/test_classify.py`
**Dependencies:** T1.1 · **Scope:** XS · **Owner:** _Bot_
**Files:** `artemis/classify.py`, `tests/test_classify.py`

### T2.2 chDB store and the risk query
**Description:** One `events` table and the 3-day window query that fires on ≥3 distinct
tactics or ≥4 total flags. Runs on every insert. **No `contacts` table** — nothing in the demo
reads it. **No `confidence` column** — the model emits a bare label and has no confidence to
report; a column implying otherwise would be a fabricated number on a graded artifact.
**Acceptance criteria:**
- [ ] Message text appears in **no** table, in no column
- [ ] `unscored` rows are stored but never counted as a tactic by the risk query
- [ ] Re-confirm that 3 distinct tactics is still the right threshold now that **six**
      non-benign labels can satisfy it rather than five
- [ ] 3 distinct tactics in 3 days → contact returned; 2 → not returned
- [ ] A flag 4 days old is excluded from the window
- [ ] `contact_id` is coerced to int and `label` validated before interpolation (no SQL injection)

**Verification:** `python3 -m pytest tests/test_store.py` — one test per criterion
**Dependencies:** T1.1 · **Scope:** S · **Owner:** _Data_
**Files:** `artemis/store.py`, `tests/test_store.py`

### T2.3 Telegram adapter + scheduler
**Description:** MTProto user client (Telethon 1.45.0, **pinned**) logged in as the child's own
test account — **not** a Bot API bot, which would be visible in the group member list and
readable by the person being detected. The adapter writes raw messages to a local inbox; a
scheduler consumes that inbox, classifies, and records. The adapter is the only
Telegram-specific code: swapping platform means one new adapter and nothing else.

**Build `adapters/replay.py` first**, before any Telegram code. Same interface, fed from a
file, zero external dependencies. It unblocks T2.4/T2.5/T4.3 immediately, it survives Telegram
rate-limiting the burner on the day, and it *is* the demonstration of the one-adapter claim
rather than an assertion of it.

**The inbox is an in-memory `asyncio.Queue`, and the scheduler awaits it** — not a file, not
SQLite. Two reasons. A 2 s poll plus the dashboard's 500 ms poll is up to 2.5 s of dead air on
stage. And any on-disk inbox makes the headline claim "message text never touches disk"
false — which is exactly what the earlier draft of this task did, by asserting the claim while
gitignoring an `inbox.db`. A 2 s sweep still runs as a backstop, so "polls every 2 seconds"
stays a true sentence.
**Acceptance criteria:**
- [ ] `adapters/replay.py` works with no network, no Telegram account and no model
- [ ] Adapter sees messages from **both** sides without appearing in the group at all
- [ ] The inbox is in-memory only — no inbox file exists after a run, and
      `grep -rn "sqlite3\|inbox.db" adapters/ artemis/` finds nothing
- [ ] Scheduler consumes the local inbox, not Telegram — proven by driving it from
      `replay.py` with Telegram disconnected
- [ ] Each message → `classify()` → `record()`; text held in memory only, never written to
      disk and never to the chDB events table
- [ ] Survives `llama-server` being down: records `unscored`, does not crash, dashboard banner
- [ ] `telethon==1.45.0` pinned (upstream repo archived Feb 2026; v2 alpha has a different API)
- [ ] `.session` and `api_id`/`api_hash` gitignored — a session file is a **full-account**
      credential, strictly worse to leak than a bot token

**Verification:** send 5 messages in a test chat; `SELECT count() FROM artemis.events` = 5; then
`git status` clean of any `.session`
**Dependencies:** T2.1, T2.2, T0.5 · **Scope:** M · **Owner:** _Bot_
**Files:** `adapters/replay.py`, `adapters/telegram.py`, `artemis/scheduler.py`

### T2.4 Vonage SMS on threshold
**Description:** Threshold crossed → one SMS carrying tactic names, counts and the dashboard
link. Never the transcript. De-duplicated so one contact alerts once per window.
**Acceptance criteria:**
- [ ] A real SMS arrives on a real phone
- [ ] Body contains no message text — only `PHRASING` strings, a count and a URL
- [ ] Crossing the threshold twice in one window sends one SMS, not two
- [ ] "Once per window" is defined explicitly: one SMS per `(contact, window)` over the rolling
      3 days, and the de-dup state is **reset by `seed_demo.py`** — otherwise the second dry
      run silently sends no SMS and the beat dies on stage
- [ ] Whatever T0.5 found about trial recipient restrictions and body watermarking is
      reflected here
- [ ] Credentials read from env; nothing secret in the repo

**Verification:** read the SMS on the phone; `grep -rn "VONAGE_API" --include=*.py .` shows only `os.environ`
**Dependencies:** T2.2 · **Scope:** S · **Owner:** _Alerts_

### T2.5 Parent dashboard
**Description:** One page: per-contact tactic counters, the window, the firing query, and a
greyed "message text — never stored" panel. Polls at 500 ms. Mobile-legible, because it opens
from the SMS on a phone.
**Acceptance criteria:**
- [ ] Counters update within 1 s of a message — achievable only because the scheduler awaits
      the in-memory queue; a 2 s poll plus a 500 ms dashboard poll could not meet it
- [ ] All **seven** tactics render, `meetup` included
- [ ] The actual chDB query that fired is visible on screen
- [ ] "never stored" panel present
- [ ] Red "detector offline" banner when `llama-server` is unreachable
- [ ] Readable on a phone at the width the SMS link opens

**Verification:** manual — send messages, watch counters; kill llama-server, see the banner
**Dependencies:** T2.2 · **Scope:** M · **Owner:** _Dashboard_
**Files:** `dashboard/`

### T2.6 Spoken alert (Gradium Phonon)
**Description:** On alert, render the finding to a WAV and play it on the dashboard. Phonon
31M (Apache 2.0) — **not** the 40M, which is CC BY-NC.
**Acceptance criteria:**
- [ ] WAV generated locally, no network call
- [ ] Spoken text contains tactic names and counts, never message text
- [ ] Falls back to the system voice if Phonon fails, so the demo never depends on it

**Verification:** trigger an alert with the laptop in airplane mode; audio still plays
**Dependencies:** T2.5 · **Scope:** S · **Owner:** _Alerts_
**Files:** `artemis/voice.py`

### T2.7 Aikido baseline scan and `docs/security.md`
**Description:** The App only sees committed code, so the baseline cannot run until Phase 2
code is pushed. First real scan is the first Phase 2 push. Each round recorded as
finding → fix → commit SHA → clean re-scan. This file is the Aikido track's deliverable, the
way `docs/results.md` is Distil's.
**Acceptance criteria:**
- [ ] First Phase 2 push produces a scan visible in the Aikido feed
- [ ] Every finding fixed, or one written line saying why not
- [ ] `docs/security.md` records each round with the commit SHA that closed it
- [ ] At least one fixed finding confirmed gone on a later scan
- [ ] Decision recorded on whether `test.jsonl` is committed: the App reads whatever is in the
      repo and there is no `--no-snippets` equivalent, so committing it uploads ~150 synthetic
      grooming messages to Aikido's cloud

**Verification:** `docs/security.md` names a finding and the SHA that fixed it
**Dependencies:** T2.2 · **Scope:** S · **Owner:** _Infra_
**Files:** `docs/security.md`

### ✅ Checkpoint B — end to end on the stub
- [ ] Telegram message → label → chDB → threshold → SMS on a phone → dashboard → spoken alert
- [ ] Works with **no model running at all**
- [ ] `pytest` green
- [ ] Aikido scan clean, or every finding triaged in writing

---

## Phase 3 — Put the real model in (Sat evening, 2 h)

### T3.1 Generate and train
**Description:** Smoke 128 rows and read them. Then 1,500 rows and train `Qwen3-0.6B` and
`Qwen3.5-0.8B` **concurrently**.
**Acceptance criteria:**
- [ ] 128-row smoke read by a human before the full generation (every first smoke in Distil's own prep was off)
- [ ] `--dry-run` priced first; a short-message run should be cents, not dollars
- [ ] Both sizes trained in parallel, not queued
- [ ] Tuned score beats base score on the held-out test split
- [ ] **Decision rule written before the scores are read**: ship 0.6B unless 0.8B beats it by
      more than the between-run noise. Deciding afterwards is how a coin flip gets reported as
      a finding.

**Verification:** platform job page shows base and tuned scores for both sizes
**Dependencies:** Checkpoint A · **Scope:** M · **Owner:** _Distil_

### T3.2 GGUF and serve
**Description:** `slm download` → `merge.py` → `convert_hf_to_gguf.py` → `llama-quantize Q8_0`
→ `llama-server :8080`. **Do this Saturday evening on the iteration-1 model**, not Sunday.
**Acceptance criteria:**
- [ ] `my-model.gguf` ≈600–800 MB
- [ ] `llama-server` answers `/v1/chat/completions` with a bare label
- [ ] Served with `labels.grammar()` as a GBNF constraint, so an off-list string or a stray
      Qwen3 thinking block **cannot** reach chDB. This is correctness, not polish: `classify()`
      maps anything unrecognised to `benign`, so without the grammar a model failure reads to
      a parent as "nothing to see here" — the worst possible default in a safety product.
- [ ] `llama-server` runs with `--jinja`, so the request's `chat_template_kwargs` reach the
      Qwen3 chat template (without it Qwen3 reasons before the label)
- [ ] Median latency <100 ms per message, **measured**, replacing T0.4's stock figure
- [ ] `scripts/serve.sh` starts it reproducibly

**Verification:** `curl` the endpoint; time 20 messages
**Dependencies:** T3.1, T0.4 · **Scope:** M (S if T0.4 went clean) · **Owner:** _Infra_
**Files:** `scripts/serve.sh`

### T3.3 Swap the stub for the real model
**Description:** Remove `ARTEMIS_STUB`; point `classify()` at `:8080`. System prompt loaded
from `job_description.json`, never retyped.
**Acceptance criteria:**
- [ ] `score_local.py` matches the platform score within noise
- [ ] Every request sends `chat_template_kwargs: {"enable_thinking": false}`, matching how the
      model was trained (`base.enable_thinking` defaults to false)
- [ ] The real client is the **only** production path — no runtime flag chooses the stub
- [ ] The stub survives as a **test fixture** under `tests/`, not deleted. Deleting it throws
      away every test that runs without a model and the only fallback if the server dies on
      stage; the thing worth removing is the production code path, not the code.
- [ ] No label string anywhere but `labels.py`; no prompt text anywhere but `job_description.json`

**Verification:** `.venv/bin/python vendor/distil-tools/score_local.py datasets/grooming-tactics`
**Dependencies:** T3.2, T2.3 · **Scope:** S · **Owner:** _Bot_

### T3.4 `docs/results.md` — the graded artifact
**Description:** Technical execution is 40% and is defined as *a working demo plus a measured
improvement over the base model on held-out examples*. This file is that measurement.
**Acceptance criteria:**
- [ ] Base student vs tuned student on the test split, both sizes
- [ ] The comparison stated as **paired** (same 150 rows, both models) with McNemar's test on
      the discordant pairs, not two independent intervals — the paired test is far more
      sensitive at n=150 and is the correct one here
- [ ] Chance accuracy stated as **1/7**, not 1/6 — a 7-way task has a lower floor, which makes
      the tuned score look better and is the honest baseline to quote
- [ ] Teacher score per round, and which round was kept
- [ ] Per-label error counts hand-counted from `predictions.jsonl` (`binary` gives no per-class breakdown)
- [ ] One iteration that worked and one that did not — Distil ask for both on stage
- [ ] Model size and measured per-message latency

**Verification:** a teammate reads it and can state the improvement in one sentence
**Dependencies:** T3.1 · **Scope:** S · **Owner:** _Distil_

### ✅ Checkpoint C — real model, measured
- [ ] Full pipeline runs on the tuned model
- [ ] `docs/results.md` shows tuned > base with a number
- [ ] Airplane-mode classification verified
- [ ] **Stop here if it is past 01:00.** Sleep beats iteration 3.

---

## Phase 4 — Demo (Sunday, finish by 14:30)

### T4.1 Iteration 2: one aimed top-up
**Description:** Error analysis → biggest failure mode → 300–700 rows aimed at it, as one
mutator value weighted up. **One change only.**
**Acceptance criteria:**
- [ ] The failure mode is one where the student is wrong and the teacher is right (otherwise more rows just repeat the teacher's mistakes — stop instead)
- [ ] Exactly one thing changed
- [ ] Score compared against iteration 1; **keep the better model, not the newer one**
- [ ] **Decision rule fixed in advance**: McNemar on the discordant pairs between iteration 1
      and iteration 2. Both run on the same 150 rows, so this is a paired comparison and
      "±5 overlaps, therefore hopeless" is the wrong test — a handful of flips in one direction
      is detectable. If the test does not separate them, say so in `results.md` and keep
      iteration 1; an honest null result is a reportable finding and Distil ask for one.
- [ ] **Hard cutoff 12:00 Sunday.** Not started by then → skipped, and `results.md` says why.
      A half-trained iteration 2 at 13:00 costs the dry runs, which are worth more.

**Verification:** results.md shows both iterations and which was kept
**Dependencies:** T3.4 · **Scope:** M · **Owner:** _Distil_

### T4.2 Base-vs-tuned pane
**Description:** Second `llama-server` on `:8081` with stock `Qwen3-0.6B` — **already running
from T0.4**, so this task is only the dashboard pane. Same message to both, side by side.
**Acceptance criteria:**
- [ ] Both panes answer live from one typed message
- [ ] At least 3 rehearsed messages where stock is visibly wrong and Artemis is right
- [ ] Those 3 messages come from T1.3's **held-out** rows, never from `train.jsonl`. Demoing
      on a training example is the one mistake an ML judge is certain to catch, and the 40%
      criterion is explicitly *held-out* examples.
- [ ] Pre-recorded screenshots of the same 3 comparisons, in case a server dies live

**Verification:** run the 3 messages; both panes respond
**Dependencies:** T3.3, T0.4 · **Scope:** S · **Owner:** _Dashboard_

### T4.3 The escalation ladder
**Description:** Pre-seed chDB with 2 days of history, then four live messages where the first
three do **not** alert and the fourth does. Includes one benign-but-scary message that must
not fire.

**The arithmetic has to be worked out and written down before the script is written**, because
the rule is *≥3 distinct tactics **or** ≥4 total flags* and it is easy to seed a history that
fires one message early. With the 7-label contract there are six non-benign labels feeding the
distinct-tactic count, so it trips marginally more easily than the plan originally assumed.

Seed exactly: **one** tactic flag already in the window, from **one** distinct tactic. Then
live messages 1 and 2 add two more distinct tactics (3 flags, 3 distinct → **would** fire) —
so instead seed **one** flag of a tactic that messages 1–3 then *repeat*, keeping distinct at 2
and total at 3 through message 3, and let message 4 introduce the third distinct tactic.
Whatever the final numbers, the acceptance criterion is that they are stated in the script's
header comment and the counter on screen matches them at every step.
**Acceptance criteria:**
- [ ] The intended flag/distinct count after each step is written in `seed_demo.py`'s header
      and matches the dashboard counter live
- [ ] `scripts/seed_demo.py` loads history idempotently, is re-runnable between takes, and
      **resets the T2.4 alert de-dup state** as well as the events
- [ ] Messages 1–3 raise the counter without alerting; message 4 alerts
- [ ] "dont tell anyone i bombed the maths test" → `benign`, visibly. Use a **held-out
      paraphrase**, not the `train.jsonl` seed row — that exact string is a training example
- [ ] Re-derived against `meetup`-first ordering: any mixed-tactic message in the ladder now
      labels `meetup`, so the sequence is recomputed, not relabelled
- [ ] Whole sequence under 60 s

**Verification:** run it end to end twice from a clean store
**Dependencies:** T3.3, T2.5 · **Scope:** S · **Owner:** _Dashboard_
**Files:** `scripts/seed_demo.py`

### T4.4 Demo network
**Description:** Phone hotspot as the only network; laptops join it; the SMS link opens the
dashboard on the phone over the LAN. Venue wifi is not trusted — client isolation commonly
blocks phone-to-laptop.
**Acceptance criteria:**
- [ ] SMS link opens the dashboard on the phone
- [ ] Verified on the hotspot, **not** on venue wifi
- [ ] `cloudflared` fallback installed and tested once
- [ ] Airplane-mode classification still works with the hotspot off

**Verification:** tap the link on the phone; it loads
**Dependencies:** T2.4, T2.5 · **Scope:** S · **Owner:** _Infra_

### T4.5 Aikido final scan
**Description:** Last scan on the real repo with all Phase 2/3 code in it; close the loop.
**Acceptance criteria:**
- [ ] Zero open secrets findings in the Aikido feed
- [ ] Every finding fixed or triaged in one written line
- [ ] `docs/security.md` shows ≥2 rounds, so the iteration is visible and not just a result
- [ ] Screenshot in `docs/`

**Verification:** Aikido dashboard shows no open high or critical issues
**Dependencies:** T2.7 · **Scope:** S · **Owner:** _Infra_

### T4.6 Two full dry runs
**Description:** The whole 5 minutes, start to finish, twice, on the demo hardware, with the
model already served. Distil's own guidance: have it served **before** going on stage.
**Acceptance criteria:**
- [ ] Two consecutive clean runs
- [ ] A named fallback for each beat that can fail live (no network, no SMS, no audio, no model)
- [ ] 5 minutes or under, timed
- [ ] Everyone knows who speaks when

**Verification:** stopwatch
**Dependencies:** T4.2, T4.3, T4.4 · **Scope:** M · **Owner:** _whole team_

### ✅ Checkpoint D — freeze (14:30 Sunday)
- [ ] Model served and left running
- [ ] **No commits after this point**
- [ ] Laptops charged, hotspot on, phone unlocked and visible
- [ ] `docs/results.md` open in a tab

---

## Suggested clock

| When | Who | What |
|---|---|---|
| Sat 16:00–16:30 | all | Phase 0: T0.1–T0.3 |
| Sat 16:00–17:00 | Infra / Bot / Alerts | **T0.4 stock GGUF dry run**, T0.5 Telegram + Vonage — both have lead time and neither needs the model |
| Sat 16:30–17:00 | Distil | **T1.1 `labels.py` first** — it is the contract and it unblocks Phase 2 |
| Sat 17:00–18:00 | Distil | T1.2–T1.5 → **Checkpoint A** |
| Sat 17:00–22:00 | Bot/Data/Dashboard/Alerts | Phase 2 in parallel, starting at T1.1 and **not** waiting for Checkpoint A → **Checkpoint B** |
| Sat 18:00 onward | Distil | T3.1 generate + train (long job, start before the break) |
| Sat 22:00–23:30 | Infra | T3.2 GGUF — **tonight, not tomorrow** |
| Sat 23:30–00:30 | Bot | T3.3, T3.4 → **Checkpoint C** |
| Sun 09:00–12:00 | Distil / Dashboard | T4.1 (**abandon at 12:00**), T4.2, T4.3 |
| Sun 12:00–13:30 | Infra / all | T4.4, T4.5 |
| Sun 13:30–14:30 | all | T4.6 dry runs → **Checkpoint D** |
| Sun ~15:30 | all | demo |

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| Teacher refuses to generate tactic variations | **High** — silently degrades data at hour 18 | Labels are non-explicit behavioural tactics only; generation prompt says so explicitly; T3.1 asks what the generator refused |
| GGUF pipeline fails first time | **High** — no offline demo | Run it Saturday evening while Distil staff are on site (T3.2) |
| Venue wifi blocks phone→laptop | **High** — kills the SMS-to-dashboard beat | Phone hotspot (T4.4), `cloudflared` as fallback |
| Telegram flags the test account for automation | Med — demo message source dies | Burner accounts only, never a real one; make a spare pair; pre-pull demo history so a live block is survivable |
| `.session` committed to the public repo | **High** — full account takeover | Gitignored in advance; T4.5 secrets scan with full git history |
| Synthetic groomers are cartoonishly blatant | Med — model fails on subtle cases | Anti-leakage validator clause; generation prompt demands subtle-and-passing; register mutator crosses all labels |
| Single-message demo looks like a regex | Med — undersells the whole architecture | Escalation ladder (T4.3) + the benign-but-scary negative |
| Python 3.9 breaks merge/convert | Med | uv + 3.12 in T0.2, before anything depends on it |
| Prompt changed after the freeze | **High** — voids every score | Tag `prompt-freeze`; it is a restart, not an iteration |
| Two models chase (0.6B + 0.8B) eats credits | Low | Train concurrently once, keep the winner, don't iterate both |
| test.jsonl in a public repo | Med — ~150 synthetic grooming messages, scrapeable, and the Aikido App uploads whatever is committed | Decide at T1.3 whether it ships or is gitignored |
| Off-list or thinking-block output reaches chDB | **High** — `classify()` maps it to `benign`, so a model failure shows a parent "all clear" | GBNF grammar from `labels.grammar()` in T3.2; an unparseable response records `unscored`, never `benign` |
| Demo message turns out to be a training row | **High** — the one mistake an ML judge will catch, against a criterion that says *held-out* | T1.3 reserves held-out rows; T4.2 and T4.3 draw only from those |
| `labels.py` and `job_description.json` drift apart | **High** — silently wrong labels with no error | T1.1 transcribes from the JSON and nothing else; `BRIEF.md`'s six-row table under a seven-label heading is already an instance of this and is fixed first |
| Vonage trial only sends to pre-verified numbers | Med — the SMS beat fails at 22:00 with nothing to do about it | T0.5 tonight, so the constraint is known while there is still time to change the beat |
| Aikido finds nothing worth reporting | Med — no iteration to show for the track | Scan early (T2.7, first Phase 2 push) so there is time for a second round; document a clean scan honestly rather than inventing a finding |

## Cut order — when the clock wins

Decided now, in the cold, so nobody negotiates scope at 02:00. Cut strictly top-down.

1. **T2.6 from the demo script** — not from the repo. `voice.py` already exists; the cost is
   stage seconds, not code, so the cut is "don't show it", and it stays available if time
   reappears.
2. **The 0.8B model.** Train it if credits allow, but drop it from `results.md` rather than
   spend Sunday morning comparing two models that likely differ by noise.
3. **T4.1 iteration 2.** Hard cutoff is already 12:00. A documented null result costs nothing;
   a half-finished iteration costs the dry runs.
4. **The live T4.2 pane** → pre-recorded screenshots. The measured base-vs-tuned table in
   `results.md` is what the 40% is graded on; the live pane is how it is shown.

Never cut: `docs/results.md`, the escalation ladder, and two dry runs. Those are the grade.

## Open questions

1. **Team names and track owners.** Owners above are roles, not people. Blocking Phase 0.
2. **Demo slot confirmed as 15:30 Sunday?** The whole clock is backward-chained from it.
3. **Licence** — README says TBD; needed before submission.
4. ~~Is Local Scanning gated?~~ **Answered: yes.** The Local Scanner setup page is unavailable
   on our tier, so there is no CLI, no arbitrary-path scanning and no `--no-snippets`. We use
   the GitHub App: push-triggered, dashboard-reported, repo-scoped.
5. **`test.jsonl` in the public repo — ship or gitignore?** Decide at T1.3.
6. **Tavily — deferred, not dropped.** Three separate uses with three different deadlines:
   - **Label definitions (T1.1).** Realistically closed once T1.2 writes the dataset files —
     `labels.py` is the contract the model, chDB schema, dashboard and alert text all read.
   - **`task_description` + generation instructions.** Open until the **freeze at T1.5**. This
     is the one that still has value, and the freeze is its hard deadline.
   - **Parent guidance corpus for the dashboard** (build-time fetch cached to local JSON, never
     a live call). No deadline at all — Phase 4 or after the hackathon.
   It is never a source of training rows and never a scorer. It shapes the brief; the brief
   shapes both splits.
