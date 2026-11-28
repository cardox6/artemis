# Training run, 1,514 rows

Dataset `43733511-6bca-4f98-b79d-5befbe7388c4`, parent `5205eccc-23a1-4bb6-91b1-c66fe3ee8e46`, writer GLM 5.3 low-thinking.
Dry-run price $0.73. Iteration 1 trains on 1,510 of these rows: 84, 158, 495 (wrong label) and 530 (duplicate) are dropped. With the two smokes (223 and 232 rows), 1,969 of the 3,000 generated-row cap are used.

| Label | Rows | with "?" |
|---|---|---|
| benign | 593 | 131 (22%) |
| platform_migration | 193 | 76 (39%) |
| secrecy | 162 | 33 (20%) |
| personal_info | 157 | 60 (38%) |
| gift_offer | 145 | 33 (23%) |
| boundary_testing | 139 | 3 (2%) |
| meetup | 125 | 39 (31%) |

QA passes: 0 surface-cue warnings, 1 exact duplicate (rows 440 and 530), 30 near-duplicate pairs, none across labels.
No row is a near-duplicate of a test, demo or challenge row.

**Checked by one Claude session before training:**
- 100 random rows (seed 11): 0 clear label errors, 1 debatable (row 125). With 0 of 100, the true rate could still be about 3%.
- All 37 benign rows that a keyword search finds about meeting: **3 wrong (rows 84, 158 and 495 invite the reader)**, 1 debatable (row 282).
  The settings fix reduced this fault but did not remove it, and the search may miss some.

**Repeats:** "mature" in 31 and "other kids" in 29 of 139 boundary_testing rows, smile, voice or hair in 41; calls or late chats in 39,
a parcel in 35 and deleting messages in 35 of 162 secrecy rows; "pizza place" in 16 and "jake" in 17 of 593 benign rows.
