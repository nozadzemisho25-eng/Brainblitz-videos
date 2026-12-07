"""Brain Blitz quiz Short generator v3 ("creator" edition).
Goal: feel like a person made it, not a template. Question on screen at frame 0,
no STOP SCROLLING banner, no emoji spam, no fake subscribe animation, a natural
Kokoro voice (am_michael, not am_adam) with light room tone, word-by-word captions.

Usage: python3 quiz_v3.py quiz.json out.mp4
JSON: {"seed": int, "hook": "most people miss #3",
       "questions": [{"tag": "easy", "q": "...", "say": "spoken version (optional)",
                      "options": [3 strings], "answer": 0-2, "reveal": "spoken + caption"}],
       "end_voice": optional}
"""
import json, sys, subprocess, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy.signal import fftconvolve, butter, sosfilt

TTS_DIR = os.environ.get("TTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts"))
VOICE = os.environ.get("BB_VOICE", "am_michael")
W, H, FPS, SR = 1080, 1920, 30, 44100
MONT = "/usr/share/fonts/truetype/google-fonts/ofl/montserrat/Montserrat[wght].ttf"
EMOJI_F = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
P1, P2 = (88, 28, 220), (190, 40, 210)  # colourful purple->magenta gradient (classic Brain Blitz look)
YEL, DARK = (255, 214, 10), (30, 10, 70)
BOX = YEL; BOXLINE = DARK
WHITE, GRAY, DIM = (255, 255, 255), (235, 220, 255), (200, 180, 240)
GREEN, RED = (46, 204, 113), (235, 77, 75)
YTRED = (235, 30, 35)
ACCENTS = [YEL]
TAGC = {"easy": (46, 204, 113), "medium": (255, 170, 0), "hard": (235, 77, 75)}
TIMER = float(os.environ.get('BB_TIMER', 2.0))

_fc = {}
def font(size, weight="Black"):
    k = (size, weight)
    if k not in _fc:
        f = ImageFont.truetype(MONT, size); f.set_variation_by_name(weight); _fc[k] = f
    return _fc[k]

def emoji(ch, size):
    f = ImageFont.truetype(EMOJI_F, 109); im = Image.new("RGBA", (160, 160))
    ImageDraw.Draw(im).text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
    im = im.crop(im.getbbox()); r = size / max(im.size)
    return im.resize((int(im.width * r), int(im.height * r)), Image.LANCZOS)

def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3

def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw or not cur: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

# ---------- background: bright purple->magenta gradient with faint "?" marks ----------
def make_bg(seed):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    t = (x * 0.4 + y * 0.6)[..., None]
    arr = (np.array(P1) + (np.array(P2) - np.array(P1)) * t).astype(np.uint8)
    img = Image.fromarray(arr).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov); rng = np.random.default_rng(seed)
    for _ in range(40):
        d.text((int(rng.integers(0, W)), int(rng.integers(0, H))), "?", font=font(int(rng.integers(50, 130)), "Black"),
               fill=(255, 255, 255, 35), anchor="mm")
    return Image.alpha_composite(img, ov)

