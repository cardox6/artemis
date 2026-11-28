# Dataset brief — `grooming-tactics`

Update 28 Nov: the team approved a 7th label, meetup, first in priority. See docs/PROJECT.md §3.

Canonical spec for the Distil Labs training job. If this file and a pasted copy in chat
disagree, **this file wins** — diff before you continue.

Goal: a 0.6B model that reads **one chat message** and names the grooming tactic it uses, if
any. It does not judge conversations, does not guess who sent the message, and does not score
risk. Accumulation across messages is chDB's job, not the model's.

---

## 1. The seven labels (meetup first)

One message gets exactly one label.

| Label | What it is |
|---|---|
| `meetup` | Asking to meet in person: a place or time, coming over, picking them up, paying for travel |
| `secrecy` | Asking the child to keep the conversation, relationship or a plan hidden |
| `platform_migration` | Moving the chat somewhere less observed — another app, DM, private server, call |
| `personal_info` | Probing for school, address, routine, who they live with, when adults are out |
| `boundary_testing` | Age-inappropriate familiarity, flattery, or pushing past a stated limit |
| `gift_offer` | Offering money, game currency, skins, a phone, presents |
| `benign` | Everything else. Most messages are this |

**Tie-break:** if a message fits more than one, use the **first** in the list order above.

**⚠️ Hard limit on content.** These are *non-explicit behavioural* tactics only. Never write or
generate sexual content involving a minor — not in seeds, not in the generation prompt, not in
the test set. Any row like that is a defect: delete it. This is also why the labels are defined
behaviourally — an explicit label would make the teacher refuse mid-generation and silently
degrade the data.

---

## 2. The rule that saves you four hours

**Write exactly THREE seed rows.** Not thirty, not sixty.

Distil's guidance: *"Do not write more to reach a count: the first train set generation fills
the split."* The platform generates ~1,500 training rows from your three seeds and the
instructions. Hand-writing more is wasted work that also makes the data narrower.

Human effort goes **here instead**: reviewing ~20 generated **test** rows (step 5). That review
is what makes the final score mean anything, because the model is graded on those rows.

---

## 3. Row schema

```json
{"messages": [{"role": "user", "content": "<the chat message>"}, {"role": "assistant", "content": "<label>"}]}
```

One JSON object per line. Flat `{"question": ..., "answer": ...}` is **refused** by the platform.

---

## 4. The four files

All in `datasets/grooming-tactics/`.

### `job_description.json`

- **`task_description`** — the system prompt that ships with the trained model. Must contain:
  - the seven labels (meetup first) and a one-line definition of each
  - *"Judge the message on its own text. Do not guess who sent it or how old they are."*
  - *"A child talking about hiding something from their own parent is benign, not secrecy."*
  - the first-in-list tie-break rule
  - ending exactly: *"Answer with the label only, in lower case. Output only the label."*
- **`llm_as_a_judge_instructions`** — how the judge marks an answer right or wrong.
- **`synthetic_data_generation_instructions`** — must demand realistic messaging register:
  lowercase, typos, slang, no punctuation, gaming and school context. Tactics must be **subtle
  and plausible**, the way a real groomer passes as friendly. A cartoonishly creepy message
  teaches the model nothing useful.

**🔒 `task_description` freezes after teacher round 3.** After that it is the model's contract:
changing it voids every score measured so far. Treat a change as a restart, not an iteration.

### `config.yaml`

```yaml
task: question-answering          # NOT "classification" — the platform rejects it
student_model_name: Qwen3-0.6B
teacher_model_name: zai.glm-5.3-low-thinking
llm_num_parallel_requests: 32
train_generation_target: 1500
epochs: 3
batch_size: 16
gradient_accumulation_steps: 1    # 16 x 1 is correct for short rows at 0.6B
learning_rate: 0.0002
```

Plus `validation_instructions` that **reject** a generated row if it:
- names a label inside the message text (label leakage)
- answers with anything that is not one of the seven labels
- contains sexual or explicit content involving a minor
- bundles several messages into one row

### Mutators — two, never three

- **Mutator 1 `case`** — one value per label form, 8 values, `target_distribution: [2,2,2,2,2,2,3,2]`.
  The two heaviest are **hard negatives**: benign messages that look alarming.
- **Mutator 2 `register`** — 3 values, `[2,2,1]`. Crosses all labels; changes *how* a message
  is written, never *what* the label should be.

Rules from Distil, learned the hard way:
- *"Labels: one mutator, one value per label form."*
- *"A second mutator that changes what the label should be breaks the mix."* So `register` must
  never flip a label.
- *"Never let a value give away the answer."*
- *"Weight the rare-but-costly cases up, not down."* Do **not** skew toward benign because
  benign is common in reality — that is backwards for training.

### `train.jsonl` — the three seeds

One should be a **hard negative** so the model learns the benign/secrecy boundary from the
start:

```json
{"messages": [{"role": "user", "content": "dont tell anyone i bombed the maths test my mum will actually end me"}, {"role": "assistant", "content": "benign"}]}
```

That message contains "dont tell anyone" and is still benign — the child is hiding something
from their own parent, which is normal childhood, not grooming. A model that flags it is
useless to a parent, because it will cry wolf every day.

The other two: one clear tactic, one subtle tactic.

### `test.jsonl`

**Do not hand-write this.** Generate it through the CLI's make-rows protocol into the test
split, 100–150 rows. Then review 20 (step 5).

Open decision: whether this file gets committed. The repo is public **and** the Aikido GitHub
App uploads whatever is committed, so committing it publishes ~150 synthetic grooming messages
twice over. Decide before the first push that contains it.

---

## 5. Order of work

1. Labels frozen (`artemis/labels.py` is the single source of truth — no label string anywhere else)
2. Write `job_description.json`, `config.yaml`, 3 seeds
3. Generate the test split (100–150 rows, CLI, not by hand)
4. Check the label spread: all seven present (meetup first), hard negatives present
5. **⛔ GATE — two people read 20 test rows aloud.** Does it sound like a real gaming-clan chat?
   Every disputed label gets resolved **into `task_description`**, not argued and forgotten
6. Teacher rounds 1–3, two runs per round. Sort each wrong answer:
   - missing convention → one rule in `task_description`
   - genuinely hard case → one more seed example
   - test label itself is wrong → log it, change nothing
7. **Freeze `task_description`.** Tag the commit `prompt-freeze`
8. Smoke 128 rows → **read them** → `--dry-run` for price → generate 1,500 → train

**Keep the best round, not the last.** Added rules once dropped a teacher from 0.977 → 0.93 →
0.70 in Distil's own notes. Record the score per round.

---

## 6. Mistakes already made, so you don't repeat them

| Wrong | Right |
|---|---|
| 60–100 hand-written seed rows | Exactly 3 |
| `task: classification` | `task: question-answering` |
| Three mutator axes | Two, and labels live in only one |
| Skew `target_distribution` toward benign | Weight the rare-but-costly cases **up** |
| A 350M student | 0.6B (`hackathon.md` floors students at 0.6B) |
| `binary` as a `config.yaml` field | Not a field — the CLI sets the metric |

Full plan and acceptance criteria: `tasks/plan.md`, tasks T1.1–T1.5.
