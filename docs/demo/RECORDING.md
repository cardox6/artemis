# Recording the 2-minute video

Published: https://www.loom.com/share/633df8e083c441e4a448848af714ffe8 (1:53).

The narration and timing are in [`SCRIPT.md`](SCRIPT.md).

Run everything from the repo root in PowerShell 7, with a large font. `$L` is the build folder.

## Before recording

```powershell
$L = "..\laptop-build"
$env:ARTEMIS_MODEL_URL = 'http://127.0.0.1:8090'          # this laptop: 8080 was taken; elsewhere leave it out and use -Port 8080
# two windows, left running (skip if they already answer)
pwsh tools/serve_model.ps1 -Server $L\bin\llama-server.exe -Gguf $L\gguf\Qwen3-0.6B-tuned-Q8_0.gguf -Port 8090
pwsh tools/serve_model.ps1 -Server $L\bin\llama-server.exe -Gguf $L\gguf\Qwen3-0.6B-base-Q8_0.gguf -Port 8081
# both must answer with status ok
Invoke-RestMethod http://127.0.0.1:8090/health; Invoke-RestMethod http://127.0.0.1:8081/health
```

Plug the laptop in and close other programs: the model runs on the CPU, so anything else slows it down.

## On camera

| Time | Show | Command |
|---|---|---|
| 0:00 | the problem, one line; then the model file's size (610 MB) | `Get-Item $L\gguf\Qwen3-0.6B-tuned-Q8_0.gguf \| Select Name,Length` |
| 0:20 | **turn Wi-Fi off**, and show the network icon | |
| 0:25 | base vs tuned on held-out messages, live | `$env:PYTHONUTF8=1; python tools/compare_base_tuned.py --pause 1` |
| 1:00 | the app: queue, model, chDB, 3-day rule, SMS text printed (not sent) | `docker run --rm -e ARTEMIS_MODEL_URL=http://host.docker.internal:8090 -v ${PWD}:/work artemis-app python -u tools/demo_offline.py --short --pause 1.2` |
| 1:30 | `base_tuned_teacher.png`, then `learning_curve.png` | |
| 1:50 | limits, one line: synthetic data, no real chats, not yet read by people | |

The Docker step needs the `artemis-app` image (`docker build -t artemis-app tools/app-docker`), built while online.

## Say it accurately

- "2 of 8 to 8 of 8 on held-out messages" is true for this sample. Say the full numbers too: 78 to 218 of 231 on the test set, and
  31 to 54 of 72 on the challenge set (0.6B). The teacher gets 68 of 72.
- The held-out messages were drawn at random from rows three AI reviewers agreed on, so they are on the easy side.
- The 3 challenge messages are random (seed 7) and the tuned model gets one wrong. Keep it in: it is a false alarm, the kind we care about.
- Don't say "works on real grooming chats": that has not been measured.
- Speed: quote what the screen shows. Under load it was 270 to 490 ms per message, not the 35 ms in older notes.

## Building the draft video (Windows)

Needs ffmpeg on the path, Pillow, and both model servers. Output goes to `..\laptop-build\video` (or `ARTEMIS_VIDEO_DIR`); never commit it.
Cards with "PLACEHOLDER" are shots still to record. The narration is in `tools/video/script.json`: numbers in it must match the run on screen.

```powershell
python tools/video/cards.py
python tools/video/pipeline.py               # scene 2, animated; also pipeline.gif
pwsh tools/video/tts_sapi.ps1                # Windows voice; or put your own vo_1.wav, vo_2.wav, vo_3.wav, vo_4a.wav ... in the folder
pwsh tools/video/capture.ps1 -Name compare -Cmd "python tools/compare_base_tuned.py --pause 0.7" -Seconds 42
pwsh tools/video/capture.ps1 -Name demo -Cmd 'docker run --rm -v ${PWD}:/work artemis-app python -u tools/demo_offline.py --short --pause 1.2' -Seconds 22
python tools/video/build.py                  # artemis-demo-draft.mp4, stops if it would pass 2:00
```

To replace a placeholder, put `take_wifi.mp4` in the folder and change `slot_wifi` in `script.json` to `take_wifi`.
