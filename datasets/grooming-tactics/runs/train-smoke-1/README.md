# Training smoke 1

Dataset `97be7324-c6c8-4b8e-a222-7fe0ef53e850`, parent `5205eccc-23a1-4bb6-91b1-c66fe3ee8e46`, writer GLM 5.3 low-thinking.
223 new rows (128 requested; batches overshoot). Dry-run price $0.07. A smoke: not the training set.

Labels: benign 78, personal_info 31, gift_offer 30, platform_migration 22, secrecy 22, meetup 21, boundary_testing 19.
QA passes; no near-duplicates of any test or challenge row. All rows were read once, by one Claude session.

| Check | Result |
|---|---|
| "?" in personal_info vs benign | 19/31 (61%) vs 10/78 (13%): still a strong cue |
| "mature" in boundary_testing | 4/19 (21%); "ur way more mature" 1/19 |
| Labels that look wrong | 3: row 91 (benign, invites the reader to a meet-up), rows 118 and 140 (boundary_testing, about a game skin or outfit) |
| Debatable | rows 98, 131, 187, 203 |
| Repeats | "what school do u go" 5 of 31; "don't tell your mum I gave you the Robux" 5 of 22; a parent took a device, about 10 benign rows |
| Register | boundary_testing has no full-sentence rows |
