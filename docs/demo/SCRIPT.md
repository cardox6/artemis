# Artemis: 2-minute demo video script

Last updated 2026-11-29 09:20. The draft is edited in Claude Docs; this file is the team copy. Scene 5b is filled in from the code, and lines that did not
match the code were corrected (the handed-over version is commit 4d0c12f). The draft is cut to about 1:56. Scene 2 is the animated pipeline (`tools/video/pipeline.py`).

**Published video (1:53):** https://www.loom.com/share/633df8e083c441e4a448848af714ffe8. This script is the working copy, so the published wording may differ. Later change: the two Aikido findings this script leaves open were changed in code on 29 Nov.

## What the video must show

The distil labs track needs two things on camera: a model trained with distil labs running in the demo, and that model beating its base model on held-out examples. Every other scene supports those two.

| Requirement | Where it is in the video |
| --- | --- |
| Model trained with distil labs, used in the demo | Scenes 3 and 4: the tuned model labels live messages on the laptop |
| Tuned vs base on held-out examples | Scene 4a: `tools/compare_base_tuned.py`, base vs tuned side by side |
| Runs locally, offline | Scene 3: Wi-Fi off before any model answers |
| Detailed explanation | Scenes 1, 2 and 5 |
| Live walkthrough of key features | Scene 4b: message in, label, no text stored, parent alert |
| Side tracks (Vonage, ClickHouse, Aikido, Gradium) | Scene 5b |
| Public repo, README, tools, technical docs | Scene 6: repo link card |

## Timed script

| Time | Scene | On screen | Voice-over |
| --- | --- | --- | --- |
| 0:00-0:15 | 1. The problem | Title card, then a harmless-looking chat | "Grooming is a pattern, not a message. It starts small: keep this secret, let's switch apps, where do you live. Parents can't read every chat, and shouldn't have to send it to a cloud." |
| 0:15-0:30 | 2. How it works | Architecture diagram from the README | "Artemis is a small model on the device. It labels each message with one of six tactics, or benign. It stores labels, never text. Enough flags from one contact in three days, and the parent gets one SMS." |
| 0:30-0:40 | 3. Offline | Wi-Fi off on camera, the model file size, llama-server running | "Everything you'll see runs on this laptop with the network off." |
| 0:40-1:05 | 4a. Base vs tuned | `tools/compare_base_tuned.py`, summary line at the end | "These messages were held out from training. Here's the base Qwen3 model next to ours. The base model gets [N] of 8. Ours gets [N] of 8. On three random hard messages, base gets [N] and ours [N]." |
| 1:05-1:20 | 4b. The alert | `tools/demo_offline.py`: labels, the database row with no text, the printed parent SMS | "Each label goes into a local database with no message text. After a second tactic from this unknown contact, the parent gets this text." |
| 1:20-1:35 | 5a. How we trained it | Benchmark chart, then the learning curve | "We trained it with distil labs on synthetic, non-explicit messages, with a GLM teacher. On 231 test messages, stock catches none of 153 tactics; ours catches 143. On hard messages there is still a gap to the teacher. A second, aimed round helped on the messages we built it from, but not clearly on harder ones. The next step is harder data." |
| 1:35-1:52 | 5b. Side tracks | About 4 s each: the SQL query in `artemis/store.py`; the SMS text printed by `tools/demo_offline.py`; the Aikido dashboard; `artemis/transcribe.py` | "ClickHouse's chDB runs inside the app, and one SQL query decides. Vonage sends the SMS. Aikido scanned the repo, and we fixed two findings. Gradium can transcribe voice notes: cloud, optional, off by default. And this voice is Gradium's Phonon, running on the laptop." |
| 1:52-2:00 | 6. Close | Repo link: github.com/sneharao/artemis | "Public code, private chats, no cloud model. That's Artemis." |

Fill [N] from the run on camera, never from this file. Iteration 2 (0.6B 58 and 0.8B 59 of 72 on the challenge set, from 54 and 63) is not clearly better on hard messages, so the line says that. The draft keeps iteration 1 numbers.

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
- The 231 rows were not trained on, but iteration 2's change was chosen from errors on them, so they are a development set by now.
- Don't say "open source" while the repo has no licence, or "held out" for iteration 2 scores on the 231 rows.
- Don't show the SMS as sent: the offline demo prints it. Don't show Gradium as offline: our use of it is a cloud call.
- Say scene 3's line only over takes really recorded with Wi-Fi off.
- Don't claim "matches a big cloud model". On real chats (PAN-2012, counts only) it alerts in 53% of normal conversations: don't imply it works there.

## Recording checklist

Record the terminal scenes first. Exact commands: `docs/demo/RECORDING.md`.

Before: laptop on power, sleep and notifications off, other apps closed, terminal font 18 pt+, both model servers up (base 8081, tuned 8090), Loom test take, no `.env`, keys, phone numbers or emails on screen.

Takes: (1) Wi-Fi off and the model file; (2) `tools/compare_base_tuned.py`, hold the summary 2 s; (3) `tools/demo_offline.py` to the printed SMS; (4) title, diagram, chart, side tracks, repo card; (5) voice-over, total 2:00 or under.

After: Wi-Fi back on, upload with anyone-with-link, put the link at the top of the README, check every spoken number matches the run on camera.
