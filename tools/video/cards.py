import os, pathlib
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parents[2]
OUT = pathlib.Path(os.environ.get("ARTEMIS_VIDEO_DIR", R.parent / "laptop-build/video")); OUT.mkdir(parents=True, exist_ok=True)
W, H, BG, INK, MUT, ACC, RED = 1920, 1080, "#FCFBF8", "#121A2B", "#4A5366", "#E9A23B", "#8A4F00"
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
def dark():
    im = Image.new("RGB", (W, H), INK); return im, ImageDraw.Draw(im)
im, d = dark(); d.text((140, 250), "ARTEMIS  \u00b7  DISTIL LABS TRACK", font=F(40, True), fill=ACC)
d.text((132, 360), "Grooming is a pattern,", font=F(130, True), fill="white"); d.text((132, 520), "not a message.", font=F(130, True), fill=ACC)
d.text((140, 760), "One label per message, on the device. The parent hears about patterns.", font=F(50), fill="#B9C2D3"); save(im, "title")
im, d = card(); d.text((140, 80), "The early moves look like ordinary chat", font=F(64, True), fill=INK)
for x, n, a, b, s in ((140, "19%", "of 2,095 children aged 8-17 in Germany", "experienced cybergrooming (2026 survey)", "Landesanstalt f\u00fcr Medien NRW"), (1000, "45 min", "average time to reach a high-risk situation", "on social gaming platforms", "WeProtect Global Threat Assessment 2023, Crisp data")):
    d.rounded_rectangle((x, 240, x + 780, 820), 24, fill="white", outline="#E3DFD4", width=3); d.text((x + 60, 300), n, font=F(190, True), fill="#8A4F00"); d.text((x + 60, 560), a, font=F(38), fill=INK); d.text((x + 60, 615), b, font=F(38), fill=INK); d.text((x + 60, 730), "Source: " + s, font=F(26), fill=MUT)
save(im, "stats")
SMS = "Artemis: 3 safety flags from one contact in the last 3 days - asked to meet in person; offered money, gift cards, or game currency (x2). http://127.0.0.1:3000"  # exactly what demo_offline.py prints
im, d = dark(); d.rounded_rectangle((430, 60, 1490, 960), 60, fill="#0b1220", outline="#3a475f", width=6); d.text((W / 2, 130), "Parent's phone", font=F(40), fill="#B9C2D3", anchor="mm")
d.rounded_rectangle((500, 220, 1420, 860), 40, fill="#2a3a55")
f, line, y = F(58), "", 270
for w in SMS.split():
    if d.textlength((line + " " + w).strip(), font=f) > 840: d.text((540, y), line, font=f, fill="white"); y += 82; line = w
    else: line = (line + " " + w).strip()
d.text((540, y), line, font=f, fill="white"); d.text((W / 2, 910), "the printed alert text; not sent in this demo", font=F(30), fill="#B9C2D3", anchor="mm"); save(im, "sms")
im, d = card(); d.text((140, 90), "A chat (synthetic example)", font=F(40), fill=MUT)
for i, t in enumerate(("gg!! want me to get u some vbucks for the new season", "for real ill send u a gift card tonight, just say which one", "i could pick u up after practice tmrw, its on my way")):
    y = 220 + i * 210; d.rounded_rectangle((140, y, 1560, y + 150), 36, fill="#F5F3EE"); d.text((190, y + 75), t, font=F(46), fill=INK, anchor="lm")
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
im, d = card(); d.text((140, 50), "Built with five partners", font=F(64, True), fill=INK)
for i, (t, a, b) in enumerate((("distil labs", "Synthetic data, training and scoring", "of the 0.6B classifier. Runs as a GGUF in llama.cpp."),
    ("ClickHouse (chDB)", "Runs inside the app. Stores labels, no text column.", "The alert rule is one SQL query.  artemis/store.py"),
    ("Vonage", "One SMS per contact per 3-day window.", "Signals and counts only.  artemis/alert.py"),
    ("Gradium", "Voice notes to text: cloud, optional, off by default.", "Narration: Gradium Phonon, run on this laptop."),
    ("Aikido", "Scanned the repo: 4 findings.", "2 fixed (PR 5), 2 assessed and left."))):
    x, y = 120 + (i % 2) * 870, 170 + (i // 2) * 265
    if i == 4: x = 555
    d.rounded_rectangle((x, y, x + 830, y + 235), 18, outline=ACC, width=4, fill="white")
    d.text((x + 40, y + 22), t, font=F(44, True), fill=INK); d.text((x + 40, y + 95), a, font=F(30), fill=INK); d.text((x + 40, y + 150), b, font=F(28), fill=MUT)
save(im, "sidetracks")
im, d = dark()
for k, (a, c) in enumerate((("Trained only on synthetic data.", "white"), ("Runs offline.", "white"), ("Never stores a word of the chat.", ACC))): d.text((W / 2, 260 + k * 120), a, font=F(82, True), fill=c, anchor="mm")
d.text((W / 2, 720), "github.com/sneharao/artemis", font=F(64, True), fill="white", anchor="mm")
d.text((W / 2, 830), "On old real chats (PAN-2012) it over-flags.", font=F(40), fill="#B9C2D3", anchor="mm"); save(im, "repo")
for n, a, b in (("slot_wifi", "PLACEHOLDER: scene 3", "Matias records: Wi-Fi off, model file size (610 MiB), llama-server running"),
                ("slot_demo", "PLACEHOLDER: scene 4b", "Real run of tools/demo_offline.py goes here (needs the app image)"),
                ("slot_aikido", "PLACEHOLDER: Aikido", "Dashboard screenshot by Matias")):
    im, d = card(); d.text((W / 2, 460), a, font=F(84, True), fill=RED, anchor="mm"); d.text((W / 2, 580), b, font=F(44), fill=MUT, anchor="mm"); save(im, n)
print("cards ok")
