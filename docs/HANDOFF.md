# Artemis: handoff for the dataset and training work

> **Update, 28 Nov 22:30: this replaces the state and steps below where they differ.** Work continues on Matias's laptop. Test set: 239 rows, 231 scored. Teacher round 1: 230/231 and 231/231, prompt frozen (tag `prompt-freeze`). Training smokes 1 and 2 are done, and the 1,500-row run (`43733511-6bca-4f98-b79d-5befbe7388c4`) is done: 1,514 rows, 3 known wrong labels, see `runs/train-1500/`. A 72-message challenge set is a separate score. Iteration 1 is training both students since 22:55 (1,510 rows, $0.19 each; ids in the run log). Qwen3.5-0.8B is done: base 100/231, tuned 219/231. The others and four benchmark trainings were still running at 23:30. To add them: run data/run/watch_iter1.ps1 and watch_bench.ps1 (Docker must be up), then `python tools/collect_iter1.py`, then pull, commit, push. Next: Matias decides on the laptop build and iteration 2. Still open: the team's read of the 231 test rows and the 72 challenge rows. Scores and spend: [`results.md`](results.md).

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
   - Windows: the CLI doesn't run natively. Build our image with `docker build -t artemis-distil tools/distil-docker` and run each command as `docker run --rm -v distil-config:/root/.config/distillabs -v distil-skill:/root/.agents -v ${PWD}:/work -w /work artemis-distil distil <args>` (see `docs/PROJECT.md` §7). Run `distil skill install` once inside it.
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

## 5. Finish iteration 1 without Claude (28 Nov, 23:40)

All jobs run on distil, whatever happens to the laptop. Still running at 23:30 (Qwen3.5-0.8B and the challenge teacher are done):

| Folder name | Job (slm id) |
|---|---|
| `Qwen3-0.6B` | `c6d37fb0-8bff-49f3-af8a-673d846b7fa0` |
| `repeat` | `c1aeedcb-a876-41b3-831a-492f08592a95` |
| `n250` | `44a5a1fb-8de5-40e8-bb3f-84b1c9af1338` |
| `n500` | `13933054-aabb-4ceb-b161-01dedc5c6b55` |
| `n1000` | `fd938048-8fd3-4a9d-82d3-8dbf59139154` |

On Matias's laptop, with Docker running, in Git Bash from the repo root. For each job, with its own NAME and ID:

```
NAME=n250; ID=44a5a1fb-8de5-40e8-bb3f-84b1c9af1338
export MSYS_NO_PATHCONV=1
D="docker run --rm -v distil-config:/root/.config/distillabs -v $(pwd -W):/work -w /work artemis-distil"
$D distil slm status $ID                      # continue when it says JOB_SUCCESS
mkdir -p data/run/iter1/$NAME
$D distil slm metrics --output json $ID > data/run/iter1/$NAME/metrics.json
$D distil slm download-predictions --file-name data/run/iter1/$NAME/predictions.jsonl $ID
```

Then, once: `python -X utf8 tools/collect_iter1.py` (safe to repeat), check `docs/results.md`, and

```
git pull --ff-only origin dataset/grooming-tactics && git pull --no-rebase origin main
git add docs datasets && git commit -m "benchmarks: iteration 1 results" && git push origin dataset/grooming-tactics
gh pr create --base main --head dataset/grooming-tactics --title "Iteration 1 results and benchmarks"   # if none is open
```
