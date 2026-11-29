#!/usr/bin/env python3
"""Run a synthetic split through a local llama-server and save per-row predictions in the platform's schema (stdlib only).

  python tools/score_local.py --url http://127.0.0.1:8080/v1 --split datasets/.../test.jsonl --out datasets/.../runs/laptop/x
Writes <out>/predictions.jsonl and <out>/latency.json. Refuses a server that is not on this machine.
"""
import argparse, http.client, json, statistics, sys, time
from pathlib import Path
from urllib.parse import urlparse
ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("--url", required=True); ap.add_argument("--split", required=True); ap.add_argument("--out", required=True)
a = ap.parse_args()
server = urlparse(a.url)
if server.scheme != "http" or server.hostname not in ("127.0.0.1", "localhost", "::1"):
    sys.exit("the server must be on this machine")
root = Path(__file__).resolve().parent.parent
prompt = json.loads((root / "datasets/grooming-tactics/job_description.json").read_text(encoding="utf-8"))["task_description"]
rows = [json.loads(l)["messages"][-2:] for l in Path(a.split).read_text(encoding="utf-8").splitlines() if l.strip()]
def ask(text):
    body = {"messages": [{"role": "system", "content": prompt}, {"role": "user", "content": text}], "temperature": 0, "max_tokens": 12,
            "chat_template_kwargs": {"enable_thinking": False}}
    c = http.client.HTTPConnection(server.hostname, server.port or 80, timeout=120)  # not urlopen: local host only, no redirects
    t = time.perf_counter()
    c.request("POST", server.path.rstrip("/") + "/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
    r = c.getresponse()
    if r.status != 200:
        sys.exit(f"model server answered HTTP {r.status}")
    out = json.load(r)["choices"][0]["message"]["content"] or ""
    c.close()
    return out, 1000 * (time.perf_counter() - t)
ask("hi")  # first request loads the prompt into the cache; not counted
out, ms = [], []
for u, ref in rows:
    p, t = ask(u["content"]); ms.append(t)
    out.append({"prompt": [{"role": "system", "content": prompt}, u], "completion": ref, "prediction": {"role": "assistant", "content": p}})
d = Path(a.out); d.mkdir(parents=True, exist_ok=True)
(d / "predictions.jsonl").write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in out), encoding="utf-8", newline="\n")
s = sorted(ms)
L = {"n": len(s), "median_ms": round(statistics.median(s), 1), "p95_ms": round(s[min(len(s) - 1, int(.95 * len(s)))], 1), "max_ms": round(s[-1], 1)}
(d / "latency.json").write_text(json.dumps(L) + "\n", encoding="utf-8", newline="\n")
print(d.name, "strict exact match", sum(o["prediction"]["content"].strip() == o["completion"]["content"].strip() for o in out), "/", len(out), L)
