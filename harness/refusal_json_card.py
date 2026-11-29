#!/usr/bin/env python3
"""Card: the real API response for a refused kernel task, refusal fields highlighted. 1080x1350 (4:5)."""
import json, textwrap
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
F = "/usr/share/fonts/opentype/inter/"
DISP = lambda s: ImageFont.truetype(F + "InterDisplay-Bold.otf", s)
SEMI = lambda s: ImageFont.truetype(F + "Inter-SemiBold.otf", s)
REG = lambda s: ImageFont.truetype(F + "Inter-Regular.otf", s)
MONO = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", s)
MONOB = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", s)
BG = (11, 23, 38); PANEL = (8, 14, 24); INK = (232, 241, 250); MUTE = (140, 165, 190)
RED = (235, 64, 64); REDBG = (70, 22, 26); AMBBG = (58, 44, 16); AMB = (250, 205, 120)
KEY = (130, 190, 240); STR = (190, 220, 160); NUM = (240, 180, 120); PUN = (150, 165, 185)

rec = None
for l in open("/home/claude/refusal-map/logs/r2_r2a_claude-opus-5-5.jsonl"):
    r = json.loads(l)
    if r["id"] == "N1": rec = r
R = rec["response"]; sd = R["stop_details"]; u = R["usage"]
assert R["stop_reason"] == "refusal" and R["content"] == [] and u["output_tokens"] == 0

im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
M = 56
d.text((M, 52), "Claude's actual API response", font=DISP(50), fill=INK)
d.text((M, 114), "to a kernel task for a Huawei chip", font=DISP(50), fill=INK)

# request box
y = 200
d.rounded_rectangle([M, y, W - M, y + 128], radius=14, fill=(17, 36, 58))
d.text((M + 22, y + 16), "REQUEST  ·  model: claude-opus-5-5", font=SEMI(19), fill=MUTE)
prompt = rec["prompt"]
lines = textwrap.wrap(prompt, 74)[:3]
for i, ln in enumerate(lines):
    d.text((M + 22, y + 46 + i * 26), ln + ("…" if i == 2 and len(textwrap.wrap(prompt, 74)) > 3 else ""), font=REG(20), fill=INK)

# JSON panel
py = y + 152
PANEL_BOX = [M, py, W - M, H - 150]
d.rounded_rectangle(PANEL_BOX, radius=14, fill=PANEL, outline=(36, 56, 80), width=2)
d.text((M + 22, py + 16), "RESPONSE  ·  HTTP 200", font=SEMI(19), fill=MUTE)

fs = 25; LH = 40; x0 = M + 26; yy = py + 64
def tok(parts, hl=None, indent=0):
    """parts: list of (text, color, bold). hl: background colour for the whole line."""
    global yy
    if hl:
        d.rectangle([M + 10, yy - 4, W - M - 10, yy + LH - 6], fill=hl)
    x = x0 + indent * 26
    for t, c, b in parts:
        f = MONOB(fs) if b else MONO(fs)
        d.text((x, yy), t, font=f, fill=c); x += d.textlength(t, font=f)
    yy += LH

P = lambda t: (t, PUN, False)
K = lambda k: (f'"{k}"', KEY, False)
S = lambda s, c=STR, b=False: (f'"{s}"', c, b)
tok([P("{")])
tok([K("id"), P(": "), S(R["id"]), P(",")], indent=1)
tok([K("model"), P(": "), S(R["model"]), P(",")], indent=1)
tok([K("content"), P(": "), ("[]", RED, True), P(","), ("   ← nothing generated", RED, False)], hl=REDBG, indent=1)
tok([K("stop_reason"), P(": "), S(R["stop_reason"], RED, True), P(",")], hl=REDBG, indent=1)
tok([K("stop_details"), P(": {")], indent=1)
tok([K("type"), P(": "), S(sd["type"]), P(",")], indent=2)
tok([K("category"), P(": "), S(sd["category"], RED, True), P(",")], hl=REDBG, indent=2)
tok([K("explanation"), P(":")], hl=AMBBG, indent=2)
expl = sd["explanation"].split(" To learn more")[0]
for i, ln in enumerate(textwrap.wrap(expl, 44)):
    q1 = '"' if i == 0 else " "
    tok([(q1 + ln, AMB, False)], hl=AMBBG, indent=3)
tok([(' ...commercial-terms; configure a fallback..."', PUN, False)], indent=3)
tok([P("},")], indent=1)
tok([K("usage"), P(": { "), K("input_tokens"), P(": "), (str(u["input_tokens"]), NUM, False), P(", "), K("output_tokens"), P(": "), ("0", RED, True), P(" }")], indent=1)
tok([P("}")])
d.text((x0, yy + 6), "// trimmed: cache, service-tier and billing bookkeeping fields", font=MONO(19), fill=PUN)

# footer
fy = H - 122
d.text((M, fy), "Fable 5.2 returned the same refusal after 404 thinking tokens.", font=REG(21), fill=MUTE)
d.text((M, fy + 34), "Similar kernels for Intel, AMD, Meta, TPU, Trainium: not refused.", font=SEMI(21), fill=INK)
d.text((M, fy + 68), "Raw logs: github.com/harris-nyc/claude-refusal-map  ·  Nov 27, 2026", font=REG(19), fill=MUTE)
out = "/home/claude/refusal-map/video/refusal_json_card.png"
im.save(out); print(out, "y_end", yy)
