import os, pathlib
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(os.environ.get("ARTEMIS_VIDEO_DIR", R.parent / "laptop-build/video")); OUT.mkdir(parents=True, exist_ok=True)
W, H, BG, INK, MUT, ACC, RED = 1920, 1080, "#fcfcfb", "#0b0b0b", "#52514e", "#2a78d6", "#eb6834"
F = lambda s, b=False, m=False: ImageFont.truetype("C:/Windows/Fonts/" + ("consola.ttf" if m else "segoeuib.ttf" if b else "segoeui.ttf"), s)
def card():
    im = Image.new("RGB", (W, H), BG); return im, ImageDraw.Draw(im)
def save(im, n): im.save(OUT / f"{n}.png")
def box(d, x, y, w, h, lines, col=ACC, fs=34):
    d.rounded_rectangle((x, y, x + w, y + h), 18, outline=col, width=4, fill="white")
    ty = y + h / 2 - len(lines) * (fs + 10) / 2
    for i, l in enumerate(lines):
        f = F(fs, i == 0); d.text((x + w / 2, ty + i * (fs + 10)), l, font=f, fill=INK if i == 0 else MUT, anchor="ma")
def arrow(d, x1, y1, x2, y2):
    d.line((x1, y1, x2, y2), fill=MUT, width=5)
    dx, dy = (x2 > x1) - (x2 < x1), (y2 > y1) - (y2 < y1)
    d.polygon([(x2, y2), (x2 - 22 * dx - 12 * dy, y2 - 22 * dy - 12 * dx), (x2 - 22 * dx + 12 * dy, y2 - 22 * dy + 12 * dx)], fill=MUT)
im, d = card(); d.text((140, 330), "Artemis", font=F(170, True), fill=INK)
d.text((146, 560), "On-device grooming-tactic detection.", font=F(62), fill=INK)
d.text((146, 650), "The model reads the messages so nobody else has to.", font=F(62), fill=MUT); save(im, "title")
im, d = card(); d.text((140, 90), "A chat (synthetic example)", font=F(40), fill=MUT)
for i, t in enumerate(("gg!! want me to get u some vbucks for the new season", "for real ill send u a gift card tonight, just say which one", "i could pick u up after practice tmrw, its on my way")):
    y = 220 + i * 210; d.rounded_rectangle((140, y, 1560, y + 150), 36, fill="#e9eef6"); d.text((190, y + 75), t, font=F(46), fill=INK, anchor="lm")
d.text((140, 880), "No single message looks alarming.", font=F(50, True), fill=RED); save(im, "chat")
im, d = card(); d.text((140, 60), "Everything on the child's device", font=F(56, True), fill=INK)
box(d, 120, 240, 440, 220, ["Message", "held in memory only"]); arrow(d, 560, 350, 700, 350)
box(d, 700, 240, 520, 220, ["Tuned Qwen3, Q8_0", "llama.cpp, no internet", "one of 7 labels"]); arrow(d, 1220, 350, 1360, 350)
box(d, 1360, 240, 440, 220, ["chDB", "time, contact id,", "saved or not, label"]); arrow(d, 1580, 460, 1580, 600)
box(d, 1280, 600, 520, 220, ["SQL rule, 3 days", "per contact"]); arrow(d, 1280, 710, 1120, 710)
box(d, 600, 600, 520, 220, ["One SMS to the parent", "tactics and counts,", "never the text"], RED); save(im, "architecture")
for n, src, cap in (("chart", "base_tuned_teacher", None), ("curve", "learning_curve", "More synthetic messages, better model: Qwen3-0.6B, platform scores")):
    im, d = card(); p = Image.open(R / f"docs/demo/{src}.png").convert("RGB"); k = min(1760 / p.width, 820 / p.height); p = p.resize((int(p.width * k), int(p.height * k)))
    d.text((80, 50), cap or "Base, tuned and teacher: exact match", font=F(52, True), fill=INK); im.paste(p, ((W - p.width) // 2, 150)); save(im, n)
im, d = card(); d.text((140, 60), "Side tracks", font=F(64, True), fill=INK)
for i, (t, a, b) in enumerate((("ClickHouse (chDB)", "Runs inside the app. Stores labels, no text column.", "The alert rule is one SQL query.  artemis/store.py"),
    ("Vonage", "One SMS per contact per 3-day window.", "Tactics and counts only.  artemis/alert.py"),
    ("Aikido", "Scanned the repo: 4 findings.", "2 fixed (PR 5), 2 assessed and left."),
    ("Gradium", "Voice notes to text: cloud, optional, off by default.", "Draft voice-over: Phonon, run on this laptop."))):
    x, y = 120 + (i % 2) * 870, 220 + (i // 2) * 350; d.rounded_rectangle((x, y, x + 830, y + 300), 18, outline=ACC, width=4, fill="white")
    d.text((x + 40, y + 35), t, font=F(48, True), fill=INK); d.text((x + 40, y + 130), a, font=F(32), fill=INK); d.text((x + 40, y + 190), b, font=F(30), fill=MUT)
save(im, "sidetracks")
im, d = card(); d.text((W / 2, 420), "github.com/sneharao/artemis", font=F(84, True), fill=ACC, anchor="mm")
d.text((W / 2, 540), "Trained on synthetic messages. On old real chats (PAN-2012) it over-flags.", font=F(44), fill=MUT, anchor="mm"); save(im, "repo")
for n, a, b in (("slot_wifi", "PLACEHOLDER: scene 3", "Matias records: Wi-Fi off, model file size (610 MiB), llama-server running"),
                ("slot_demo", "PLACEHOLDER: scene 4b", "Real run of tools/demo_offline.py goes here (needs the app image)"),
                ("slot_aikido", "PLACEHOLDER: Aikido", "Dashboard screenshot by Matias")):
    im, d = card(); d.text((W / 2, 460), a, font=F(84, True), fill=RED, anchor="mm"); d.text((W / 2, 580), b, font=F(44), fill=MUT, anchor="mm"); save(im, n)
print("cards ok")