def grains(n=4):
    rng = np.random.default_rng(7); out = []
    for _ in range(n):
        g = rng.integers(0, 8, (H // 2, W // 2), dtype=np.uint8)
        a = Image.fromarray(np.dstack([np.full_like(g, 255)] * 3 + [g]), "RGBA").resize((W, H), Image.NEAREST)
        out.append(a)
    return out

class Scene:
    def __init__(s, cfg):
        s.cfg = cfg; s.seed = cfg.get("seed", 0); s.acc = ACCENTS[s.seed % len(ACCENTS)]
        s.bg = make_bg(s.seed); s.grain = grains(); s.n = len(cfg["questions"]); s.fi = 0

    def base(s, qi):
        im = s.bg.copy(); d = ImageDraw.Draw(im)
        lvl = s.cfg.get("level")
        if lvl:
            fl = font(58, "Black"); txt = f"LEVEL {lvl}"; tw = d.textlength(txt, font=fl)
            d.rounded_rectangle([W // 2 - tw / 2 - 34, 108, W // 2 + tw / 2 + 34, 182], 37, fill=DARK, outline=YEL, width=5)
            d.text((W // 2, 146), txt, font=fl, fill=YEL, anchor="mm")
            d.text((W // 2, 1870), "@brainblitzz", font=font(34, "SemiBold"), fill=GRAY, anchor="mm")
        else:
            d.text((W // 2, 150), "@brainblitzz", font=font(38, "SemiBold"), fill=GRAY, anchor="mm")
        for k in range(s.n):  # progress dots
            cx = W // 2 + (k - (s.n - 1) / 2) * 46
            col = s.acc if k == qi else (WHITE if k < qi else (130, 90, 200))
            d.ellipse([cx - 9, 235 - 9, cx + 9, 235 + 9], fill=col)
        return im, d

    def finish(s, im, zoom=1.0):
        s.fi += 1; im.alpha_composite(s.grain[(s.fi // 2) % len(s.grain)])
        if zoom != 1.0:
            w2, h2 = int(W * zoom), int(H * zoom)
            im = im.resize((w2, h2), Image.BILINEAR).crop(((w2 - W) // 2, (h2 - H) // 2, (w2 - W) // 2 + W, (h2 - H) // 2 + H))
        return im

    def question(s, qi, it, t, words_shown, phase, t_left=0.0, slide=0.0, cap_words=None):
        im, d = s.base(qi)
        ox = int(slide)
        # tag pill
        tag = s.cfg["hook"] if (qi == 0 and s.cfg.get("hook")) else it.get("tag", ["easy", "medium", "hard"][min(qi, 2)])
        big = qi == 0 and s.cfg.get("level")
        tc = TAGC.get(tag.lower(), s.acc); ft = font(62 if big else 40, "ExtraBold"); tw = d.textlength(tag.upper(), font=ft)
        if big: tc = RED if int(t * 4) % 2 else YEL
        hh = 50 if big else 35
        d.rounded_rectangle([W // 2 - tw / 2 - 34 + ox, 425 - hh, W // 2 + tw / 2 + 34 + ox, 425 + hh], hh, fill=tc, outline=DARK, width=6)
        d.text((W // 2 + ox, 426), tag.upper(), font=ft, fill=(255, 255, 255) if (big and tc == RED) else (15, 15, 18), anchor="mm")
        # like ask on the last reveal: pulsing "GOT IT? 👍 LIKE" pill over the tag
        if phase == "reveal" and qi == s.n - 1 and s.cfg.get("like") and t > 0.35:
            p = 1 + 0.05 * np.sin((t - 0.35) * 9); a = ease((t - 0.35) / 0.2)
            fl = font(int(62 * p), "Black"); txt = "GOT IT?  HIT LIKE"; tw2 = d.textlength(txt, font=fl)
            hw, hh2 = tw2 / 2 + 110 * p, 58 * p; cy = 425 + int((1 - a) * 30)
            d.rounded_rectangle([W // 2 - hw, cy - hh2, W // 2 + hw, cy + hh2], int(hh2), fill=(30, 140, 255), outline=DARK, width=7)
            th = emoji("👍", int(80 * p)); ex = int(W // 2 - hw + 30 * p)
            d.text((ex + th.width + 18 + tw2 / 2, cy + 2), txt, font=fl, fill=WHITE, anchor="mm")
            im.alpha_composite(th, (ex, int(cy - th.height / 2))) if im.mode == "RGBA" else im.paste(th, (ex, int(cy - th.height / 2)), th)
        # question, word by word
        fq = font(82, "Black"); words = it["q"].split(); lines = wrap(d, it["q"], fq, 930)
        y0 = 700 - (len(lines) - 1) * 52; wi = 0
        for li, ln in enumerate(lines):
            lw = ln.split(); x = W // 2 - d.textlength(ln, font=fq) / 2 + ox
            for w in lw:
                if wi < words_shown:
                    d.text((x, y0 + li * 104), w, font=fq, fill=WHITE, anchor="lm", stroke_width=7, stroke_fill=DARK)
                x += d.textlength(w + " ", font=fq); wi += 1
        # options
        for k, opt in enumerate(it["options"]):
            a = 1.0 if phase != "ask" else ease((t - it["_opt_at"] - 0.07 * k) / 0.22)
            if a <= 0: continue
            y = 1060 + k * 170 + int((1 - a) * 60); x0, x1 = 90 + ox, W - 90 + ox
            fill, line, txt, lc = BOX, BOXLINE, DARK, DARK
            if phase == "reveal":
                if k == it["answer"]: fill, line, txt, lc = GREEN, DARK, WHITE, WHITE
                else: fill, line, txt, lc = (150, 120, 200), DARK, (90, 70, 140), (90, 70, 140)
            d.rounded_rectangle([x0, y, x1, y + 140], 70, fill=fill, outline=line, width=7)
            d.text((x0 + 70, y + 70), "ABC"[k], font=font(56, "Black"), fill=lc, anchor="mm")
            d.line([x0 + 125, y + 30, x0 + 125, y + 110], fill=line, width=4)
            d.text((x0 + 165, y + 70), opt, font=font(58, "Bold"), fill=txt, anchor="lm")
            if phase == "reveal" and k == it["answer"]:
                cx, cy = x1 - 65, y + 70
                d.line([(cx - 24, cy + 2), (cx - 6, cy + 20), (cx + 26, cy - 18)], fill=WHITE, width=11, joint="curve")
        # timer bar
        if phase == "timer":
            frac = max(0.0, t_left / TIMER); col = s.acc if frac > 0.35 else RED
            d.rounded_rectangle([90, 1605, W - 90, 1625], 10, fill=DARK)
            d.rounded_rectangle([90, 1605, 90 + max(20, int((W - 180) * frac)), 1625], 10, fill=col)
            d.text((W // 2, 1690), f"{int(np.ceil(t_left))}", font=font(64, "Black"), fill=col, anchor="mm", stroke_width=5, stroke_fill=DARK)
        if phase == "reveal":
            fc = font(48, "SemiBold"); cap = it["reveal"]; lines = wrap(d, cap, fc, 900)
            n_show = len(cap.split()) if cap_words is None else cap_words; wi = 0
            for li, ln in enumerate(lines):
                x = W // 2 - d.textlength(ln, font=fc) / 2
                for w in ln.split():
                    if wi < n_show: d.text((x, 1640 + li * 64), w, font=fc, fill=WHITE, anchor="lm", stroke_width=5, stroke_fill=DARK)
                    x += d.textlength(w + " ", font=fc); wi += 1
        zoom = 1.0 + (0.035 * (1 - ease(t / 0.25)) if phase == "reveal" else 0)
        return s.finish(im, zoom)

    def end(s, t):
        im, d = s.base(s.n)
        if not s.cfg.get("level"):
            return s.end_old(im, d, t)
        a = ease(t / 0.25); lvl = s.cfg["level"]
        d.text((W // 2, 650 + int((1 - a) * 40)), "3/3?", font=font(230, "Black"), fill=YEL, anchor="mm", stroke_width=10, stroke_fill=DARK)
        if t > 0.3:
            d.text((W // 2, 830), "you're in the", font=font(70, "Black"), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=DARK)
            d.text((W // 2, 915), "top 10%", font=font(90, "Black"), fill=GREEN, anchor="mm", stroke_width=7, stroke_fill=DARK)
        if t > 0.7:
            p = 1 + 0.04 * np.sin(t * 7)
            bw, bh = 300 * p, 70 * p
            d.rounded_rectangle([W // 2 - bw, 1110 - bh, W // 2 + bw, 1110 + bh], int(bh), fill=YTRED, outline=DARK, width=7)
            d.text((W // 2, 1110), "SUBSCRIBE", font=font(int(72 * p), "Black"), fill=WHITE, anchor="mm")
        if t > 1.3:
            d.text((W // 2, 1320), f"level {lvl + 1} is harder 👀".replace(" 👀", ""), font=font(64, "Black"), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=DARK)
        return s.finish(im)

    def end_old(s, im, d, t):
        a = ease(t / 0.25)
        d.text((W // 2, 760 + int((1 - a) * 40)), "how many did", font=font(96, "Black"), fill=WHITE, anchor="mm", stroke_width=7, stroke_fill=DARK)
        d.text((W // 2, 870 + int((1 - a) * 40)), "you get?", font=font(96, "Black"), fill=s.acc, anchor="mm", stroke_width=7, stroke_fill=DARK)
        if t > 0.35:
            for k in range(4):
                cx = W // 2 + (k - 1.5) * 150; d.rounded_rectangle([cx - 60, 1000, cx + 60, 1110], 24, fill=BOX, outline=BOXLINE, width=6)
                d.text((cx, 1055), f"{k}/3", font=font(46, "Black"), fill=DARK, anchor="mm")
        if t > 0.7:
            d.text((W // 2, 1230), "comment yours", font=font(50, "SemiBold"), fill=GRAY, anchor="mm")
            im.alpha_composite(s.arrow, (W // 2 - s.arrow.width // 2, 1290 + int(10 * np.sin(t * 7))))
        if t > 1.2:
            d.text((W // 2, 1560), "new one every day · follow", font=font(42, "SemiBold"), fill=DIM, anchor="mm")
        return s.finish(im)

# ---------- audio ----------
def tone(f, dur, vol=0.3, decay=8):
    t = np.arange(int(SR * dur)) / SR; return vol * np.sin(2 * np.pi * f * t) * np.exp(-decay * t)

def tick(rng, hi=False):
    t = np.arange(int(SR * 0.05)) / SR; n = rng.standard_normal(len(t))
    return (0.10 * n * np.exp(-140 * t) + tone(2200 if hi else 1700, 0.05, 0.10, 90))

def whoosh(rng, dur=0.28, vol=0.22):
    n = rng.standard_normal(int(SR * dur)); n = np.convolve(n, np.ones(40) / 40, "same")
    return vol * n * np.sin(np.linspace(0, np.pi, len(n))) ** 2

def ding():
    return tone(880, 0.6, 0.16, 6) + np.pad(tone(1320, 0.48, 0.12, 6), (int(0.12 * SR), 0))[: int(0.6 * SR)]

def pop(rng):
    t = np.arange(int(SR * 0.06)) / SR; return 0.12 * np.sin(2 * np.pi * (500 - 3000 * t) * t) * np.exp(-60 * t)

def music(total, seed):
    """soft lo-fi bed: rhodes-ish chords + muted kick/hat, heavily low-passed"""
    rng = np.random.default_rng(seed); key = [0, 2, -3, 5, -1, 3][seed % 6]; beat = 60 / [84, 88, 80, 90, 86, 82][seed % 6]
    prog = [[[0, 4, 7, 11, 14], [9, 12, 16, 19], [5, 9, 12, 16], [7, 11, 14, 17]],
            [[9, 12, 16, 19], [5, 9, 12, 16], [0, 4, 7, 11], [7, 11, 14, 17]],
            [[2, 5, 9, 12], [7, 11, 14, 17], [0, 4, 7, 11], [9, 12, 16, 19]]][seed % 3]
    hz = lambda s: 261.63 * 2 ** ((s + key) / 12); n = int(SR * (total + 0.5)); out = np.zeros(n)
    def put(sig, at):
        i = int(at * SR)
        if i < n: out[i:i + len(sig)] += sig[: n - i]
    def keys(fr, dur):
        t = np.arange(int(SR * dur)) / SR
        return 0.035 * sum(np.sin(2 * np.pi * f * t + 0.3 * np.sin(2 * np.pi * 5 * t)) for f in fr) * np.exp(-0.9 * t) * np.minimum(1, t / 0.02)
    def kick():
        t = np.arange(int(SR * 0.25)) / SR; return 0.22 * np.sin(2 * np.pi * (45 + 70 * np.exp(-30 * t)) * t) * np.exp(-14 * t)
    def hat():
        x = rng.standard_normal(int(SR * 0.04)); return 0.012 * np.diff(x, prepend=0) * np.exp(-90 * np.arange(len(x)) / SR)
    t, ci = 0.0, 0
    while t < total + 0.5:
        ch = prog[ci % 4]; sw = beat * 0.08 * rng.random()
        put(keys([hz(c) for c in ch], beat * 4), t + sw)
        put(0.6 * keys([hz(ch[0] - 24)], beat * 3), t)
        for b in range(4):
            if b in (0, 2) or (b == 3 and ci % 2): put(kick(), t + b * beat + (beat / 2 if b == 3 else 0))
            put(hat(), t + b * beat + beat / 2 + 0.012 * rng.standard_normal())
        t += 4 * beat; ci += 1
    out = sosfilt(butter(2, 2500, "low", fs=SR, output="sos"), out)
    out += 0.003 * rng.standard_normal(n) * 0.5  # vinyl hiss
    fd = int(SR * 0.5); out[:fd] *= np.linspace(0, 1, fd); out[-fd:] *= np.linspace(1, 0, fd)
    return out

_K = None
def say(text, speed=1.08):
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(TTS_DIR, "kokoro-v1.0.onnx"), os.path.join(TTS_DIR, "voices-v1.0.bin"))
    s, vsr = _K.create(text, voice=VOICE, speed=speed, lang="en-us")
    s = np.asarray(s, dtype=float); nz = np.where(np.abs(s) > 0.01)[0]
    if len(nz): s = s[max(0, nz[0] - 200): nz[-1] + 1500]
    x = np.linspace(0, len(s) - 1, int(len(s) * SR / vsr)); s = np.interp(x, np.arange(len(s)), s)
    return 0.9 * s / max(1e-6, np.abs(s).max())

def room(v, seed):
    """make TTS sound mic'd in a room: high-pass, gentle presence, small early reflections + short tail"""
    rng = np.random.default_rng(seed + 99)
    v = sosfilt(butter(2, 85, "high", fs=SR, output="sos"), v)
    t = np.arange(int(SR * 0.35)) / SR; ir = rng.standard_normal(len(t)) * np.exp(-t / 0.07); ir[0] = 0
    ir = sosfilt(butter(2, 4000, "low", fs=SR, output="sos"), ir); ir /= np.abs(ir).sum() / 3
    wet = fftconvolve(v, ir)[: len(v)]
    out = v + 0.10 * wet / max(1e-6, np.abs(wet).max())
    out = np.tanh(out * 1.4) / np.tanh(1.4)  # soft compression
    return out

def word_times(text, dur):
    w = text.split(); wt = np.array([len(x) + 2 for x in w], float); c = np.cumsum(wt) / wt.sum()
    return [dur * (ci - wt[i] / wt.sum()) for i, ci in enumerate(c)]

# ---------- ElevenLabs voice: one mp3 + word timings, cut into the 7 lines ----------
def load_mp3(path, speed=1.0):
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-af", f"atempo={speed}", "-f", "s16le", "-ac", "1", "-ar", str(SR), "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(float) / 32768

def el_segments(cfg, base):
    """cfg['el'] = {"file": mp3 path (relative to repo root), "words": [{text,start,end}], "lines": [7 strings]}
    lines order: q1, r1, q2, r2, q3, r3, end. Returns 7 numpy clips."""
    el = cfg["el"]; sp = el.get("speed", 1.12); a = load_mp3(os.path.join(base, el["file"]), sp)
    if "segments" in el:  # simple form: [[start, end], ...] for the 7 lines, in seconds of the original file
        out = []
        for s0, s1 in el["segments"]:
            i0 = max(0, int((s0 / sp - 0.04) * SR)); i1 = min(len(a), int((s1 / sp + 0.10) * SR))
            c = a[i0:i1].copy(); f = int(0.012 * SR); c[:f] *= np.linspace(0, 1, f); c[-f:] *= np.linspace(1, 0, f)
            out.append(0.95 * c / max(1e-6, np.abs(c).max()))
        return out
    words = [dict(w, start=w["start"] / sp, end=w["end"] / sp) for w in el["words"]]  # tags like [laughs] are kept: they can be real sounds
    clips, k = [], 0
    for line in el["lines"]:
        toks = line.split(); seg = words[k:k + len(toks)]; k += len(toks)
        # tokens starting with "~" are spoken in the file but cut from the video
        runs, cur = [], []
        for tok, w in zip(toks, seg):
            if tok.startswith("~"):
                if cur: runs.append(cur); cur = []
            else:
                cur.append(w)
        if cur: runs.append(cur)
        parts = []
        for r in runs:
            s0 = max(0, int((r[0]["start"] - 0.04) * SR)); s1 = min(len(a), int((r[-1]["end"] + 0.10) * SR))
            c = a[s0:s1].copy(); f = int(0.012 * SR); c[:f] *= np.linspace(0, 1, f); c[-f:] *= np.linspace(1, 0, f)
            parts.append(c); parts.append(np.zeros(int(0.06 * SR)))
        c = np.concatenate(parts[:-1])
        clips.append(0.95 * c / max(1e-6, np.abs(c).max()))
    return clips

# ---------- main ----------
def main(cfg_path, out):
    cfg = json.load(open(cfg_path)); qs = cfg["questions"]; n = len(qs)
    seed = cfg.get("seed", 0); rng = np.random.default_rng(seed); S = Scene(cfg)
    S.arrow = emoji("👇", 90)
    use_el = "el" in cfg
    if use_el:
        base = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(cfg_path))))
        c = el_segments(cfg, base)
        v_q = [c[0], c[2], c[4]]; v_r = [c[1], c[3], c[5]]; v_end = c[6]
    else:
        spd = lambda: float(rng.uniform(1.1, 1.17))
        v_q = [say(it.get("say", it["q"]), spd()) for it in qs]
        v_r = [say(it["reveal"], spd()) for it in qs]
        v_end = say(cfg.get("end_voice", "So how many'd you get? Be honest."), 1.12)
    L = lambda s: len(s) / SR
    PQ, PR = (0.2, 0.3) if use_el else (0.35, 0.5)
    q_d = [L(v) + (PQ if i == 0 else PR) for i, v in enumerate(v_q)]; r_d = [max(1.3, L(v) + (0.25 if use_el else 0.4)) for v in v_r]; end_d = max(2.0, L(v_end) + 0.4)
    total = sum(q_d) + n * TIMER + sum(r_d) + end_d
    N = int(SR * (total + 0.6)); sfx = np.zeros(N); vox = np.zeros(N)
    def add(buf, sig, at, g=1.0):
        i = int(at * SR)
        if i < N: buf[i:i + len(sig)] += g * sig[: N - i]
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             out + "_v.mp4"], stdin=subprocess.PIPE)
    done = [0]
    def run(dur, fn):
        s0 = done[0]; tgt = int(round((s0 / FPS + dur) * FPS))
        for f in range(s0, tgt): proc.stdin.write(fn((f - s0) / FPS).convert("RGB").tobytes())
        done[0] = tgt
    t0 = 0.0
    for i, it in enumerate(qs):
        vstart = 0.05 if i == 0 else 0.25
        wts = word_times(it["q"], L(v_q[i]) * 0.92); it["_opt_at"] = 0.25 if i == 0 else vstart + L(v_q[i]) * 0.6
        if i > 0: add(sfx, whoosh(rng), t0)
        add(vox, v_q[i], t0 + vstart)
        for k in range(3): add(sfx, pop(rng), t0 + it["_opt_at"] + 0.07 * k)
        def fq(t, i=i, it=it, wts=wts, vstart=vstart):
            ws = sum(1 for w in wts if t >= vstart + w - 0.05)
            if i == 0: ws = max(ws, len(wts))  # frame 0 already shows the full first question (hook)
            slide = (1 - ease(t / 0.22)) * 1100 if i > 0 else 0
            return S.question(i, it, t, ws, "ask", slide=slide)
        run(q_d[i], fq)
        ts = t0 + q_d[i]
        for k in range(5): add(sfx, tick(rng, k % 2 == 0), ts + k * 0.4)
        run(TIMER, lambda t, i=i, it=it: S.question(i, it, t, 99, "timer", t_left=TIMER - t))
        rt = ts + TIMER
        add(sfx, ding(), rt); add(vox, v_r[i], rt + 0.18)
        rw = word_times(it["reveal"], L(v_r[i]) * 0.95)
        run(r_d[i], lambda t, i=i, it=it, rw=rw: _rev(S, i, it, t, rw))
        t0 = rt + r_d[i]
    add(sfx, whoosh(rng), t0); add(vox, v_end, t0 + 0.2)
    run(end_d, lambda t: S.end(t))
    proc.stdin.close(); proc.wait()
    if not use_el: vox = room(vox, seed)
    env = np.convolve(np.abs(vox), np.ones(4410) / 4410, mode="same"); duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
    mus = music(total, seed)[:N]; mus = np.pad(mus, (0, N - len(mus)))
    audio = 0.6 * sfx + 1.0 * vox + 0.75 * mus * duck
    audio = audio / max(1.0, np.abs(audio).max() / 0.92)
    with wave.open(out + "_a.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + "_v.mp4", "-i", out + "_a.wav", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", "-movflags", "+faststart", out], check=True)
    os.remove(out + "_v.mp4"); os.remove(out + "_a.wav")
    print("done", out, round(total, 1), "s")

def _rev(S, i, it, t, rw):
    # caption words appear as they're spoken (voice starts 0.18s after reveal)
    shown = sum(1 for w in rw if t >= 0.18 + w - 0.05)
    return S.question(i, it, t, 99, "reveal", cap_words=shown)

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
