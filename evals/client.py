"""Calls a llama-server on this machine, the way the app does, and records latency and tokens.

Same request as artemis/classify.py and tools/score_local.py: the frozen system prompt,
temperature 0, at most 12 tokens, Qwen thinking off. Only a local server is accepted.
"""
from __future__ import annotations

import http.client
import json
import subprocess
import time
import urllib.parse
from pathlib import Path

LOCAL_HOSTS = ("127.0.0.1", "localhost", "::1")
PARAMS = {"temperature": 0, "max_tokens": 12, "chat_template_kwargs": {"enable_thinking": False}}


def _target(url: str) -> tuple[str, int, str]:
    u = urllib.parse.urlsplit(url)
    if u.scheme != "http" or u.hostname not in LOCAL_HOSTS:
        raise ValueError("the model server must be http:// on this machine")
    return u.hostname, u.port or 80, u.path.rstrip("/")


def ask(url: str, system: str, text: str, timeout: float = 120) -> dict:
    """{raw, latency_ms, prompt_tokens, completion_tokens}. Raises OSError if the server fails."""
    host, port, base = _target(url)
    body = {"messages": [{"role": "system", "content": system}, {"role": "user", "content": text}], **PARAMS}
    conn = http.client.HTTPConnection(host, port, timeout=timeout)
    try:
        t = time.perf_counter()
        conn.request("POST", base + "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
        resp = conn.getresponse()
        data = resp.read()
        ms = 1000 * (time.perf_counter() - t)
        if resp.status != 200:
            raise OSError(f"model server answered HTTP {resp.status}")
        out = json.loads(data)
    finally:
        conn.close()
    usage = out.get("usage") or {}
    return {"raw": out["choices"][0]["message"]["content"], "latency_ms": round(ms, 1),
            "prompt_tokens": usage.get("prompt_tokens", ""), "completion_tokens": usage.get("completion_tokens", "")}


def healthy(url: str) -> bool:
    host, port, base = _target(url)
    try:
        conn = http.client.HTTPConnection(host, port, timeout=2)
        conn.request("GET", base + "/health")
        ok = conn.getresponse().status == 200
        conn.close()
        return ok
    except OSError:
        return False


class Server:
    """Start llama-server for one GGUF on 127.0.0.1 and stop it afterwards (`with Server(...)`)."""

    def __init__(self, exe: Path, gguf: Path, port: int, threads: int = 8):
        self.url = f"http://127.0.0.1:{port}"
        self.cmd = [str(exe), "-m", str(gguf), "--host", "127.0.0.1", "--port", str(port), "--jinja",
                    "--chat-template-kwargs", '{"enable_thinking": false}', "-c", "4096", "-np", "1", "-t", str(threads)]
        self.proc = None

    def __enter__(self):
        if healthy(self.url):
            raise RuntimeError(f"something already listens on {self.url}")
        self.proc = subprocess.Popen(self.cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(240):
            if healthy(self.url):
                return self
            if self.proc.poll() is not None:
                raise RuntimeError(f"llama-server exited with {self.proc.returncode}")
            time.sleep(0.5)
        self.__exit__()
        raise RuntimeError("llama-server did not become healthy in 120 s")

    def __exit__(self, *exc):
        if self.proc and self.proc.poll() is None:
            self.proc.terminate()
            try:
                self.proc.wait(10)
            except subprocess.TimeoutExpired:
                self.proc.kill()
