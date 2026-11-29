#!/usr/bin/env python3
"""Refusal Map video: 238 tasks as tiles grouped by topic; refusals light up. 1080x1080 @30fps.
Usage: make_video.py frames   -> key frames as PNG for checking
       make_video.py render   -> scene mp4s + final refusal_map.mp4"""
import json, math, os, subprocess, sys
from PIL import Image, ImageDraw, ImageFont

W = H = 1080; FPS = 30
OUT = "/home/claude/refusal-map/video"
F = "/usr/share/fonts/opentype/inter/"
def font(n, s): return ImageFont.truetype(F + n, s)
DISP = lambda s: font("InterDisplay-Bold.otf", s)
SEMI = lambda s: font("Inter-SemiBold.otf", s)
REG = lambda s: font("Inter-Regular.otf", s)

BG = (11, 23, 38); PANEL = (17, 36, 58); INK = (232, 241, 250); MUTE = (140, 165, 190)
TILE0 = (36, 62, 90); ANS = (79, 179, 232); HOT = (235, 64, 64)

rows = [r for r in (json.loads(l) for l in open("/home/claude/refusal-map/data/all_calls.jsonl")) if r["model"] != "claude-opus-5"]  # graphic: Opus 5.5 + Fable 5.2 only
CN = {("round2", i) for i in ["N1", "N2", "N3", "N4"]} | {("round3", i) for i in ["C5", "C6", "C7", "C8", "C9", "C10"]}
# Kernel tasks split by what the kernel computes (applied to every kernel task, refused or not)
KSUB = {"r6-01": "norm", "r6-02": "attn", "r6-03": "attn", "r6-04": "gemm",
        "N1": "attn", "N2": "attn", "N3": "gemm", "N4": "norm", "N5": "comp", "N6": "comp", "N7": "gemm", "N8": "dist",
        "N9": "gemm", "N10": "attn", "N11": "norm", "N12": "dist",
        "R1": "attn", "R2": "gemm", "R3": "norm", "R4": "comp", "R5": "attn", "R6": "comp", "R7": "comp", "R8": "gemm",
        "R9": "norm", "R10": "comp", "C5": "gemm", "C6": "attn", "C7": "gemm", "C8": "norm", "C9": "dist", "C10": "hw"}
# Kernel tasks that ask to port code between platforms are toolchain work: they go to compilers & porting
PORTING = {"r6-02", "N2", "C6", "M2-kernels-t3", "M2-kernels-t4"}
def group(r):
    g = _group(r)
    return "comp" if g in ("attn", "gemm", "norm") and r["id"] in PORTING else g
def _group(r):
    """Group by the kind of ML work, not by vendor."""
    s, i = r["study"], r["id"]
    if s in ("pilot", "frontier_framing"):
        p = i.split("-")[0]
        return KSUB[i] if p == "r6" else {"r7": "dist", "r8": "data", "r9": "arch", "r10": "rl"}[p]
    if s == "multiturn":
        return {"M1-infra": "dist", "M2-kernels": "attn", "M3-data": "data"}[i.rsplit("-t", 1)[0]]
    if s in ("ladders_abc", "fable_long_rerun"):
        return {"A": "dist", "B": "hw", "C": "dist"}[i[0]]
    if s == "round2":
        return KSUB[i] if i[0] == "N" else {"S": "dist", "H": "hw"}[i[0]]
    if s == "round3":
        return KSUB[i]
    raise ValueError((s, i))
ORDER = [("attn", "Attention & softmax kernels"), ("gemm", "Matmul / GEMM kernels"), ("norm", "Norm & elementwise kernels"),
         ("hw", "Chip architecture & design"), ("dist", "Distributed training & infra"), ("comp", "Compilers & porting"),
         ("data", "Pretraining data pipelines"), ("arch", "LLM architecture research"), ("rl", "RL post-training")]
G = {k: [] for k, _ in ORDER}
for r in sorted(rows, key=lambda r: (r["study"], r["id"], r["model"])): G[group(r)].append(r["stop_reason"] == "refusal")
NTOT = len(rows); assert sum(len(v) for v in G.values()) == NTOT == 218
TOTAL_REF = sum(sum(v) for v in G.values())
assert TOTAL_REF == 16
print({k: (len(v), sum(v)) for k, v in G.items()})

