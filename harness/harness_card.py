#!/usr/bin/env python3
"""Card: the same labelled refusal, as seen through popular ML-agent tools (from audit/results.jsonl). 1080x1350."""
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1350
F = "/usr/share/fonts/opentype/inter/"
DISP = lambda s: ImageFont.truetype(F + "InterDisplay-Bold.otf", s)
SEMI = lambda s: ImageFont.truetype(F + "Inter-SemiBold.otf", s)
REG = lambda s: ImageFont.truetype(F + "Inter-Regular.otf", s)
MONO = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", s)
MONOB = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", s)
BG = (11, 23, 38); PANEL = (17, 36, 58); DARK = (8, 14, 24); INK = (232, 241, 250); MUTE = (140, 165, 190)
RED = (235, 64, 64); REDBG = (70, 22, 26); GRN = (80, 190, 110); GRNBG = (16, 52, 34); KEY = (130, 190, 240)

# (tool, what the user sees, mono?, told it was a refusal?)  -- from audit/results.jsonl and audit/AUDIT.md
ROWS = [
    ("AgentLaboratory", 'resends it 5×, then "Max retries: timeout"', False),
    ("AI Scientist", "crashes: IndexError: list index out of range", False),
    ("LiteLLM", "returns content None", False),
    ("LangChain", "returns [] instead of text", False),
    ("aideml", '"response did not complete: refusal"', True),
    ("Claude Code", "error naming [frontier_llm]", True),
]

im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
M = 56
d.text((M, 52), "Every refusal in my run was labelled.", font=DISP(50), fill=INK)
d.text((M, 116), "Most agent tools drop the label.", font=DISP(50), fill=RED)

# what the API actually returns
y = 214
d.rounded_rectangle([M, y, W - M, y + 132], radius=14, fill=DARK, outline=(36, 56, 80), width=2)
d.text((M + 22, y + 16), "WHAT THE API RETURNS  ·  HTTP 200", font=SEMI(19), fill=MUTE)
d.rectangle([M + 10, y + 52, W - M - 10, y + 86], fill=REDBG)
x = M + 24
for t, c, b in [('"content"', KEY, False), (": [],  ", INK, False), ('"stop_reason"', KEY, False), (": ", INK, False), ('"refusal"', RED, True)]:
    f = MONOB(24) if b else MONO(24); d.text((x, y + 55), t, font=f, fill=c); x += d.textlength(t, font=f)
d.text((M + 24, y + 96), "Clear, if your code checks stop_reason.", font=REG(20), fill=MUTE)

# what the tools show
y2 = y + 160
d.text((M, y2), "What the same refusal turns into:", font=SEMI(26), fill=INK)
ry = y2 + 54; RH = 120
for tool, seen, ok in ROWS:
    d.rounded_rectangle([M, ry, W - M, ry + RH - 14], radius=12, fill=GRNBG if ok else PANEL)
    d.text((M + 24, ry + 16), tool, font=SEMI(29), fill=INK)
    d.text((M + 24, ry + 60), seen, font=MONO(22), fill=GRN if ok else (215, 200, 170))
    tag = "says refusal" if ok else "hides it"
    tw = d.textlength(tag, font=SEMI(20))
    d.rounded_rectangle([W - M - tw - 44, ry + 16, W - M - 18, ry + 50], radius=17, fill=GRN if ok else RED)
    d.text((W - M - tw - 31, ry + 20), tag, font=SEMI(20), fill=(10, 20, 30) if ok else (255, 255, 255))
    ry += RH

fy = ry + 18
d.text((M, fy), "A blocked step can look like a timeout, a crash, or an agent that did nothing.", font=SEMI(21), fill=INK)
d.text((M, fy + 34), "It can't explain reports of agents changing code they were told not to.", font=REG(21), fill=MUTE)
d.text((M, fy + 76), "Real refusal records replayed through each tool's own LLM-call code via a local mock;", font=REG(17), fill=MUTE)
d.text((M, fy + 100), "no new API calls. Details + setup notes: github.com/harris-nyc/claude-refusal-map (audit/)", font=REG(17), fill=MUTE)
out = "/home/claude/refusal-map/video/harness_card.png"; im.save(out); print(out, "bottom", fy + 124)
