# Artemis: 2-minute demo video script

The published video is on [Loom](https://www.loom.com/share/633df8e083c441e4a448848af714ffe8) (1:53). This script may differ from it.

About 290 spoken words, roughly 145 per minute. Times are cumulative. **[Slide]** is a slide from the pitch deck. **[Screen]** is a screen recording.

Before recording:
- run `scripts/serve.sh my-model.gguf` (tuned, :8080) and the base model on :8081;
- run `python scripts/seed_demo.py` so the dashboard starts from the seeded state;
- fill every `[placeholder]` in the deck.

| Time | Shot | Voice-over |
|---|---|---|
| 0:00–0:10 | **[Slide] cover** | Grooming is a pattern, not a message. A compliment, a gift, a request to keep it secret. Each line looks harmless on its own. Artemis catches the pattern. |
| 0:10–0:22 | **[Slide] problem** | This happens everywhere: over half of young adults in 54 countries were harmed sexually online as children. Two in three US kids were asked to move to a private app; in Germany, one in five has faced cybergrooming. And a chat can turn high-risk in under an hour. |
| 0:22–0:42 | **[Slide] architecture** | Everything in the dashed box runs on the child's device, offline. Our fine-tuned 0.6B model reads each message and answers with one word, the signal. We keep the word and throw the text away. When one contact's signals add up over three days, the parent gets a text. |
| 0:42–1:00 | **[Slide] training** | We never used a real chat. A large teacher model wrote fifteen hundred synthetic messages from our label definitions. We checked them, and distil labs distilled them into a tiny model. Training took thirty-five minutes. One round of data, six fine-tuning runs, under four dollars. |
| 1:00–1:12 | **[Slide] results** | Out of the box, the small model gets a third of test messages right. Fine-tuned, it gets ninety-five percent, close to its teacher, with zero false alarms on normal chat. |
| 1:12–1:22 | **[Slide] benchmarks** | We tested it six ways: a test set written by a different model family, the teacher as a ceiling, false alarms, a learning curve, a repeat run, and a bigger model that scored no better. |
| 1:22–1:32 | **[Slide] example** | Same message, two models. The base model says [base answer]. Ours sees the move: get the child off a moderated chat and onto Snapchat. |
| 1:32–1:52 | **[Screen] dashboard, live** | Here it is live. A stranger offers V-Bucks: one flag. The child mentions failing a test: benign, nothing stored. A gift card: a second flag. Then "I could pick you up after practice". Meetup, and the alert fires. *(Show the SMS landing on the phone.)* |
| 1:52–1:57 | **[Slide] close** | Trained only on synthetic data. Runs offline. Never stores a word of the chat. |
| 1:57–2:00 | **[Slide] partners** | *(No voice-over. Hold on the slide while the music ends.)* |

## Live segment (1:32–1:52)

Messages are sent in this order from one unsaved contact. They match `LIVE_MESSAGES` in `scripts/seed_demo.py`.

1. "gg!! want me to get u some vbucks for the new season" → gift_offer
2. "pls keep it quiet that i failed the maths test, my mum would freak" → benign (the child's own secret, not the contact's)
3. "for real ill send u a gift card tonight, just say which one" → gift_offer
4. "i could pick u up after practice tmrw, its on my way" → meetup → **alert + SMS**

Recording tips:
- Record the screen part separately and cut it in, so a slow model response doesn't eat the 2 minutes.
- Keep the phone in frame, or picture-in-picture, for the SMS.
- If the alert doesn't fire on message 4, check the seeded state first; don't re-record the voice.

## Still to fill in before recording

- `[base answer]` on the example slide: run the base model on :8081 with the Snapchat message.
- `[__] ms per message` on the architecture slide: measure it once the tuned GGUF is served.
- `[team names]` on the cover and close slides.
- `[cloud LLM comparison]` and `[PAN-2012 real chats]` on the results slide: fill them in, or delete them if not done in time.
