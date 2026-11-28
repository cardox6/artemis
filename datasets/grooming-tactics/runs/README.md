# Runs

All rows are synthetic, generated on the distil labs platform. No real chat data is here.

| Run | Rows | Dataset id | What it is |
|---|---|---|---|
| `test-smoke-1` | 48 | `8e278f4f-b7fc-4353-aabd-3733aa9d8ab3` | first test sample |
| `test-smoke-2` | 64 | `6eea7611-436d-4850-9fc4-aac2ec8ca3f0` | second test sample, uneven weights for coverage |
| `test-full-1` | 239 | `064c3b02-a973-40d2-a603-64f3368ff222` | full test run |
| `teacher-round-1` | - | `5205eccc-23a1-4bb6-91b1-c66fe3ee8e46` | two teacher runs on the 231 test rows |
| `train-smoke-1` | 223 | `97be7324-c6c8-4b8e-a222-7fe0ef53e850` | training smoke, not training data |
| `train-smoke-2` | 232 | `a1d1019d-2205-4915-a373-0afe39fab4d8` | training smoke, not training data |
| `train-1500` | 1,514 | `43733511-6bca-4f98-b79d-5befbe7388c4` | training rows for iteration 1 |

Each generation folder has `rows.jsonl` (as downloaded), `config.yaml` and `job_description.json` (as sent), `qa.txt`, and the review.
`test-full-1` also has:

- `test.jsonl`: 231 rows, the candidate test split, pending the team's read. `../test.jsonl` stays empty until then.
- `demo-holdout.jsonl`: 8 rows for the stage demo. **These 8 rows are excluded from every score.**
  Rows 21, 27, 69, 74, 109, 118, 125, 225 of `rows.jsonl`; one per tactic plus 2 benign, seed 7, drawn only from
  rows all three reviewers agreed on and rated realistic.
- `disputed-rows.md`: disagreements (none) and the 4 rows a reviewer found unrealistic.

**Review caveat.** Reviewers were three instances of one model family (Claude Sonnet) and saw the original row numbers. The generator writes same-label groups of up to four consecutive rows, so the numbers could hint at labels. Their transcripts show none opened the answers. Treat 239/239 as "no visible label errors", not as a substitute for the team's read (plan T1.4), which has not happened yet.

Never use the test rows, the demo rows, or paraphrases of them, as training data.
