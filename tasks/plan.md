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
       └── T2.3 Telegram bot
```

Critical path is `T0 → T1.2 → T1.3 → T1.4 → T1.5 → T3.1 → T3.2 → T3.4`. Everything in
Phase 2 runs beside it. **Nobody waits on the model.**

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

---

## Phase 1 — The contract and the critical path (90 min)

### T1.1 `labels.py` — freeze the label names
**Description:** Six labels (`secrecy`, `platform_migration`, `personal_info`,
`boundary_testing`, `gift_offer`, `benign`), their priority order for tie-breaks, and the
parent-facing phrasing for each.
**Acceptance criteria:**
- [ ] `LABELS` has exactly 6 entries; `TACTICS` has 5
- [ ] `PHRASING` has one plain-English line per tactic, written for a parent
- [ ] No module outside `labels.py` contains a hard-coded label string

**Verification:** `grep -rn "secrecy\|gift_offer" --include=*.py . | grep -v labels.py` returns nothing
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
**Description:** CLI make-rows protocol into the **test** split, 100–150 rows. Not hand-written.
**Acceptance criteria:**
- [ ] 100–150 rows in the test split
- [ ] No seed row appears in it
- [ ] All six labels present; hard negatives (child hiding something from a parent) present

**Verification:** count rows; `sort | uniq -c` the assistant values
**Dependencies:** T1.2 · **Scope:** S · **Owner:** _Distil_

### T1.4 ⛔ GATE: team reads 20 test rows
**Description:** Four people read 20 rows aloud and fix anything that does not sound like a
real gaming-clan chat. The teacher is scored on these rows, so this review is what makes the
score mean anything.
**Acceptance criteria:**
- [ ] 20 rows read by ≥2 people
- [ ] Every disputed label resolved and the resolution written into `task_description`
- [ ] No row contains sexual content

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
**Description:** `events` and `contacts` tables; the 3-day window query that fires on
≥3 distinct tactics or ≥4 total flags. Runs on every insert.
**Acceptance criteria:**
- [ ] Message text appears in **no** table, in no column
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
scheduler polls that inbox every 2 s, classifies, and records. The adapter is the only
Telegram-specific code: swapping platform means one new adapter and nothing else.
**Acceptance criteria:**
- [ ] Adapter sees messages from **both** sides without appearing in the group at all
- [ ] Scheduler reads the local inbox, not Telegram — proven by feeding the inbox directly
      with Telegram disconnected
- [ ] Each message → `classify()` → `record()`; text held in memory and the inbox only, never
      written to the chDB events table
- [ ] Survives `llama-server` being down: records `unscored`, does not crash, dashboard banner
- [ ] `telethon==1.45.0` pinned (upstream repo archived Feb 2026; v2 alpha has a different API)
- [ ] `.session` and `api_id`/`api_hash` gitignored — a session file is a **full-account**
      credential, strictly worse to leak than a bot token

**Verification:** send 5 messages in a test chat; `SELECT count() FROM artemis.events` = 5; then
`git status` clean of any `.session`
**Dependencies:** T2.1, T2.2 · **Scope:** M · **Owner:** _Bot_
**Files:** `adapters/telegram.py`, `artemis/scheduler.py`

### T2.4 Vonage SMS on threshold
**Description:** Threshold crossed → one SMS carrying tactic names, counts and the dashboard
link. Never the transcript. De-duplicated so one contact alerts once per window.
**Acceptance criteria:**
- [ ] A real SMS arrives on a real phone
- [ ] Body contains no message text — only `PHRASING` strings, a count and a URL
- [ ] Crossing the threshold twice in one window sends one SMS, not two
- [ ] Credentials read from env; nothing secret in the repo

**Verification:** read the SMS on the phone; `grep -rn "VONAGE_API" --include=*.py .` shows only `os.environ`
**Dependencies:** T2.2 · **Scope:** S · **Owner:** _Alerts_

### T2.5 Parent dashboard
**Description:** One page: per-contact tactic counters, the window, the firing query, and a
greyed "message text — never stored" panel. Polls at 500 ms. Mobile-legible, because it opens
from the SMS on a phone.
**Acceptance criteria:**
- [ ] Counters update within 1 s of a message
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

**Verification:** platform job page shows base and tuned scores for both sizes
**Dependencies:** Checkpoint A · **Scope:** M · **Owner:** _Distil_

### T3.2 GGUF and serve
**Description:** `slm download` → `merge.py` → `convert_hf_to_gguf.py` → `llama-quantize Q8_0`
→ `llama-server :8080`. **Do this Saturday evening on the iteration-1 model**, not Sunday.
**Acceptance criteria:**
- [ ] `my-model.gguf` ≈600–800 MB
- [ ] `llama-server` answers `/v1/chat/completions` with a bare label
- [ ] Median latency <100 ms per message
- [ ] `scripts/serve.sh` starts it reproducibly

**Verification:** `curl` the endpoint; time 20 messages
**Dependencies:** T3.1, T0.2 · **Scope:** M · **Owner:** _Infra_
**Files:** `scripts/serve.sh`

### T3.3 Swap the stub for the real model
**Description:** Remove `ARTEMIS_STUB`; point `classify()` at `:8080`. System prompt loaded
from `job_description.json`, never retyped.
**Acceptance criteria:**
- [ ] `score_local.py` matches the platform score within noise
- [ ] The stub keyword rules are **deleted**, not left behind a flag
- [ ] No label string anywhere but `labels.py`; no prompt text anywhere but `job_description.json`

**Verification:** `.venv/bin/python vendor/distil-tools/score_local.py datasets/grooming-tactics`
**Dependencies:** T3.2, T2.3 · **Scope:** S · **Owner:** _Bot_

### T3.4 `docs/results.md` — the graded artifact
**Description:** Technical execution is 40% and is defined as *a working demo plus a measured
improvement over the base model on held-out examples*. This file is that measurement.
**Acceptance criteria:**
- [ ] Base student vs tuned student on the test split, both sizes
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

**Verification:** results.md shows both iterations and which was kept
**Dependencies:** T3.4 · **Scope:** M · **Owner:** _Distil_

### T4.2 Base-vs-tuned pane
**Description:** Second `llama-server` on `:8081` with stock `Qwen3-0.6B`. Same message to
both, two panes on the dashboard.
**Acceptance criteria:**
- [ ] Both panes answer live from one typed message
- [ ] At least 3 rehearsed messages where stock is visibly wrong and Artemis is right

**Verification:** run the 3 messages; both panes respond
**Dependencies:** T3.3 · **Scope:** S · **Owner:** _Dashboard_

### T4.3 The escalation ladder
**Description:** Pre-seed chDB with 2 days of history, then four live messages where the
first three do **not** alert and the fourth does. Includes one benign-but-scary message that
must not fire.
**Acceptance criteria:**
- [ ] `scripts/seed_demo.py` loads history idempotently and is re-runnable between takes
- [ ] Messages 1–3 raise the counter without alerting; message 4 alerts
- [ ] "dont tell anyone i bombed the maths test" → `benign`, visibly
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
| Sat 16:00–16:30 | all | Phase 0 |
| Sat 16:30–18:00 | Distil | T1.1–T1.5 → **Checkpoint A** |
| Sat 18:00–22:00 | Bot/Data/Dashboard/Alerts | Phase 2 in parallel → **Checkpoint B** |
| Sat 18:00 onward | Distil | T3.1 generate + train (long job, start before the break) |
| Sat 22:00–23:30 | Infra | T3.2 GGUF — **tonight, not tomorrow** |
| Sat 23:30–00:30 | Bot | T3.3, T3.4 → **Checkpoint C** |
| Sun 09:00–12:00 | Distil / Dashboard | T4.1, T4.2, T4.3 |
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
| Aikido finds nothing worth reporting | Med — no iteration to show for the track | Scan early (T2.7, first Phase 2 push) so there is time for a second round; document a clean scan honestly rather than inventing a finding |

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
