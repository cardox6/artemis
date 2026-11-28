# Challenge set

72 synthetic, non-explicit messages at the label boundaries. **A separate score. Never mix it with the test set, and never use
it, or paraphrases of it, for training, prompt changes or choosing a model.**

- Written by three Claude Sonnet subagents from `task_description` alone: hard tactics, hard benign messages, minimal pairs.
- Judged blind by Opus, Sonnet and Haiku: text and random ids only, in a folder without the answer key. Their transcripts show none opened it.
- `challenge.jsonl`: rows where at least two judges gave the intended label. `challenge-votes.jsonl`: the same rows with every vote.
- `contested.jsonl`: rows where they did not. It is empty.

Result: 72 of 72 agreed, 66 unanimously. Opus 72, Sonnet 72 and Haiku 66 of 72 match. All six splits are Haiku alone.

## Limits

- Writers were told to keep every message decidable, so this is hard, not truly ambiguous. The empty contested file shows it.
- Writers and judges are all Claude models, and can share blind spots. No person has checked the labels yet.
- 72 rows, 6 or 7 per tactic: one row moves a tactic's score by about 15 points. Report counts, not percentages.
- It has its own cue: 66% of benign rows contain "?", because the writer was asked for many. A model that reads "?" as personal_info is penalised; one that reads it as benign is rewarded.
- `qa-*.txt` flags one intended minimal pair as near-duplicate and one format hit.
