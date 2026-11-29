# APIs, frameworks and tools

## Model and data

| Tool | Version | What we use it for |
|---|---|---|
| distil labs platform and CLI | CLI 0.43.0, skill 16.4.0 | data generation, teacher evaluation, LoRA training, scoring |
| GLM 5.3 (`zai.glm-5.3-low-thinking`) | | teacher: writes training rows, judges, sets the bar |
| Kimi K3.1 Pro (`moonshotai.kimi-k3.1-pro-low-thinking`) | | writes the test rows |
| Qwen3-0.6B, Qwen3.5-0.8B | Hugging Face `Qwen/` | the students |
| llama.cpp | b12843 | GGUF conversion, Q8_0 quantization, local server (port 8080 by default; 8090 on the laptop in the video) |
| PyTorch, transformers, peft, accelerate | 2.15.0 (CPU), 5.24.1, 0.22.0, 1.16.0 | merging the LoRA adapter |
| `merge.py` | distil-labs/hackathon | the merge script |
| matplotlib | 3.10.8 | charts |
| Claude (Opus, Sonnet, Haiku) via Claude Code | | writing code and docs, blind label review, writing and judging the challenge set |
| Docker | 29.7.2 | the distil CLI and the app on Windows |
| Python | 3.13 here; the team targets 3.12 | everything else |

## App and side tracks

**ClickHouse.** `artemis/store.py` embeds chDB in the app process. Table `artemis.events (ts DateTime, contact_id Int64, known UInt8, label
LowCardinality(String))`, MergeTree ordered by `(contact_id, ts)`; a second table remembers sent alerts. No column can hold text, and `record()`
refuses anything that is not a label. The alert rule is this query:

```sql
SELECT contact_id, min(known) AS known, uniqExact(label) AS distinct_tactics, count() AS total_flags
FROM artemis.events
WHERE label IN ('meetup', 'secrecy', 'platform_migration', 'personal_info', 'boundary_testing', 'gift_offer')
  AND ts > toDateTime(<now>) - INTERVAL 3 DAY
GROUP BY contact_id
HAVING known = 1 AND (distinct_tactics >= 3 OR total_flags >= 4)
    OR known = 0 AND (distinct_tactics >= 2 OR total_flags >= 3)
ORDER BY contact_id
```

**Vonage.** `artemis/alert.py` posts to the SMS API (`rest.nexmo.com/sms/json`) when a contact crosses the rule, at most once per contact per
3-day window, with tactic wording, counts and the dashboard link only. Without `VONAGE_API_KEY` the text is printed (`artemis/app.py`). Vonage Verify is **not** implemented.

**Gradium.** `artemis/transcribe.py` sends Telegram voice notes to Gradium's speech-to-text API (`api.gradium.ai/api/speech/asr`). It is a **cloud** call
and **off by default**: it runs only if `GRADIUM_API_KEY` is set. A failure is recorded as unscored. Phonon text-to-speech is **not** in the app. The draft video's voice-over was made with Phonon 31m EN (ptts 0.8.0, Apache-2.0 weights) running on the laptop.

**Aikido.** Scanned the repository through its GitHub App. Pull request 5 fixed two of four findings: an unsafe XML parser in
`tools/pan12_replay.py` (now `defusedxml` 0.7.1) and an `assert` in `artemis/labels.py`. The other two were first left
and then changed on 29 Nov: the server-side request forgery warning (`artemis/classify.py` and `tools/score_local.py` now talk only to a local
server and follow no redirects; b53b343, 517e6f8) and the Docker images running as root (unprivileged user; b091d19). We have not recorded a re-scan. **No report or screenshot is in the repo.**

**Telegram.** telethon 1.45.0 (`adapters/telegram.py`) reads a test account over MTProto. The `.session` file is a full-account credential and stays out of git.

**Standard library.** The model client (`artemis/classify.py`), dashboard server and SMS call use no third-party HTTP package. pytest runs the tests.
