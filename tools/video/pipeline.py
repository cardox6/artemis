import pathlib, os, subprocess, math
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(os.environ.get("ARTEMIS_VIDEO_DIR", R.parent / "laptop-build/video")); OUT.mkdir(parents=True, exist_ok=True)
W, H, FPS, T = 1920, 1080, 30, 14.5
INK, MUT, ACC, GRN, ORG, BG, GRY = "#0b0b0b", "#52514e", "#2a78d6", "#1a7f5a", "#eb6834", "#fcfcfb", "#d6d5cf"
F = lambda s, b=False: ImageFont.truetype("C:/Windows/Fonts/" + ("segoeuib.ttf" if b else "segoeui.ttf"), s)
BOX = {  # name: (x, y, w, h, lines, colour, appears at second)
 "data": (150, 190, 380, 150, ["Synthetic messages", "GLM 5.3 writes and judges"], ACC, 0.4),
 "train": (640, 190, 380, 150, ["distil labs", "trains Qwen3 (LoRA)"], ACC, 1.2),
 "quant": (1130, 190, 460, 150, ["Merge, Q8_0, GGUF", "610 MB file, on this laptop"], ACC, 2.0),
 "msg": (60, 590, 260, 150, ["Telegram / replay", "text in memory only"], GRN, 3.2),
 "queue": (375, 590, 230, 150, ["Scheduler", "queue"], GRN, 4.4),
 "llm": (660, 590, 330, 150, ["Tuned Qwen3", "llama.cpp, one label"], GRN, 5.2),
 "chdb": (1045, 590, 320, 150, ["ClickHouse (chDB)", "label row, no text"], GRN, 6.6),
 "sql": (1420, 590, 420, 150, ["SQL rule, 3 days", "per contact"], GRN, 8.0),
 "sms": (1420, 850, 420, 110, ["Vonage SMS to the parent", "tactics and counts"], ORG, 9.4),
 "dash": (1045, 850, 320, 110, ["Parent dashboard", "counts only"], GRN, 9.9),
 "gradium": (60, 850, 420, 110, ["Voice notes: Gradium", "cloud, off by default"], ORG, 11.0)}
EDGE = [("data", "train", 1.2, 0), ("train", "quant", 2.0, 0), ("quant", "llm", 5.2, 1), ("msg", "queue", 4.4, 0), ("queue", "llm", 5.2, 0), ("llm", "chdb", 6.6, 0), ("chdb", "sql", 8.0, 0), ("sql", "sms", 9.4, 1), ("chdb", "dash", 9.9, 1), ("gradium", "msg", 11.0, 2)]
def ends(a, b):
    ax, ay, aw, ah = BOX[a][:4]; bx, by, bw, bh = BOX[b][:4]
    if ax + aw <= bx and abs(ay - by) < 5: return (ax + aw, ay + ah // 2), (bx, by + bh // 2)
    if (a, b) == ("quant", "llm"): return (ax + 230, ay + ah), (bx + 160, by)
    x = bx + bw // 2 if a != "gradium" else ax + 130
    if a == "gradium": return (x, ay), (x, by + bh)
    return (ax + aw // 2 if a != "chdb" else ax + aw // 2, ay + ah), (bx + bw // 2, by)
def dashed(d, p, q, col):
    n = math.dist(p, q); k = 0
    while k < n:
        e = min(k + 12, n); f = lambda s: (p[0] + (q[0] - p[0]) * s / n, p[1] + (q[1] - p[1]) * s / n); d.line((*f(k), *f(e)), fill=col, width=4); k += 22
def head(d, p, q, col):
    a = math.atan2(q[1] - p[1], q[0] - p[0])
    d.polygon([q] + [(q[0] - 20 * math.cos(a + s), q[1] - 20 * math.sin(a + s)) for s in (.45, -.45)], fill=col)
def draw(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.text((60, 40), "Artemis: pipeline", font=F(56, True), fill=INK)
    d.text((150, 120), "Once, online: train the model", font=F(30), fill=MUT); d.text((60, 520), "On the device. Orange boxes are cloud calls", font=F(30), fill=MUT)
    for a, b, at, kind in EDGE:
        if t < at: continue
        p, q = ends(a, b); col = GRY if kind != 2 else ORG
        if kind == 2: dashed(d, p, q, ORG)
        else: d.line((*p, *q), fill=MUT, width=4)
        head(d, p, q, MUT if kind != 2 else ORG)
        if kind != 2: s = ((t - at) * 0.7) % 1; d.ellipse((p[0] + (q[0] - p[0]) * s - 11, p[1] + (q[1] - p[1]) * s - 11, p[0] + (q[0] - p[0]) * s + 11, p[1] + (q[1] - p[1]) * s + 11), fill=ORG)
    for n, (x, y, w, h, L, col, at) in BOX.items():
        if t < at: continue
        k = min(1, (t - at) / .35); g = int(14 * (1 - k)); fill = "white" if t - at > .35 else "#eef3fa"
        d.rounded_rectangle((x + g, y + g, x + w - g, y + h - g), 16, outline=col, width=4, fill=fill)
        if k >= 1:
            d.text((x + w / 2, y + h / 2 - 26), L[0], font=F(28, True), fill=INK, anchor="mm"); d.text((x + w / 2, y + h / 2 + 22), L[1], font=F(25), fill=MUT, anchor="mm")
    return im
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", str(OUT / "architecture.mp4")], stdin=subprocess.PIPE)
for i in range(int(T * FPS)): p.stdin.write(draw(i / FPS).tobytes())
p.stdin.close(); p.wait()
fr = []
for k in range(0, 48):
    s = draw(k * 0.3 if k < 47 else T).resize((960, 540)); fr.append(s)
fr[0].save(OUT / "pipeline.gif", save_all=True, append_images=fr[1:], duration=300, loop=0, optimize=True)
fr[-1].save(OUT / "pipeline.png"); draw(T).save(OUT / "pipeline_full.png")
print("ok", (OUT / "pipeline.gif").stat().st_size)
