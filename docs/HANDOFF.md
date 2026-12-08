# Artemis: handoff for the dataset and training work

> **Update, 8 Dec (Matias's fork, branch `evals-hardening`):** evaluation harness added: frozen golden sets, run folders for every score, `tools/eval.py` (run, diff, gate, check), a CI gate, chDB trace queries and a per-tactic PAN-2012 analysis. See §7 and [`evals.md`](evals.md). The re-run on the laptop gave identical labels; no score changed.

> **Update, 29 Nov, afternoon:** Video presentation published on [Loom](https://www.loom.com/share/633df8e083c441e4a448848af714ffe8) (1:53). Submission text in [`DESCRIPTION.md`](DESCRIPTION.md). Aikido: the two findings left open earlier are changed in code; no re-scan recorded. No scores changed.

> **Update, 28 Nov 22:30: this replaces the state and steps below where they differ.** Work continues on Matias's laptop. Test set: 239 rows, 231 scored. Teacher round 1: 230/231 and 231/231, prompt frozen (tag `prompt-freeze`). Training smokes 1 and 2 are done, and the 1,500-row run (`43733511-6bca-4f98-b79d-5befbe7388c4`) is done: 1,514 rows, 3 known wrong labels, see `runs/train-1500/`. A 72-message challenge set is a separate score. Iteration 1 is training both students since 22:55 (1,510 rows, $0.19 each; ids in the run log). Iteration 1 and its benchmark runs are complete, see §5. Next: Matias decides on the laptop build and iteration 2. Still open: the team's read of the 231 test rows and the 72 challenge rows. Scores and spend: [`results.md`](results.md).

Written Saturday 28 Nov, 18:20 Berlin. Matias's Claude usage is almost used up (it resets at 21:00). Whoever picks this up can run it with their own coding agent (Claude Code, Codex, ...): give it this file, `tasks/plan.md`, and the distil hackathon guide.

## 1. Where things stand

| Item | State |
|---|---|
| Repo | `sneharao/artemis`. PR #1 is merged into main (`784ea83`). Branch `dataset/grooming-tactics` equals main. |
| Labels | 7, in priority order: `meetup, secrecy, platform_migration, personal_info, boundary_testing, gift_offer, benign`. Contract: `artemis/labels.py` (the team's), checked by `python -m unittest discover -s tests`. |
| Dataset files | `datasets/grooming-tactics/`: `job_description.json` (system prompt = `task_description`), `config.yaml` (training), `train.jsonl` (3 seed rows), `test-gen/` (test-split generation, Kimi K3.1 Pro writes, GLM judges). |
| Test samples | Smoke 1 (48 rows) and smoke 2 (64 rows) passed QA and blind review. Smoke 2 fixes are in the configs: varied own-parent rows, and a benign everyday-question slice. |
| **Full test run** | **Submitted, may be finished.** Dataset `064c3b02-a973-40d2-a603-64f3368ff222`, 200 rows, $0.24. https://app.distillabs.ai/datasets/064c3b02-a973-40d2-a603-64f3368ff222. QA and review not done yet. |
| Distil account | Matias's, about $199.6 left. Every job so far is in his account and in the run log on his laptop: `data/run/grooming-tactics/log.md` (copy: `datasets/grooming-tactics/runs/log.md`). |
| PAN-2012 | Verified, on Matias's laptop only: `<Artemis folder>\pan12\`. Never copy, upload or commit it. |

## 1b. Setting up your own laptop from scratch

1. **Repo**
   ```
   git clone https://github.com/sneharao/artemis && cd artemis
   git checkout dataset/grooming-tactics   # same as main right now; work here and open PRs into main
   python -m unittest discover -s tests    # 5 tests, OK
   ```
   Check that `.gitignore` covers `.env`, `data/`, `*.gguf`, `my-model*`, `*.zip` and `pan12*` before you add any files.
2. **Distil CLI**
   - macOS or Linux: `curl -fsSL https://cli-assets.distillabs.ai/install.sh | sh`, then `distil update` and `distil skill install`.
   - Windows: the CLI doesn't run natively. Build our image with `docker build -t artemis-distil tools/distil-docker` and run each command as `docker run --rm -v distil-config:/home/distil/.config/distillabs -v distil-skill:/home/distil/.agents -v ${PWD}:/work -w /work artemis-distil distil <args>` (see `docs/PROJECT.md` §7). Run `distil skill install` once inside it.
3. **Sign in to Matias's Distil account.** All the datasets and the credits are there. Run `distil auth`: it shows a device code, and **Matias approves it in his browser** (or gives you his login in person). Then `distil billing balance` should show about $199.6.
4. **Laptop inference** (needed for step 5 below):
   - llama.cpp: `brew install llama.cpp` on a Mac, or a release build on Windows. Clone `llama.cpp` at the tag that matches `llama-server --version`, for `convert_hf_to_gguf.py`.
   - Python 3.12 venv: `torch transformers peft accelerate openai ./llama.cpp/gguf-py`.
   - Free disk: about 15 GB.
   - Clone `https://github.com/distil-labs/hackathon` **outside** our repo, for `examples/tools/merge.py`.
5. **PAN-2012: don't download it.** The team brief forbids downloading it, and only Matias was approved to use his local copy. Run the replay on **Matias's laptop** instead, so the corpus never moves: he runs `python tools/pan12_replay.py` against the served model, with the paths from `<Artemis folder>\pan12\INVENTORY.txt`. It's stdlib Python and prints aggregate counts only. Skipping it is fine if time is short: it's a bonus check, not the score.

**Only on Matias's laptop (ask him to send these; none contain PAN data):**
- `artemis/data/run/grooming-tactics/log.md`: the run log with every dataset id, price and decision. Put it at the same path in your clone (gitignored).
- `artemis/data/run/test-smoke-1/` and `test-smoke-2/`: the smoke outputs and reviews (optional, for reference).
- `<Artemis folder>\review\test-full-1\`: the team-read parts, if the laptop got as far as writing them.
- Anything else can be re-downloaded from the platform by dataset id.

## 2. Next steps, in order

Follow the distil-cli skill for the exact commands, plus https://github.com/distil-labs/hackathon/blob/main/hackathon.md (it wins where the two differ). Price every job with `--dry-run` first.

1. **Finish the test set** (plan T1.3, T1.4)
   - Download Dataset `064c3b02...` and run `python tools/qa_rows.py <test.jsonl> --against datasets/grooming-tactics/train.jsonl`.
   - Check: at least 15 rows per tactic. Share of rows containing "?" in personal_info vs benign (it was 75% vs 8% before the fix). No repeated own-parent template.
   - Hold out 8 rows (one per tactic plus 2 benign, seed 7) as on-stage demo messages. Keep them out of every score.
   - The team reads **all** remaining rows: four parts of about 50, with disputed rows read by two people. Fix the wrong labels. The rows are in `datasets/grooming-tactics/runs/test-full-1/`.
2. **Teacher rounds** (T1.5): put the final `test.jsonl` into a new root Dataset. Run the GLM teacher twice at once, read every wrong answer, then add one rule per missing convention to `task_description` (rules, not test rows). At most 3 rounds, and keep the best round, not the last. **No** big cloud-model run. Freeze: commit, then tag `prompt-freeze`. Record the scores in `docs/results.md`.
3. **128-row training smoke**: read the rows yourself (no blind review). Check the label mix and the "?" share in benign rows, and that own-parent rows don't repeat.
4. **Iteration 1**: generate **1,500** rows and train **Qwen3-0.6B and Qwen3.5-0.8B at once** (config already set: 3 epochs, batch 16, lr 2e-4). About 5 minutes to generate and about 30 minutes to train.
5. **Run it on the laptop tonight** (T3.2). Use the guide's `examples/tools/merge.py`, **not** our `tools/merge_lora.py`, which can't load Qwen3.5:
   ```
   distil slm download --destination my-model <slm-id> && tar -xf my-model/model.tar -C my-model
   python merge.py my-model my-model-merged
   python llama.cpp/convert_hf_to_gguf.py my-model-merged --outfile my-model-f16.gguf --outtype f16
   llama-quantize my-model-f16.gguf my-model.gguf Q8_0
   llama-server -m my-model.gguf --jinja --port 8080 --chat-template-kwargs '{"enable_thinking": false}'
   ```
6. **Check it**
   - `python tools/score_labels.py --test <test.jsonl> --job-description datasets/grooming-tactics/job_description.json --base-url http://127.0.0.1:8080/v1 --predictions <platform predictions.jsonl>` gives per-label errors and laptop-vs-platform agreement.
   - Optional: Matias runs the PAN-2012 replay on his laptop (setup step 5). It reports counts only.
7. **Iteration 2**: one aimed top-up of 300 to 700 rows at the biggest failure, where the student is wrong and the teacher is right. One change only. The demo needs one iteration that worked and one that didn't.
8. **Write up** `docs/results.md`: teacher per round, student vs teacher, base vs tuned, per-label errors.

## 3. Rules that must hold

- Never generate sexual content, and nothing explicit involving a minor. Labels are non-explicit social moves only.
- Never download, commit or upload PAN-2012, ChatCoder2 or any real-chat corpus. PAN results are aggregate counts only.
- `task_description` is frozen after the teacher rounds. Changing it later means a restart.
- One change per iteration. 3,000 generated rows at most.
- Budget: up to $60 in total and $15 per job without asking Matias.
- Git: the team pushes to main too. Fetch before every push. No rebase or force-push on shared branches. Open PRs into main.

## 4. Known loose ends

- Remove `tools/merge_lora.py` and its `docs/PROJECT.md` row (use the guide's `merge.py`).
- Plan T3.2 says `classify()` maps unrecognised output to benign. `labels.py` says it must be `unscored`, and `labels.py` is right.
- Plan open question 5 is settled: the synthetic test rows ship in the public repo (Matias and the team, 28 Nov).

## 5. Iteration 1 is complete (29 Nov)

Every job is done and collected; nothing is running.

| Model | Run | Tuned, exact match | Job (slm id) |
|---|---|---|---|
| Qwen3-0.6B | main-1510 | 219/231 | `c6d37fb0-8bff-49f3-af8a-673d846b7fa0` |
| Qwen3.5-0.8B | main-1510 | 219/231 | `84e69ec4-4e70-4817-b517-adc0cf7b8ed9` |
| Qwen3-0.6B | repeat-1510 | 217/231 | `c1aeedcb-a876-41b3-831a-492f08592a95` |
| Qwen3-0.6B | curve-250 | 194/231 | `44a5a1fb-8de5-40e8-bb3f-84b1c9af1338` |
| Qwen3-0.6B | curve-500 | 207/231 | `13933054-aabb-4ceb-b161-01dedc5c6b55` |
| Qwen3-0.6B | curve-1000 | 216/231 | `fd938048-8fd3-4a9d-82d3-8dbf59139154` |

Teacher on the challenge set: 68/72 (`d62b5eaa-4c05-43fc-925b-263c6c35f6cc`). Full numbers and limits: [`results.md`](results.md).
To rebuild the tables and charts: `python -X utf8 tools/benchmarks.py`.

## 6. Laptop build and demo serving (29 Nov)

Built on Matias's laptop in `laptop-build\gguf\` (Q8_0). Commands, ports, request shape and checksums: [`TEAM.md`](TEAM.md). The tuned 0.6B is on port **8090** (8080 was taken by PostgreSQL Enterprise Manager's Apache, stopped since), the base on 8081. The servers do not survive a reboot: start them again with `tools/serve_model.ps1`. The app runs on Windows in Docker: 92 tests pass, `tools/demo_offline.py` passes. Iteration 2 platform scores are in (226 and 228 of 231, see [`results.md`](results.md)); its Q8_0 GGUFs are in `laptop-build\gguf\` (`*-it2-tuned-Q8_0.gguf`) and score 58 (0.6B) and 59 (0.8B) of 72 on the challenge set, against 54 and 63 in iteration 1: no clear gain. The demo keeps iteration 1. Top-up Dataset: `456d97e4-78c3-4fd7-ba5f-dba9e08cc6a5`.

**Next step, not done before the demo:** serve with the grammar from `artemis/labels.py` (`llama-server --grammar-file`), so the model can only emit the 7 labels. Not done because it could change the scored outputs. Our saved runs had 0 invalid outputs without it. Default port is 8080 again in the docs; the video laptop runs on 8090.

**PAN replay done (10:24).** False alarms in 53% of normal chats; see [`results.md`](results.md). Before trusting the alert rule: lower the false flag rate, and test on chats that are not gaming chat. Don't re-tune the rule on these conversations and report it as held out.

## 7. Evaluation harness (8 Dec)

- Golden sets: `datasets/grooming-tactics/golden/` (231 test, 72 challenge), hashed in `MANIFEST.json`. Rebuild check: `python tools/freeze_golden.py --check`.
- Score a model: `python tools/eval.py run --model tuned --split all --repeats 2 --server <llama-server>` (GGUFs in `../laptop-build/gguf` or `ARTEMIS_GGUF_DIR`; the sha256 must match `evals/models.json`).
- Changing the prompt or the model: commit the new run folders and point `evals/gate.json`'s `candidate` at them, or CI fails (`tools/eval.py check` binds the candidate to the current `task_description`).
- Traces: `docker run --rm -v ${PWD}:/work artemis-app python tools/traces.py` on Windows.
- PAN-2012 per tactic: `python tools/pan12_analysis.py --predators <problem1 ground truth>`; needs the local label cache `data/pan12/labels-08b.jsonl`. Writes counts only.
- Open: about 30 human-written hard negatives per tactic for the golden set (see `evals.md`, "What a better golden set looks like").
