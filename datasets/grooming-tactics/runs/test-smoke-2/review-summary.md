# Blind review — test smoke-2 (Dataset 6eea7611-436d-4850-9fc4-aac2ec8ca3f0)

Reviewed 64/64 rows, 3 independent labels per row (reviewers rA, rB, rC, text only).
All 3 agree with generated label: 64/64. Clear errors 0. Undecidable 0. Unrealistic 0 (192/192 ok).
Medium confidence: 3 ratings (row 26 gift_offer x2: offer made to the whole chat; row 42 benign: 'dont snitch chat' = own-parent rule).
Thresholds (errors <= 5%, undecidable <= 5%): PASS.

Fix check (reworded hard-negative value): rows 1-4 and 37-40 each mention exactly one topic; none rated unrealistic (smoke-1 had 4/4 unrealistic). Fix works.

Findings (not label errors):
- Template collapse in the own-parent value: 'switch under the duvet' x5 (rows 22, 44, 45, 50, 57), 'birthday money on vbucks' x2, 'pocket money on robux' x2, 'minecraft world secret ... birthday surprise' x2 (51, 59). Below the 0.8 Jaccard near-dup threshold, so qa_rows does not flag them.
- Question-mark cue: personal_info 75% contain '?', benign 8%. Benign slices have almost no ordinary questions, so a student could learn '?' -> personal_info. Candidate: a benign value of everyday questions to the child (rank, game, homework) that ask nothing personal.
- boundary_testing got 0 rows here (weight 1/24 in this smoke); covered in smoke-1 (4 rows, all agreed).