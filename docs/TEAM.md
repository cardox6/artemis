# Running the model: for teammates

Model files are never published and never go in git. There are two ways to get them.

## Route 1: build it yourself from Matias's distil account

1. Sign in: `distil auth`. It shows a device code and **Matias approves it in his own browser**. Never ask for or share his password.
   A signed-in machine has full access to his account, including paid jobs, so this is for trusted teammates only. Don't submit jobs.
2. Make a build folder outside the repo, with about 15 GB free, and put in it:

   | Folder | What | Size |
   |---|---|---|
   | `bin/` | the llama.cpp release build for your machine, tag `b12843` | 24 MB (Windows CPU) |
   | `src/` | llama.cpp source of the same tag, for `convert_hf_to_gguf.py` | tens of MB |
   | `hackathon/merge.py` | `examples/tools/merge.py` from github.com/distil-labs/hackathon | 2 KB |
   | `venv/` | Python 3.13: `torch transformers peft accelerate sentencepiece gguf protobuf` | about 1 to 1.5 GB |
   | `models/Qwen3-0.6B-base/` | `Qwen/Qwen3-0.6B` from Hugging Face | 1.4 GB |
   | `models/Qwen3.5-0.8B-base/` | `Qwen/Qwen3.5-0.8B` from Hugging Face | 1.7 GB |
   | `adapters/<model>/` | `distil slm download --destination <folder> <id>`, then `tar -xf model.tar` there | 50 to 125 MB |

   Iteration 1 ids: Qwen3-0.6B `c6d37fb0-8bff-49f3-af8a-673d846b7fa0`, Qwen3.5-0.8B `84e69ec4-4e70-4817-b517-adc0cf7b8ed9`.
3. Build: `pwsh tools/build_gguf.ps1 -Build <folder> -Model Qwen3-0.6B` (about 5 minutes on an 8-core laptop, plus the downloads).
   **Tested on Windows only.** On macOS or Linux, run the same three steps by hand: `merge.py`, then
   `convert_hf_to_gguf.py <merged> --outfile x-f16.gguf --outtype f16`, then `llama-quantize x-f16.gguf x-Q8_0.gguf Q8_0`.
4. Sign out afterwards: run `distil --help` for a logout command; otherwise delete the folder `~/.config/distillabs`
   (with our Docker image: `docker volume rm distil-config`).

## Route 2: copy the file from Matias's laptop

By USB or the local network, from `laptop-build\gguf\`. Check it before use (`Get-FileHash <file>` or `shasum -a 256 <file>`):

| File | Bytes | sha256 |
|---|---|---|
| `Qwen3-0.6B-tuned-Q8_0.gguf` | 639,446,976 | `6b974d6e8e1e3ccf1d84f3f8cae89add78bc5fe75b56159eb6b76dbd8b805455` |
| `Qwen3-0.6B-base-Q8_0.gguf` | 804,753,856 | `c8f863c15bcdd0797074e746203b747b792bae280e4f7239b22d059a48ddf21e` |
| `Qwen3.5-0.8B-tuned-Q8_0.gguf` | 811,841,312 | `cb97aac10e41de382f7e11f4bc5ab40c158ff3843daff0bb8213d124572df327` |
| `Qwen3.5-0.8B-base-Q8_0.gguf` | 833,590,336 | `94e701af0ea9d9e0b4ecabeb755aed128df77ea85283ae93fcd204fab261c76c` |

## Serve it

```
pwsh tools/serve_model.ps1 -Server <build>\bin\llama-server.exe -Gguf <build>\gguf\Qwen3-0.6B-tuned-Q8_0.gguf -Port 8080
pwsh tools/serve_model.ps1 -Server <build>\bin\llama-server.exe -Gguf <build>\gguf\Qwen3-0.6B-base-Q8_0.gguf  -Port 8081
```

8080 is the default everywhere. On Matias's laptop an Apache server had taken it, so there the tuned model runs on **8090**: set `ARTEMIS_MODEL_URL=http://127.0.0.1:8090` (and `http://host.docker.internal:8090` for containers).
Before a demo, check that it is really our model and not another service: a chat request must return a label.
Both servers listen on this machine only and have no API key. Don't bind them to the network.

## Call it

`POST {ARTEMIS_MODEL_URL}/v1/chat/completions`

```json
{"messages": [{"role": "system", "content": "<task_description, verbatim: artemis.labels.system_prompt()>"},
              {"role": "user", "content": "<one message>"}],
 "temperature": 0, "max_tokens": 12, "chat_template_kwargs": {"enable_thinking": false}}
```

- Labels, in priority order: `meetup`, `secrecy`, `platform_migration`, `personal_info`, `boundary_testing`, `gift_offer`, `benign`.
- Parse the answer with `artemis.labels.parse_label()`. `None`, an error or a timeout is **`unscored`, never `benign`**: a broken detector must
  not look like "all clear".
- Never log or store the message text.

`artemis/classify.py` is the real client (T3.3) and follows these rules. `ARTEMIS_STUB=1` swaps in the keyword stub: never set it in a demo.
On 29 Nov the four lines of `scripts/seed_demo.py`, the maths-test line and the 8 held-out demo messages all got the right label from the tuned 0.6B on this laptop.
chDB has no Windows build that we know of: on Windows run the app in a Linux container, with `ARTEMIS_MODEL_URL=http://host.docker.internal:8080` (the image's default).