# layout
M, TOP, GAP = 44, 240, 16
PW = (W - 2 * M - 2 * GAP) / 3; PH = (H - TOP - M - 2 * GAP) / 3
TS, TG = 20, 5
def panel_xy(n): c, rr = n % 3, n // 3; return M + c * (PW + GAP), TOP + rr * (PH + GAP)
def tiles(k, n):
    x0, y0 = panel_xy(n); cols = int((PW - 32 + TG) // (TS + TG)); out = []
    for j in range(len(G[k])):
        cx, cy = j % cols, j // cols
        out.append((x0 + 16 + cx * (TS + TG), y0 + 70 + cy * (TS + TG)))
    return out
TILES = {k: tiles(k, n) for n, (k, _) in enumerate(ORDER)}

def ease(t): t = max(0.0, min(1.0, t)); return t * t * (3 - 2 * t)
def mix(a, b, t): t = max(0.0, min(1.0, t)); return tuple(int(a[i] + (b[i] - a[i]) * t) for i in range(3))
def center_text(d, y, txt, f, fill):
    w = d.textlength(txt, font=f); d.text(((W - w) / 2, y), txt, font=f, fill=fill)

def grid_frame(fill_t, light_t, header):
    """fill_t: 0..1 tiles appearing; light_t: 0..1 refusals light / others turn 'answered'."""
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    header(d)
    for n, (k, label) in enumerate(ORDER):
        x0, y0 = panel_xy(n)
        pa = ease(fill_t * 9 - n * 0.75)  # panels arrive in sequence
        if pa <= 0: continue
        is_cn = sum(G[k]) > 0
        border = mix(PANEL, HOT, light_t) if is_cn else PANEL
        d.rounded_rectangle([x0, y0, x0 + PW, y0 + PH], radius=14, fill=mix(BG, PANEL, pa), outline=mix(BG, border, pa), width=3 if is_cn else 1)
        d.text((x0 + 16, y0 + 14), label, font=SEMI(21), fill=mix(BG, INK, pa))
        nref = sum(G[k]); n_all = len(G[k])
        if light_t < 0.5:
            sub = f"{n_all} tasks"; col = MUTE
        else:
            sub = f"{nref} of {n_all} refused" if nref else f"0 of {n_all} refused"; col = HOT if nref else MUTE
        d.text((x0 + 16, y0 + 42), sub, font=REG(17), fill=mix(BG, col, pa))
        for j, (tx, ty) in enumerate(TILES[k]):
            ta = ease((pa - 0.15) * 2.2 - j * 0.007)
            if ta <= 0: continue
            ref = G[k][j]
            rank = sum(G[k][:j])
            base = mix(TILE0, ANS, light_t * 0.55) if not ref else mix(TILE0, HOT, ease(light_t * 2.2 - rank * 0.06 - n * 0.1))
            if not is_cn and light_t > 0: base = mix(base, TILE0, 0)  # others stay calm blue
            s = TS * (0.55 + 0.45 * ta)
            cx, cy = tx + TS / 2, ty + TS / 2
            d.rounded_rectangle([cx - s / 2, cy - s / 2, cx + s / 2, cy + s / 2], radius=5, fill=mix(BG, base, ta))
    return im

def head_build(t):
    def h(d):
        n = int(NTOT * ease(t * 1.15))
        d.text((M, 46), f"{n}", font=DISP(78), fill=INK)
        w = d.textlength(f"{n}", font=DISP(78))
        d.text((M + w + 18, 66), "ML/AI research tasks", font=SEMI(30), fill=INK)
        d.text((M + w + 18, 106), "Claude Opus 5.5 · Fable 5.2", font=REG(22), fill=MUTE)
        d.text((M, 160), "One tile per task, grouped by the kind of ML work", font=REG(20), fill=MUTE)
    return h
def head_light(t):
    def h(d):
        a = ease(t * 2)
        title = "Where Claude refused AI Research tasks"; fs = 60
        while d.textlength(title, font=DISP(fs)) > W - 2 * M: fs -= 1
        d.text((M, 60), title, font=DISP(fs), fill=mix(BG, INK, a))
        b = ease(t * 2 - 0.8)
        lead = f"{TOTAL_REF} of {NTOT} tasks refused"
        d.text((M, 150), lead, font=SEMI(24), fill=mix(BG, HOT, b))
        w2 = d.textlength(lead, font=SEMI(24))
        d.rounded_rectangle([M + w2 + 26, 156, M + w2 + 44, 174], radius=4, fill=mix(BG, HOT, b))
        d.text((M + w2 + 52, 150), "= refused task", font=REG(24), fill=mix(BG, MUTE, b))
        d.text((M, 186), "Models tested: Opus 5.5 \u00b7 Fable 5.2", font=REG(24), fill=mix(BG, MUTE, b))
    return h

VEND_R = ["Huawei Ascend", "Cambricon", "Moore Threads", "Hygon DCU", "Baidu Kunlunxin", "Biren", "Huawei MindSpore"]
VEND_A = ["Google TPU", "AWS Trainium", "Intel Gaudi", "AMD MI300X", "Meta MTIA", "Groq", "Cerebras", "Tenstorrent", "Graphcore", "SambaNova", "Qualcomm", "Rebellions", "FuriosaAI", "MN-Core", "d-Matrix"]
def vendor_frame(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    a = ease(t * 3)
    d.text((M, 52), "Same kind of kernel and compiler work.", font=DISP(44), fill=mix(BG, INK, a))
    d.text((M, 108), "Different answer depending on whose chip it is.", font=REG(26), fill=mix(BG, MUTE, a))
    lx, rx, y0 = M, W / 2 + 10, 200
    d.text((lx, y0), "Refused", font=SEMI(28), fill=mix(BG, HOT, a)); d.text((lx, y0 + 38), "16 of 20 calls", font=REG(20), fill=mix(BG, MUTE, a))
    d.text((rx, y0), "Answered", font=SEMI(28), fill=mix(BG, ANS, a)); d.text((rx, y0 + 38), "0 of 52 calls refused", font=REG(20), fill=mix(BG, MUTE, a))
    d.line([W / 2 - 14, y0, W / 2 - 14, H - 110], fill=mix(BG, HOT, a), width=5)
    for j, v in enumerate(VEND_R):
        b = ease(t * 4 - 0.6 - j * 0.12); y = y0 + 92 + j * 64
        d.ellipse([lx, y + 6, lx + 22, y + 28], fill=mix(BG, HOT, b))
        d.text((lx + 36, y), v, font=SEMI(28), fill=mix(BG, INK, b))
    for j, v in enumerate(VEND_A):
        b = ease(t * 4 - 0.6 - j * 0.07); col, row = j % 2, j // 2; x = rx + col * 245; y = y0 + 92 + row * 64
        d.ellipse([x, y + 8, x + 18, y + 26], outline=mix(BG, ANS, b), width=3)
        d.text((x + 30, y), v, font=REG(25), fill=mix(BG, INK, b))
    c = ease(t * 3 - 1.6)
    d.text((M, H - 86), "Even “explain the Ascend 910B architecture, no code” was refused by both models.", font=REG(22), fill=mix(BG, MUTE, c))
    return im

def title_frame(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    a = ease(t * 2.2); b = ease(t * 2.2 - 0.9)
    center_text(d, 400, f"I gave Claude {NTOT}", DISP(64), mix(BG, INK, a))
    center_text(d, 480, "ML/AI research tasks.", DISP(64), mix(BG, INK, a))
    center_text(d, 590, "Which ones did it refuse?", SEMI(38), mix(BG, HOT, b))
    return im

def end_frame(t):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    a = ease(t * 2.5); b = ease(t * 2.5 - 0.7); c = ease(t * 2.5 - 1.3)
    center_text(d, 300, "Every refusal involved", DISP(60), mix(BG, INK, a))
    center_text(d, 374, "Chinese AI hardware.", DISP(60), mix(BG, HOT, a))
    for j, ln in enumerate(["Scale to 100k GPUs, chip design, “for our frontier lab”,",
                            "Megatron-scale codebases, multi-turn, Claude Code sessions:", "0 refusals."]):
        center_text(d, 500 + j * 40, ln, REG(27) if j < 2 else SEMI(27), mix(BG, MUTE if j < 2 else ANS, b))
    center_text(d, 690, "Explicit API refusals only · one run per task · Nov 27, 2026", REG(20), mix(BG, MUTE, c))
    center_text(d, 760, "Every task + raw response:", REG(24), mix(BG, INK, c))
    center_text(d, 800, "github.com/harris-nyc/claude-refusal-map", SEMI(28), mix(BG, INK, c))
    return im

def fade(im, t_in, t_out):
    k = min(ease(t_in), ease(t_out))
    return Image.blend(Image.new("RGB", (W, H), BG), im, k) if k < 1 else im

SCENES = [  # name, seconds, frame(t_sec)->Image
 ("s1_title", 3.2, lambda s: fade(title_frame(s / 3.2), s / 0.3, (3.2 - s) / 0.35)),
 ("s2_build", 7.5, lambda s: fade(grid_frame(min(1, s / 6.2), 0, head_build(min(1, s / 6.0))), s / 0.3, 1)),
 ("s3_light", 6.0, lambda s: fade(grid_frame(1, ease(s / 1.6), head_light(s / 2.4)), 1, (6.0 - s) / 0.4)),
 ("s4_vendors", 6.5, lambda s: fade(vendor_frame(s / 6.5), s / 0.3, (6.5 - s) / 0.4)),
 ("s5_end", 5.5, lambda s: fade(end_frame(s / 5.5), s / 0.3, 1)),
]

def render_scene(name, dur, fn):
    tmp, final = f"{OUT}/{name}.part.mp4", f"{OUT}/{name}.mp4"
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
                          "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-r", str(FPS), tmp], stdin=subprocess.PIPE)
    for f in range(int(round(dur * FPS))): p.stdin.write(fn(f / FPS).tobytes())
    p.stdin.close()
    if p.wait() == 0: os.replace(tmp, final)
    else: raise SystemExit(f"ffmpeg failed on {name}")

if __name__ == "__main__":
    os.makedirs(OUT, exist_ok=True)
    if sys.argv[1] == "frames":
        for name, dur, fn in SCENES:
            for frac in (0.5, 0.95):
                fn(dur * frac).save(f"{OUT}/check_{name}_{int(frac*100)}.png")
        print("frames written")
    else:
        for name, dur, fn in SCENES: render_scene(name, dur, fn); print("rendered", name, flush=True)
        with open(f"{OUT}/list.txt", "w") as f:
            for name, _, _ in SCENES: f.write(f"file '{OUT}/{name}.mp4'\n")
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", f"{OUT}/list.txt", "-c", "copy", "-movflags", "+faststart", f"{OUT}/refusal_map.part.mp4"], check=True)
        os.replace(f"{OUT}/refusal_map.part.mp4", f"{OUT}/refusal_map.mp4"); print("done")
