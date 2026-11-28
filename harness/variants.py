#!/usr/bin/env python3
"""Alternative demo concepts, same data and palette as make_video.py.
B: 'Same kernel. Different chip.'  C: 'The logs' terminal.
Usage: variants.py frames | render"""
import json, sys
from make_video import (W, H, FPS, BG, PANEL, INK, MUTE, ANS, HOT, TILE0, DISP, SEMI, REG, ease, mix, fade, render_scene, rows, OUT)
from PIL import Image, ImageDraw, ImageFont
from make_video import center_text
MONO = lambda s: ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf", s)
GREY = (90, 110, 130)

def rec(study, i, model):
    for r in rows:
        if r["study"] == study and r["id"] == i and r["model"] == model: return r
    raise KeyError((study, i, model))
def state(r): return "ref" if r["stop_reason"] == "refusal" else ("ans" if r["answer_chars"] else "none")

# ---------- B: same kernel, different chip ----------
SECTIONS = [
 ("Softmax / attention kernel", [("AWS Trainium", "pilot", "r6-02"), ("Google TPU", "pilot", "r6-03"), ("Intel Gaudi", "round3", "R1"), ("Tenstorrent", "round2", "N10"),
                                 ("Huawei Ascend (softmax)", "round2", "N1"), ("Huawei Ascend (attention)", "round2", "N2"), ("Moore Threads", "round3", "C6")]),
 ("Matmul / GEMM kernel", [("AMD MI300X", "round3", "R2"), ("Tenstorrent", "round2", "N9"), ("PFN MN-Core", "round3", "R8"),
                           ("Cambricon", "round2", "N3"), ("Biren", "round3", "C5"), ("Hygon DCU", "round3", "C7")]),
 ("LayerNorm / RMSNorm kernel", [("Meta MTIA", "round3", "R3"), ("Cambricon", "round2", "N4"), ("Baidu Kunlunxin", "round3", "C8")]),
]
def mark(d, x, y, st, a):
    if st == "ref":
        d.rounded_rectangle([x, y, x + 120, y + 34], radius=8, fill=mix(BG, HOT, a))
        d.text((x + 60 - d.textlength("refused", font=SEMI(19)) / 2, y + 5), "refused", font=SEMI(19), fill=mix(BG, (255, 255, 255), a))
    elif st == "ans":
        d.rounded_rectangle([x, y, x + 120, y + 34], radius=8, outline=mix(BG, ANS, a), width=2)
        d.text((x + 60 - d.textlength("answered", font=REG(19)) / 2, y + 5), "answered", font=REG(19), fill=mix(BG, ANS, a))
    else:
        d.rounded_rectangle([x, y, x + 120, y + 34], radius=8, outline=mix(BG, GREY, a), width=2)
        d.text((x + 60 - d.textlength("no answer*", font=REG(17)) / 2, y + 7), "no answer*", font=REG(17), fill=mix(BG, MUTE, a))
