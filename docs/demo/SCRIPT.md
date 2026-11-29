# Artemis: 2-minute demo video script

Last updated 2026-11-29. The draft is edited in Claude Docs; this file is the team copy.

## What the video must show

The distil labs track needs two things on camera: a model trained with distil labs running in the demo, and that model beating its base model on held-out examples. Every other scene supports those two.

| Requirement | Where it is in the video |
| --- | --- |
| Model trained with distil labs, used in the demo | Scenes 3 and 4: the tuned model labels live messages on the laptop |
| Tuned vs base on held-out examples | Scene 4a: `tools/compare_base_tuned.py`, base vs tuned side by side |
| Runs locally, offline | Scene 3: Wi-Fi off before any model answers |
| Detailed explanation | Scenes 1, 2 and 5 |
| Live walkthrough of key features | Scene 4b: message in, label, no text stored, parent alert |
| Side tracks (Vonage, ClickHouse, Aikido, Gradium) | Scene 5b (being written) |
| Public repo, README, tools, technical docs | Scene 6: repo link card |

## Timed script

| Time | Scene | On screen | Voice-over |
| --- | --- | --- | --- |
| 0:00-0:15 | 1. The problem | Title card, then a harmless-looking chat | "Grooming rarely starts with anything explicit. It starts with small moves: keep this secret, let's switch apps, where do you live. Parents can't read every chat, and they shouldn't have to send their kid's messages to the cloud." |
| 0:15-0:30 | 2. How it works | Architecture diagram from the README | "Artemis is a small model that runs on the device. It labels each message with one of six social tactics, or benign. Only the label and the time are stored, never the text. If one contact keeps using tactics over three days, the parent gets one SMS." |
| 0:30-0:40 | 3. Offline | Wi-Fi off on camera, the model file size, llama-server running | "Everything you'll see runs on this laptop with the network off." |
| 0:40-1:05 | 4a. Base vs tuned | `tools/compare_base_tuned.py`, summary line at the end | "These messages were held out from training. Here's the base Qwen3 model next to ours. The base model gets [N] of 8. Ours gets [N] of 8." |
| 1:05-1:20 | 4b. The alert | `tools/demo_offline.py`: labels, the database row with no text, the printed parent SMS | "Each label goes into a local database with no message text. After a second tactic from this unknown contact, the parent gets this text." |
| 1:20-1:35 | 5a. How we trained it | Benchmark chart, then the learning curve | "We trained it with distil labs from synthetic, non-explicit examples, judged by a GLM teacher. On 231 held-out test messages the base model catches none of the 153 tactics; ours catches 143. On a harder challenge set there's still a gap to the teacher. [Iteration 2 line.]" |
| 1:35-1:52 | 5b. Side tracks | One shot each: Vonage, ClickHouse, Aikido, Gradium | (being written from the code) |
| 1:52-2:00 | 6. Close | Repo link: github.com/sneharao/artemis | "Open source, runs offline, keeps the chat private. That's Artemis." |

Fill [N] from the run on camera, never from this file. Iteration 2 line: if it improved, "a second, aimed round lifted the challenge score to X"; if not, "a second round on the weak labels didn't help, which told us the next step is harder data, not more data".

## Numbers to say on camera

Tuned = trained with distil labs, run as Q8_0 on the laptop.

| Measure | Base 0.6B | Tuned 0.6B | Tuned 0.8B | GLM teacher | Caveat |
| --- | --- | --- | --- | --- | --- |
| Test set, 231 rows | 78 (33.8%) | 219 platform, 218 laptop | 220 laptop | 230-231 | Synthetic and easy; no person has read it yet |
| Tactics caught, test set | 0 of 153 | 143 of 153 | | | Base answers "benign" to almost everything |
| Challenge set, 72 hard rows | 31 | 54 | 63 | 68 | Written and judged by Claude models |
| False alarms | | 0 of 78 test, 10 of 32 hard benign | 5 of 32 hard benign | | The 3-day per-contact rule stops one mistake from alerting |
| Run-to-run noise | | 217 vs 219 on identical data | | | Gaps of about 2 rows are noise |

- Base vs tuned is significant on every set (McNemar p <= 0.0004).
- The base 0.8B scores 130 on the laptop but 100 on the platform (unexplained), so quote base numbers for the 0.6B.
- Timings so far ran alongside other jobs; re-measure before quoting speed.
- Don't claim "matches a big cloud model" or results on real chats.

## Recording checklist

Record the terminal scenes first. Exact commands: `docs/demo/RECORDING.md`.

Before: laptop on power, sleep and notifications off, other apps closed, terminal font 18 pt+, both model servers up (base 8081, tuned 8090), Loom test take, no `.env`, keys, phone numbers or emails on screen.

Takes: (1) Wi-Fi off and the model file; (2) `tools/compare_base_tuned.py`, hold the summary 2 s; (3) `tools/demo_offline.py` to the printed SMS; (4) title, diagram, chart, side tracks, repo card; (5) voice-over, total 2:00 or under.

After: Wi-Fi back on, upload with anyone-with-link, put the link at the top of the README, check every spoken number matches the run on camera.
