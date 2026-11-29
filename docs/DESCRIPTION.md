# Artemis: project description

The text for the submission form, and the long version of the README's introduction. Measurements: [`results.md`](results.md).

**Video (1:53):** https://www.loom.com/share/633df8e083c441e4a448848af714ffe8

Artemis is designed to protect children from online grooming by spotting its early warning signs on the child's own phone, without anyone, parents included, reading their messages.

A small AI model runs offline and labels every incoming message. When a dangerous pattern builds up, parents get one alert naming the warning signs, never the conversation. The model reads the messages so nobody else has to.

Built at BIG BERLIN HACK, 28–29 November 2026, for the distil labs Going Offline track.

## Why "Artemis"

In Greek mythology, Artemis is the protector of children, watching over the young in the wild places adults don't go.

Today that wild place is the internet: the game chats, group chats and messaging apps where children spend hours every day and parents can't follow. Our Artemis is built to keep watch there, quietly, on the child's own phone.

## The problem: grooming is a pattern, not a message

Online predators rarely open with an explicit message. They start with small steps that can look harmless on their own:

- asking a child to keep the chat secret
- pushing them from a game chat to a more private app
- asking when they're home alone
- offering gifts
- suggesting they meet

One message may mean nothing. The pattern is the warning sign, and by the time a parent notices, the harm has often already happened.

Today's tools tend to fail in one of two ways:

- **Keyword filters** can't see patterns. They miss the danger, or bury parents in false alarms until the app gets deleted.
- **Cloud monitoring** uploads a child's messages to a server. That trades privacy for safety, and a teenager who knows they're being watched can simply move to a device their parents can't see.

## The crimes we want to stop before they start

Grooming opens the door to some of the worst crimes against children:

- Sexual abuse, online and in person
- Sextortion, where a child is blackmailed with intimate images
- Dangerous meetings with strangers, and abduction
- Recruitment into violent networks such as 764, which lure children from Minecraft and Roblox into private chats on Discord and Telegram ([CBC](https://www.cbc.ca/lite/story/1.7488667)). Some members have pushed victims towards suicide or encouraged them to carry out a mass shooting ([ADL](https://www.adl.org/glossary/764)). In May 2025 the FBI had more than 250 investigations open ([ABC News](https://abc7news.com/post/fbi-has-opened-250-investigations-tied-violent-online-network-764-official-says/16337371/)).

These crimes often begin the same way: secrecy, isolation and a move to a private channel. Artemis is built to catch those first moves while a parent still has time to step in.

**Why now.** In Germany, recorded cases of child sexual abuse without physical contact rose 16.5% in 2025 to 4,861. BKA president Holger Münch warns that the EU has had a gap in detecting and reporting cybergrooming since April 2026 ([BKA figures via Nordkurier](https://www.nordkurier.de/politik/mehr-opfer-neue-gefahren-sexueller-missbrauch-von-kindern-nimmt-zu-4733119)).

## How it works

In the product we're building towards, all of this happens on the child's phone. Today's demo runs the same pipeline on a laptop.

1. **A message arrives.** Artemis looks at one message at a time.
2. **The model labels it.** A small AI model recognises which grooming tactic the message uses, if any.
3. **Only the label is kept,** with a contact ID, a timestamp and whether the contact is saved. Artemis never stores the message itself.
4. **A pattern check runs** over the last three days for each contact. One suspicious message never triggers an alert; a pattern does, and the bar is lower for contacts who aren't saved on the phone.
5. **The parent gets one alert.** For example:

> Artemis: 3 safety flags from one contact in the last 3 days - asked to keep the conversation secret; pushed to move to another app; asked when they are home alone. (plus a dashboard link)

Parents see the warning signs and how often they appeared. They never see the conversation, and neither do we.

## Under the hood

A distilled 0.6B or 0.8B model, an embedded database and one SQL rule, with all scoring done offline.

- **The model.** We used distil labs to distil a large cloud model (GLM 5.3, the "teacher") into two small "students", Qwen3-0.6B and Qwen3.5-0.8B, fine-tuned with LoRA for 3 epochs. The task is deliberately narrow: one message in, one of seven labels out (`meetup`, `secrecy`, `platform_migration`, `personal_info`, `boundary_testing`, `gift_offer` or `benign`).
- **Fully offline scoring.** Both models are quantised to Q8_0 GGUF (610 MB and 774 MB) and served locally with llama.cpp. Median time per message is about 67 ms on an Apple M1 (0.6B, 30 calls) and 270–380 ms on an 8-core laptop processor.
- **Memory without the messages.** Labels are stored in chDB, ClickHouse's embedded database. There is no column for message text.
- **Patterns found with SQL, not AI.** Unknown contacts trigger an alert at 2 or more different tactics, or 3 or more flags. Saved contacts trigger one at 3 or more tactics, or 4 or more flags. Nobody is exempt.
- **The model only reads text.** It never guesses who sent a message or how old they are. Whether a contact is saved comes from the child's contacts and only changes the threshold.
- **One alert out.** Vonage sends at most one SMS per contact every three days, containing only tactic names, counts and a dashboard link.
- **What Artemis sends out.** Only that SMS, plus voice-note audio sent to Gradium for transcription if that optional feature is switched on (it is off by default). Message text is never sent to the cloud for scoring: the client refuses any model server that isn't on the same machine or its Docker host.
- **Training data.** 100% synthetic, generated on the distil labs platform, with no real victim data and no sexual content. GLM 5.3 wrote the 1,510 generated training messages. A different model, Kimi K3.1 Pro, wrote the test set, so a student can't score well just by copying one writer's style. The prompt was frozen before training.
- **Security.** We scanned the repo with Aikido and changed the code for all four findings in the first scan: an unsafe XML parser, an assert, a model URL that could point anywhere, and a container that ran as root. No re-scan report is in the repo.
- **Demo vs. product.** The demo reads a test Telegram account (through MTProto) or replays a file. In production, the same model, database and alert path would run as an app on the child's phone.

## Why privacy is part of safety

Children who feel spied on hide. They switch phones, switch apps and stop talking. A monitor that shows parents everything risks being uninstalled within a week.

Artemis surfaces risk, not the private life of a 14-year-old. That helps keep the trust between child and parent intact, and the protection switched on.

## The bigger goal: safe children, a stronger society

Children who grow up safe online, with their privacy and their parents' trust intact, can grow up more confident, more open and better able to reach their potential.

Protecting them today is an investment in the adults they'll become: the people who will build, care for and lead our society tomorrow. That's what Artemis is for.

## Where we are

Running offline on a laptop, our 0.8B model labels 95% of test messages exactly right (220 of 231). The cloud teacher scored 230 and 231 in two runs. On a harder challenge set, our model gets 88% (63 of 72) and the teacher 94% (68 of 72).

Strict exact match; our models in Q8_0 on a laptop processor. All messages in both sets are synthetic. The challenge set was written and judged by Claude models.

## Known limits

- All training and test data is synthetic, and no person has read the test set yet.
- **Artemis is not ready for real families.** In our one check on real chats (PAN-2012, 0.8B model, counts only, 180 conversations), it alerted on 38 of 60 predator conversations, but also on 63 of 120 normal ones. That is far too many false alarms.
- On 32 hard but harmless messages, the 0.6B model raises 10 false alarms and the 0.8B raises 5.
- English only, trained on gaming chat, one label per message. Explicit messages and extortion are out of scope.
- The demo dashboard has no login, so it should only run on a trusted network.

## Next steps

1. Calibrate on real data with child-safety partners to cut false alarms.
2. Move from the demo to an app that runs on the child's phone.
3. Widen beyond English and gaming chat.
