# Architecture

## Message to alert

1. An adapter (`adapters/telegram.py` or `adapters/replay.py`) puts each incoming message on an in-memory queue. The child's own messages are skipped.
2. `artemis/scheduler.py` calls `classify()`, which sends the text to a llama-server on the same machine with the frozen prompt, temperature 0 and
   thinking off. One label comes back. Anything else, an error or a timeout, is `unscored`: never `benign`.
3. `artemis/store.py` writes time, contact id, saved-contact flag and label to chDB. The text is dropped.
4. One SQL query looks at the last 3 days per contact. Not saved: 2 distinct tactics or 3 flags. Saved: 3 or 4. Benign and unscored never count.
5. `artemis/alert.py` sends one SMS per contact per window. `artemis/dashboard.py` shows counts.

## Training data

The platform generates rows from settings ("mutators"): which case, and which register (texting, emoji slang, full sentences). Hard negatives are
weighted up. Two small runs were read row by row, the settings fixed after each, then 1,514 rows generated; 4 were dropped. Training rows come
from GLM 5.3 and test rows from Kimi K3.1 Pro. `tools/qa_rows.py` checks format, safety, duplicates, leakage and surface cues. The prompt was frozen
after the teacher scored 230 and 231 of 231.

## Evaluation

- **Test set:** 231 rows; 8 more were held out for the demo. Iteration 2's one change was chosen from errors on it, so it is now a development set.
- **Challenge set:** 72 hard messages, never used for training, prompt changes or choosing data.
- **Noise:** the same training run twice differs by 2 rows of 231. Intervals are 95% Wilson; base vs tuned uses the exact McNemar test.
- **Laptop vs platform:** the tuned 0.6B gives the same answer on 230 of 231 rows.
- **Known weaknesses:** synthetic rows, a validator that removed ambiguous ones, reviewers from one model family, no human read yet.

## Serving

LoRA adapter, merged into its base (`merge.py`), converted to f16 GGUF and quantized to Q8_0 (`tools/build_gguf.ps1`), served by llama.cpp on
127.0.0.1. No internet is needed after the build.

## Privacy and threat model

| Risk | What we do | What remains |
|---|---|---|
| Message text leaks from our store | there is no text column, and `record()` accepts labels only | the messenger, the operating system and llama-server's memory still hold text |
| Text leaves the device | the model runs locally | voice notes go to Gradium if a key is set |
| The parent reads the child's chats | SMS and dashboard carry tactics and counts only | contact ids are shown |
| The detector fails silently | `unscored`, and a banner on the dashboard | nobody is told by SMS that it is down |
| A groomer gets saved as a contact | saved contacts have a higher bar, never an exemption | slower alerts for them |
| A groomer spreads messages beyond 3 days, or learns to avoid the labels | none | not detected |
| Someone on the network opens the dashboard | none: no login, all interfaces | trusted networks only, or publish the port on 127.0.0.1 |
| Another local program calls the model server | it listens on 127.0.0.1 only | no API key, and it allows requests from any web page opened on the machine |
| Stolen Telegram session file | gitignored | it gives full account access: use a test account |
| A false alarm harms a family | several flags needed, wording of signals rather than verdicts | 10 and 5 of 32 hard harmless messages are mislabelled |