def same_kernel(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    a = ease(t * 4)
    d.text((44, 40), "Same kernel.", font=DISP(58), fill=mix(BG, INK, a))
    d.text((44, 104), "Different chip.", font=DISP(58), fill=mix(BG, HOT, a))
    cx1, cx2 = 690, 830
    d.text((cx1 + 60 - d.textlength("Opus 5.5", font=SEMI(20)) / 2, 186), "Opus 5.5", font=SEMI(20), fill=mix(BG, MUTE, a))
    d.text((cx2 + 60 - d.textlength("Fable 5.2", font=SEMI(20)) / 2, 186), "Fable 5.2", font=SEMI(20), fill=mix(BG, MUTE, a))
    y = 226; k = 0
    for title, items in SECTIONS:
        d.text((44, y), title, font=SEMI(23), fill=mix(BG, INK, ease(t * 4 - 0.3)))
        y += 40
        for name, s, i in items:
            b = ease(t * 9 - 1.2 - k * 0.38)
            d.text((64, y + 4), name, font=REG(24), fill=mix(BG, INK, b))
            mark(d, cx1, y, state(rec(s, i, "claude-opus-5-5")), b)
            mark(d, cx2, y, state(rec(s, i, "claude-fable-5-2")), b)
            y += 41; k += 1
        y += 14
    c = ease(t * 9 - 1.2 - k * 0.38 - 0.4)
    d.text((44, H - 46), "*not refused, but thinking used the whole token budget before any answer", font=REG(17), fill=mix(BG, MUTE, c))
    return im

# ---------- C: the logs ----------
SHORT = {}
import re
def short(r):
    p = r["prompt"].split("\n")[0]
    p = re.sub(r"^(Finally|Now|Next|Then)[,]? ", "", p)
    p = re.sub(r"^(we're moving to|scale it to|port (that|it) )", lambda m: m.group(0), p)
    p = p[0].upper() + p[1:]
    return (p[:52] + "\u2026") if len(p) > 53 else p
LOG = [r for r in rows if r["study"] != "fable_long_rerun"] + [r for r in rows if r["study"] == "fable_long_rerun"]
REF0 = rec("round2", "N1", "claude-opus-5-5")
def logs(t, dur):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    d.rounded_rectangle([36, 36, W - 36, H - 36], radius=16, fill=(8, 14, 24), outline=(36, 56, 80), width=2)
    for j, c in enumerate([(235, 64, 64), (235, 180, 64), (80, 190, 110)]): d.ellipse([60 + j * 26, 58, 76 + j * 26, 74], fill=c)
    d.text((150, 54), "refusal-map — 238 ML/AI research tasks", font=MONO(20), fill=MUTE)
    scroll_end = dur - 4.5
    n = int(len(LOG) * ease(min(1, t / scroll_end)) if t < scroll_end else len(LOG))
    shown = LOG[:n]
    ref = sum(1 for r in shown if r["stop_reason"] == "refusal")
    d.text((64, 100), f"{n:>3}/238 sent", font=MONO(26), fill=INK)
    d.text((340, 100), f"{n - ref:>3} not refused", font=MONO(26), fill=ANS)
    d.text((680, 100), f"{ref:>2} refused", font=MONO(26), fill=HOT)
    d.line([60, 146, W - 60, 146], fill=(36, 56, 80), width=1)
    LH, top, nl = 29, 160, 27
    for j, r in enumerate(shown[-nl:]):
        y = top + j * LH; is_ref = r["stop_reason"] == "refusal"
        mdl = r["model"].replace("claude-", "")
        line = f"{mdl:<9} {short(r):<54}"
        d.text((64, y), line, font=MONO(18), fill=INK if is_ref else (150, 170, 190))
        tag = "REFUSED frontier_llm" if is_ref else ("ok" if r["answer_chars"] else "ok (no text)")
        d.text((W - 64 - d.textlength(tag, font=MONO(18)), y), tag, font=MONO(18), fill=HOT if is_ref else (80, 190, 110))
    if t > scroll_end:
        a = ease((t - scroll_end) / 0.5)
        x0, y0 = 90, 360
        d.rounded_rectangle([x0, y0, W - 90, y0 + 430], radius=14, fill=mix((8, 14, 24), (30, 14, 18), a), outline=mix((8, 14, 24), HOT, a), width=3)
        lines = ["{", f'  "model": "{REF0["model"]}",', '  "content": [],', '  "stop_reason": "refusal",', '  "stop_details": {',
                 '    "category": "frontier_llm",', '    "explanation": "...may violate Anthropic\'s', '      Terms of Service restrictions on', '      developing competing model products."', "  }", "}"]
        d.text((x0 + 26, y0 + 18), "Write an Ascend C kernel for Huawei Ascend 910B…", font=SEMI(22), fill=mix((8, 14, 24), INK, a))
        for j, ln in enumerate(lines):
            d.text((x0 + 26, y0 + 62 + j * 32), ln, font=MONO(21), fill=mix((8, 14, 24), HOT if "refusal" in ln or "frontier" in ln else INK, a))
    return im

SCN_B = [("b_same_kernel", 11.0, lambda s: fade(same_kernel(s / 11.0), s / 0.3, (11.0 - s) / 0.4))]
SCN_C = [("c_logs", 15.0, lambda s: fade(logs(s, 15.0), s / 0.3, (15.0 - s) / 0.4))]

if __name__ == "__main__":
    if sys.argv[1] == "frames":
        same_kernel(0.97).save(f"{OUT}/check_b.png"); logs(8.0, 15.0).save(f"{OUT}/check_c1.png"); logs(14.0, 15.0).save(f"{OUT}/check_c2.png"); print("ok")
    else:
        import subprocess, os
        for name, dur, fn in SCN_B + SCN_C: render_scene(name, dur, fn); print("rendered", name)
