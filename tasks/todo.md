# Artemis — task list

Full detail, acceptance criteria and verification per task: `tasks/plan.md`.
Owners are roles until the team is named. **Blocking items are marked ⛔.**

## Phase 0 — Unblock · 30 min · all hands
- [ ] **T0.1** distil-cli installed, `distil auth` done, skill installed, $150 Slack credit claimed — `distil billing balance` ~ $200
- [ ] **T0.2** `uv venv --python 3.12`; `brew install llama.cpp`; ≥15 GB free — all three verify commands pass — _venv done; llama.cpp installed on the Mac 29 Nov; open: only 2.7 GB free there_
- [ ] **T0.3** Team pushed to `sneharao/artemis`; Aikido **GitHub App** connected (Local Scanner is tier-gated); `artemis` shows a completed scan in the Aikido feed — _both teammates are pushing; open: nobody has checked the Aikido feed yet_
- [ ] **T0.4** GGUF dry run on **stock** Qwen3-0.6B: convert → `Q8_0` → `llama-server` on :8081, no thinking tags, size and latency measured — _not started; needs T0.2_
- [ ] **T0.5** Lead-time accounts: two Telegram burners in one test group + `api_id`/`api_hash` in `.env`; one real test SMS from the Vonage trial, restrictions and watermark written down — _Vonage test SMS received on the parent phone; Telegram `api_id`/`api_hash` in `.env` and first login done; open: watermark/trial restrictions not written down, burner group not confirmed_

## Phase 1 — Contract + critical path · 90 min · Distil owner
- [x] **T1.1** `artemis/labels.py` — 7 labels (meetup first), tie-break order, parent phrasing incl. meetup. *No label string outside this file.*
- [x] **T1.2** `config.yaml` + `job_description.json` + 3 seed rows. `task: question-answering`, 2 mutators, validator clauses
- [ ] **T1.3** Generate 100–150 **test** rows via the CLI make-rows protocol (not hand-written)
- [ ] ⛔ **T1.4 GATE** — team reads 20 test rows aloud; disputes resolved into `task_description`
- [x] **T1.5** Teacher rounds 1–3, two runs per round; then **freeze `task_description`** and tag `prompt-freeze`

### ✅ Checkpoint A — prompt frozen
- [ ] Tag pushed · label names announced to Phase 2 owners · teacher ≥0.75 · reviewed before spending on 1,500 rows

## Phase 2 — End to end on a stub · 3–4 h · runs beside Phase 1 and 3
- [x] **T2.1** Stub classifier behind `ARTEMIS_STUB=1` — unblocks every task below, no model needed
- [ ] **T2.2** chDB `events` + `contacts`; 3-day window query (≥3 distinct tactics **or** ≥4 flags). *No message text in any column.* — _code + tests merged; saved contacts 3 distinct / 4 flags, unsaved 2 / 3 (starting values, revisit after first runs); open: Telegram adapter must pass `known`_
- [x] **T2.3** Telegram **MTProto adapter** (telethon==1.45.0, child's own test account, no bot in the group) → local inbox → 2 s scheduler; survives the model being down; `.session` gitignored — _replay + `adapters/telegram.py` + scheduler merged, `python -m artemis.app --telegram`; live Telegram messages scored by the real model on the Mac, 29 Nov_
- [ ] **T2.4** Vonage SMS on threshold — real SMS, no transcript in the body, de-duplicated per window — _code + tests merged; a real test SMS arrived on the parent phone; open: one real threshold SMS from a live run_
- [x] **T2.5** Dashboard — counters, the firing query on screen, "never stored" panel, offline banner, phone-legible — _page + `/state` + `python -m artemis.app --replay` merged, checked at 390 px; watched live over Telegram on 29 Nov; the query panel was removed on purpose; open: check with llama-server killed_
- [x] **T2.6** ~~Gradium Phonon 31M spoken alert~~ — _scope changed: Gradium speech-to-text for Telegram voice notes (`artemis/transcribe.py`), optional, off without a key_
- [ ] **T2.7** First Phase 2 push triggers the baseline scan; `docs/security.md` = finding → fix → SHA → clean re-scan. Decide `test.jsonl` commit question here

### ✅ Checkpoint B — end to end, no model
- [ ] Telegram → label → chDB → SMS on a phone → dashboard → voice, with nothing trained · pytest green · Aikido triaged

## Phase 3 — Real model · 2 h · **Saturday evening, not Sunday**
- [x] **T3.1** 128-row smoke read by a human → `--dry-run` price → 1,500 rows → train 0.6B **and** 0.8B concurrently
- [x] **T3.2** `slm download` → `merge.py` → `convert_hf_to_gguf.py` → `llama-quantize Q8_0` → served on :8090 (8080 is taken on Matias's laptop) — _built on Windows (`tools/build_gguf.ps1`) and by hand on the Mac, 29 Nov_
- [x] **T3.3** Delete the stub; point `classify()` at :8080; `score_local.py` matches the platform score — _real client in dd6613a, `ARTEMIS_MODEL_URL`; the stub stays for tests only behind `ARTEMIS_STUB=1`_
- [x] **T3.4** `docs/results.md` — base vs tuned both sizes, teacher per round, hand-counted per-label errors, size + latency

### ✅ Checkpoint C — measured
- [ ] tuned > base with a number · airplane-mode verified · **stop if past 01:00, sleep beats iteration 3**

## Phase 4 — Demo · Sunday, done by 14:30
- [x] **T4.1** One aimed top-up at the biggest failure mode. One change only. Keep the better model, not the newer one — _iteration 2: no clear gain on hard messages, see `docs/results.md`_
- [ ] **T4.2** Stock Qwen3-0.6B on :8081; base-vs-Artemis panes; 3 rehearsed messages where stock is wrong
- [ ] **T4.3** `scripts/seed_demo.py` — 2 days of history; messages 1–3 don't alert, 4 does; the maths-test negative stays benign — _script + tests merged, ladder for saved and unsaved contacts, two clean replay takes = one SMS each; open: re-check with the real model (T3.3) and over Telegram_
- [ ] **T4.4** Phone hotspot; SMS link opens the dashboard on the phone; `cloudflared` fallback tested
- [ ] **T4.5** Aikido final scan: no open high/critical in the feed; ≥2 rounds in `docs/security.md`; screenshot
- [ ] **T4.6** Two full timed dry runs on demo hardware, model already served, fallback named per beat

### ✅ Checkpoint D — freeze 14:30
- [ ] Model served and left running · **no commits after this** · laptops charged, hotspot up, phone unlocked · results.md open

## Blocked on answers
- [ ] Team names → owners for every task above
- [ ] Demo slot confirmed 15:30 Sunday? The whole clock hangs off it
- [ ] Repo licence (README says TBD)
- [ ] `test.jsonl` in the public repo: ship or gitignore? Decide at T1.3

## Backlog — after the hackathon
- [ ] Per-contact history from stored labels: first seen, tactics used and in what order, flags per day. Show on the dashboard first, without changing when alerts fire
- [ ] Slower second rule over that history, e.g. 4 distinct tactics in 30 days, to catch a patient groomer who never trips the 3-day window
- [ ] Flag-to-message ratio (benign rows are already stored): measure it on real runs before using it in any rule
- [ ] Revisit the starting thresholds (saved 3 distinct / 4 flags, unsaved 2 / 3) after the first runs
