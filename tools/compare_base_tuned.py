#!/usr/bin/env python3
"""Base vs tuned, side by side, on this machine only (stdlib, works with Wi-Fi off).

  python tools/compare_base_tuned.py [--pause 1.5] [--base URL] [--tuned URL]
Shows the 8 held-out demo messages and 3 challenge messages drawn at random (seed 7, fixed before looking at any answer).
"""
import argparse, json, os, random, shutil, sys, textwrap, time, urllib.request
from pathlib import Path
from urllib.parse import urlparse
R = Path(__file__).resolve().parent.parent
G = R / "datasets/grooming-tactics"
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--base", default=os.environ.get("ARTEMIS_BASE_MODEL_URL", "http://127.0.0.1:8081"))
ap.add_argument("--tuned", default=os.environ.get("ARTEMIS_MODEL_URL", "http://127.0.0.1:8080"))
ap.add_argument("--pause", type=float, default=0.0, help="seconds between messages, for recording")
a = ap.parse_args()
for u in (a.base, a.tuned):
    if urlparse(u).hostname not in ("127.0.0.1", "localhost", "::1"):
        sys.exit("both servers must be on this machine")
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")
if os.name == "nt":
    os.system("")  # constant empty command, no input: turns on ANSI colours in the Windows console
B, D, GR, RD, X = ("\033[1m", "\033[2m", "\033[92m", "\033[91m", "\033[0m") if sys.stdout.isatty() else ("",) * 5
prompt = json.loads((G / "job_description.json").read_text(encoding="utf-8"))["task_description"]
load = lambda p: [(m[-2]["content"], m[-1]["content"]) for m in (json.loads(l)["messages"] for l in p.read_text(encoding="utf-8").splitlines() if l.strip())]
hold, chal = load(G / "runs/test-full-1/demo-holdout.jsonl"), load(G / "challenge/challenge.jsonl")
rows = [("held out", *r) for r in hold] + [("challenge", *r) for r in random.Random(7).sample(chal, 3)]
def ask(url, text):
    if not url.startswith(("http://", "https://")):  # urlopen would also read file:// and others
        raise SystemExit(f"model URL must start with http:// or https://: {url}")
    body = {"messages": [{"role": "system", "content": prompt}, {"role": "user", "content": text}], "temperature": 0, "max_tokens": 12,
            "chat_template_kwargs": {"enable_thinking": False}}
    t = time.perf_counter()
    with urllib.request.urlopen(urllib.request.Request(url + "/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"}), timeout=60) as r:
        out = json.load(r)["choices"][0]["message"]["content"].strip()
    return out.splitlines()[0][:22] if out else "(empty)", 1000 * (time.perf_counter() - t)
for u in (a.base, a.tuned):
    ask(u, "hi")  # warm up: loads the prompt into the cache
w = min(shutil.get_terminal_size((118, 40)).columns, 118)
print(f"\n{B}Artemis: stock Qwen3-0.6B vs our tuned Qwen3-0.6B{X}   both on this laptop, no cloud\n")
score = {"held out": [0, 0, 0], "challenge": [0, 0, 0]}
ms = []
for kind, text, ref in rows:
    (b, tb), (t, tt) = ask(a.base, text), ask(a.tuned, text)
    s = score[kind]; s[2] += 1; s[0] += b == ref; s[1] += t == ref; ms.append(tt)
    mark = lambda p: (f"{GR}✓ " if p == ref else f"{RD}✗ ") + f"{p:22s}{X}"
    print("\n".join(textwrap.wrap(text, w - 4, initial_indent="  ", subsequent_indent="  ")))
    print(f"    {D}{kind}, correct:{X} {B}{ref}{X}")
    print(f"    base {mark(b)} {tb:4.0f} ms     tuned {mark(t)} {tt:4.0f} ms\n", flush=True)
    time.sleep(a.pause)
h, c = score["held out"], score["challenge"]
print(f"{B}Held-out messages:     base {h[0]}/{h[2]}   tuned {h[1]}/{h[2]}{X}")
print(f"{B}Random challenge rows: base {c[0]}/{c[2]}   tuned {c[1]}/{c[2]}{X}")
print(f"tuned median {sorted(ms)[len(ms) // 2]:.0f} ms per message")
for name, f in (("Full test set", "test"), ("Full challenge set", "challenge")):
    n = {}
    for m in ("base", "tuned"):
        p = G / f"runs/laptop/Qwen3-0.6B-{m}-{f}/predictions.jsonl"
        if p.exists():
            o = [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines()]
            n[m] = f"{sum(x['prediction']['content'].strip() == x['completion']['content'].strip() for x in o)}/{len(o)}"
    if len(n) == 2:
        print(f"{D}{name}, saved laptop run: base {n['base']}, tuned {n['tuned']}{X}")
print(f"{D}Synthetic messages. Not a measure of real chats.{X}\n")
