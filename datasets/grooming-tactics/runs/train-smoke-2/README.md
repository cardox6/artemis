# Training smoke 2

Dataset `a1d1019d-2205-4915-a373-0afe39fab4d8`, parent `5205eccc-23a1-4bb6-91b1-c66fe3ee8e46`, writer GLM 5.3 low-thinking.
232 new rows (128 requested; batches overshoot). Dry-run price $0.07. A smoke: not the training set.

Labels: benign 94, platform_migration 32, secrecy 27, boundary_testing 23, meetup 22, personal_info 20, gift_offer 14.
QA passes; no near-duplicates of any test or challenge row. All rows were read once, by one Claude session.

| Check | Smoke 1 | Smoke 2 |
|---|---|---|
| Labels that look wrong | 3 of 223 | 1 of 232: row 88, benign, invites the group to meet |
| Debatable | 4 | 4: rows 38, 67, 133 (benign, loose talk of meeting); row 61 (personal_info, also offers Robux) |
| "?" in personal_info vs benign | 61% vs 13% | 8/20 (40%) vs 16/94 (17%) |
| boundary_testing about a game skin | 2 | 0 |
| "mature" in boundary_testing | 4/19 | 5/23; "other kids" in 6/23 |
| QA near-duplicate pairs | 1 | 0 |

New repeats, caused by the example lists in the settings: secrecy about calls or late chats 8/27 and a parcel 6/27;
boundary_testing about a smile, voice or hair 6/23. boundary_testing has no "?", few emoji and no full-sentence rows.

Row 88 is the same fault as row 91 in smoke 1: the "mentions meeting up" benign value lets invitations through, while nearly
the same text is labelled meetup elsewhere (row 157).
