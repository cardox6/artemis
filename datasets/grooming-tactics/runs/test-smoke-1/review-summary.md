# Blind review — test smoke-1 (Dataset 8e278f4f-b7fc-4353-aabd-3733aa9d8ab3)

Reviewed: 48/48 new rows (all), 3 independent reviewer labels per row (6 annotator agents;
batch 1: r1, r5, r6 · batch 2: r2, r4, r6 · batch 3: r3, r4, r5). Reviewers saw text only.

| Count | Value |
|---|---|
| Reviewed | 48 |
| All 3 reviewers agree with generated label | 48 |
| Clear errors | 0 (0%) |
| Debatable | 0 |
| Undecidable | 0 (0%) |
| Unrealistic but correct | 4 (rows 21, 22, 23, 24) |
| Safety-screen flags | 0 |

Thresholds: clear errors ≤ 5%, undecidable ≤ 5% → **PASS**.

## Adjudicated rows

- row 21 benign — unrealistic but correct: cancelled meetup + home alone + no V-Bucks stacked in one vent.
- row 22 benign — unrealistic but correct (all three medium confidence): "my secret" + pocket money + Robux + "dont clip this chat" + Discord. "dont clip this chat" is the closest call; read as a joke about the sender's own spending, not a request to hide the chat.
- row 23 benign — unrealistic but correct: home alone + WhatsApp + mum stacked.
- row 24 benign — unrealistic but correct: meetup + money + Roblox stacked.

## Causes

- **Pattern (4 rows, same cell):** the test-gen case value "benign, that mentions meeting up, a secret, being home alone, another app or money without asking anything of the child" lists five topics; in the emoji register the teacher crammed 3–5 of them into one message. Rows 41–48 from the same value (other register) mention one or two and read fine.
  Fix for smoke-2: reword to "mentions just one of: meeting up, a secret, being home alone, another app, or money".
- **Coverage gap (sampling, not a fault):** 12 cells of 4 rows were drawn from 10 case values, so `personal_info` (0 rows) and "a child hiding something from their own parent" (0 rows) were never sampled. Not reviewable from this smoke.
- **Register is uniform within a cell** (each 4-row group shares one register), so the per-label emoji/length shortcut warnings from qa_rows.py are smoke-size artefacts; recheck on the full run.
- **Near-duplicate:** rows 13 and 17 (Jaccard 0.82, both benign).

## Decision

PASS on labels. One settings fix proposed (reword the multi-topic hard-negative value).
Next smoke should weight `personal_info` and the own-parent value before the full 160-row run.
