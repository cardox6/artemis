import json, os, pathlib, re, subprocess
R = pathlib.Path(__file__).resolve().parents[2]
V = pathlib.Path(os.environ.get("ARTEMIS_VIDEO_DIR", R.parent / "laptop-build/video")); V.mkdir(parents=True, exist_ok=True)
SLOT = {"1": 12.6, "2": 14.5, "3": 5.5, "4a": 23.5, "4b": 11.5, "5a": 24, "5b": 21.2, "6": 5}  # seconds
run = lambda *a: subprocess.run(a, check=True, cwd=V)
dur = lambda f: float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(V / f)]))
if sum(SLOT.values()) > 120:
    raise SystemExit(f"scene slots add up to {sum(SLOT.values())} s, more than 120 s")
S = json.loads((pathlib.Path(__file__).parent / "script.json").read_text(encoding="utf-8-sig")); t, ev, parts = 0.0, [], []
ts = lambda x: f"{int(x // 3600)}:{int(x // 60) % 60:02d}:{x % 60:05.2f}"
for s in S:
    i, n = s["id"], SLOT[s["id"]]; a = dur(f"vo_{i}.wav")
    if a > n:
        raise SystemExit(f"voice-over for {i} is {a:.1f} s, longer than its {n} s slot")
    vis = []
    for k, v in enumerate(s["v"]):
        d = n / len(s["v"]); d = d if i != "4b" else (n - 5.2 if k == 0 else 5.2); src = V / f"{v}.mp4"; out = f"seg_{i}_{k}.mp4"
        vf = "fps=30,format=yuv420p" if not v.startswith("take_") else "scale=1920:1000:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:0:0x0c0c0c,fps=30,format=yuv420p"
        pre = ["-stream_loop", "0", "-i", str(src)] if src.exists() else ["-loop", "1", "-t", str(d), "-i", f"{v}.png"]
        if src.exists(): vf += f",tpad=stop_mode=clone:stop_duration=60"
        run("ffmpeg", "-v", "error", "-y", *pre, "-t", str(d), "-vf", vf, "-c:v", "libx264", "-crf", "20", out); vis.append(out)
    (V / "l.txt").write_text("".join(f"file '{x}'\n" for x in vis))
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", "l.txt", "-i", f"vo_{i}.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-af", "loudnorm=I=-16:TP=-1.5,apad", "-ar", "44100", "-ac", "2", "-c:a", "aac", "-t", str(n), f"scene_{i}.mp4")
    sent = re.split(r"(?<=[.:]) ", s["t"]); L = sum(map(len, sent)); x = t
    for q in sent:
        e = x + a * len(q) / L; ev.append(f"Dialogue: 0,{ts(x)},{ts(e)},D,,0,0,0,,{q}"); x = e
    t += n; parts.append(f"file 'scene_{i}.mp4'\n")
(V / "all.txt").write_text("".join(parts))
(V / "subs.ass").write_text("[Script Info]\nPlayResX: 1920\nPlayResY: 1080\n[V4+ Styles]\nFormat: Name,Fontname,Fontsize,PrimaryColour,OutlineColour,BackColour,BorderStyle,Outline,Shadow,Alignment,MarginL,MarginR,MarginV\nStyle: D,Segoe UI,44,&H00FFFFFF,&H00000000,&H00000000,3,8,0,2,100,100,24\n[Events]\nFormat: Layer,Start,End,Style,Name,MarginL,MarginR,MarginV,Effect,Text\n" + "\n".join(ev) + "\n", encoding="utf-8")
run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-i", "all.txt", "-vf", "subtitles=subs.ass", "-c:v", "libx264", "-crf", "20", "-c:a", "copy", "artemis-demo-draft.mp4")
print("draft", dur("artemis-demo-draft.mp4"))
