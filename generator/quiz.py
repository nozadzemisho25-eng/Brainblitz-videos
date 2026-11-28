"""Brain Blitz quiz Short generator v2 (funny edition).
Usage: python3 quiz.py quiz.json out.mp4
JSON: {"hook": str, "hook_voice": str?, "seed": int, "end_voice": str?,
       "questions": [{"q", "options"[3], "answer" 0-2, "roast": str (voiced + shown), "emoji": str}]}
"""
import json, sys, subprocess, wave, os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

TTS_DIR = os.environ.get("TTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts"))
W, H, FPS, SR = 1080, 1920, 30, 44100
F = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
EMOJI_F = "/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf"
P1, P2 = (88, 28, 220), (190, 40, 210)
YEL, WHITE, DARK = (255, 214, 10), (255, 255, 255), (30, 10, 70)
GREEN, RED, YTRED = (40, 200, 110), (230, 60, 90), (235, 30, 35)
CD = 2.4  # countdown seconds (3-2-1)
_fc = {}
def font(s):
    if s not in _fc: _fc[s] = ImageFont.truetype(F, s)
    return _fc[s]

# ---------- drawing helpers ----------
_ec = {}
def emoji_img(ch, size):
    key = (ch, size)
    if key not in _ec:
        f = ImageFont.truetype(EMOJI_F, 109)
        im = Image.new("RGBA", (160, 160)); d = ImageDraw.Draw(im)
        d.text((80, 80), ch, font=f, embedded_color=True, anchor="mm")
        bb = im.getbbox() or (0, 0, 160, 160)
        im = im.crop(bb); r = size / max(im.size)
        _ec[key] = im.resize((max(1, int(im.width * r)), max(1, int(im.height * r))), Image.LANCZOS)
    return _ec[key]

def paste_emoji(im, ch, cx, cy, size, angle=0):
    e = emoji_img(ch, max(8, int(size)))
    if angle: e = e.rotate(angle, expand=True, resample=Image.BICUBIC)
    im.alpha_composite(e, (int(cx - e.width / 2), int(cy - e.height / 2)))

def make_bg(seed):
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    t = (x * 0.4 + y * 0.6)[..., None]
    arr = (np.array(P1) + (np.array(P2) - np.array(P1)) * t).astype(np.uint8)
    img = Image.fromarray(arr).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(seed)
    for _ in range(40):
        cx, cy = rng.integers(0, W), rng.integers(0, H)
        d.text((cx, cy), "?", font=font(int(rng.integers(50, 130))), fill=(255, 255, 255, 35), anchor="mm")
    return Image.alpha_composite(img, ov)

def bolt(d, cx, cy, s, fill=YEL):
    pts = [(0.15, -1), (-0.55, 0.12), (-0.05, 0.12), (-0.2, 1), (0.55, -0.15), (0.05, -0.15), (0.3, -1)]
    d.polygon([(cx + a * s, cy + b * s) for a, b in pts], fill=fill, outline=DARK, width=6)

def wrap(d, text, f, maxw):
    lines, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def header(d):
    bolt(d, 300, 150, 55)
    d.text((W // 2 + 30, 150), "BRAIN BLITZ", font=font(78), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=DARK)

def ease(t): t = min(max(t, 0), 1); return 1 - (1 - t) ** 3
def back(t):  # overshoot pop
    t = min(max(t, 0), 1); c = 1.9; return 1 + (c + 1) * (t - 1) ** 3 + c * (t - 1) ** 2

def shake(im, t, amp=28, dur=0.35):
    if t > dur: return im
    k = amp * (1 - t / dur)
    dx, dy = int(k * np.sin(t * 90)), int(k * np.cos(t * 70))
    out = Image.new("RGBA", (W, H), P1 + (255,)); out.alpha_composite(im, (dx, dy)); return out

def sub_button(im, cx, cy, s=1.0, pressed=False):
    d = ImageDraw.Draw(im)
    w, h = int(620 * s), int(140 * s)
    fill = (90, 90, 90) if pressed else YTRED
    d.rounded_rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], h // 2, fill=fill, outline=DARK, width=max(2, int(7 * s)))
    d.text((cx + int(45 * s), cy), "SUBSCRIBED" if pressed else "SUBSCRIBE", font=font(max(10, int(64 * s))), fill=WHITE, anchor="mm")
    paste_emoji(im, "✅" if pressed else "🔔", cx - w // 2 + int(70 * s), cy, 70 * s)

# ---------- scenes ----------
def hook_frame(bg, cfg, t):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d)
    # STOP SCROLLING banner slams in
    s = back(t / 0.35)
    bw, bh = int(900 * s), int(170 * s)
    if bw > 10:
        d.rounded_rectangle([W // 2 - bw // 2, 520 - bh // 2, W // 2 + bw // 2, 520 + bh // 2], 30, fill=RED, outline=DARK, width=8)
        d.text((W // 2, 520), "STOP SCROLLING", font=font(max(10, int(92 * s))), fill=WHITE, anchor="mm")
    paste_emoji(im, "✋", W // 2, 330, 150 * s, angle=10 * np.sin(t * 12))
    if t > 0.45:
        s2 = back((t - 0.45) / 0.35)
        f = font(max(10, int(112 * s2)))
        lines = wrap(d, cfg["hook"], f, 960)
        y0 = 980 - (len(lines) - 1) * 70
        for i, ln in enumerate(lines):
            d.text((W // 2, y0 + i * 140), ln, font=f, fill=YEL if i == len(lines) - 1 else WHITE, anchor="mm", stroke_width=9, stroke_fill=DARK)
        paste_emoji(im, "🧠", W // 2, 1400, 210 * s2, angle=8 * np.sin(t * 6))
    return shake(im, t, 30, 0.3)

def q_frame(bg, i, n, it, phase, t, cd_left=0.0, sub_nudge=False):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d)
    d.rounded_rectangle([W // 2 - 110, 250, W // 2 + 110, 330], 40, fill=DARK)
    d.text((W // 2, 290), f"{i + 1}/{n}", font=font(48), fill=YEL, anchor="mm")
    off = int((1 - ease(t / 0.25)) * 1200) if phase == "show" else 0
    d.rounded_rectangle([70 + off, 400, W - 70 + off, 830], 50, fill=WHITE, outline=DARK, width=8)
    f = font(66); lines = wrap(d, it["q"], f, 840)
    cy = 615 - (len(lines) - 1) * 42
    for k, ln in enumerate(lines):
        d.text((W // 2 + off, cy + k * 84), ln, font=f, fill=DARK, anchor="mm")
    for k, opt in enumerate(it["options"]):
        y = 930 + k * 185
        a = back((t - 0.3 - 0.18 * k) / 0.3) if phase == "show" else 1
        if a <= 0.02: continue
        fill, txt = YEL, DARK
        if phase == "reveal":
            fill, txt = (GREEN, WHITE) if k == it["answer"] else ((150, 120, 200), (90, 70, 140))
        cx = W // 2; hw = int((W // 2 - 110) * a); hh = int(75 * a)
        d.rounded_rectangle([cx - hw, y + 75 - hh, cx + hw, y + 75 + hh], max(1, hh), fill=fill, outline=DARK, width=7)
        if a > 0.6:
            d.text((cx - hw + 80, y + 75), "ABC"[k], font=font(64), fill=txt, anchor="mm")
            d.text((cx + 40, y + 75), opt, font=font(62), fill=txt, anchor="mm")
        if phase == "reveal":
            paste_emoji(im, "✅" if k == it["answer"] else "❌", W - 190, y + 75, 80 * back(t / 0.25))
    if phase == "cd":
        num = max(1, int(np.ceil(cd_left / (CD / 3))))
        frac = (cd_left / (CD / 3)) - (num - 1)
        r = 125; cx, cy2 = W // 2, 1640
        pulse = 1 + 0.18 * max(0, frac - 0.75) * 4
        d.ellipse([cx - r * pulse, cy2 - r * pulse, cx + r * pulse, cy2 + r * pulse], fill=RED if num == 1 else DARK, outline=YEL, width=10)
        d.text((cx, cy2), str(num), font=font(int(120 * pulse)), fill=WHITE, anchor="mm")
        paste_emoji(im, "😬", cx + 230, cy2 - 20, 110, angle=15 * np.sin(t * 25))
        paste_emoji(im, "🥁", cx - 230, cy2 - 20, 110, angle=-15 * np.sin(t * 30))
    if phase == "reveal":
        # big reaction emoji + roast caption
        s = back(t / 0.3)
        paste_emoji(im, it.get("emoji", "🤯"), W - 170, 470, 190 * s, angle=-12 + 8 * np.sin(t * 8))
        f2 = font(50); ls = wrap(d, it.get("roast", ""), f2, 920)
        for k, ln in enumerate(ls):
            d.text((W // 2, 1560 + k * 66), ln, font=f2, fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=DARK)
        im = shake(im, t, 24, 0.3)
        if t < 0.12:  # flash
            fl = Image.new("RGBA", (W, H), (255, 255, 255, int(150 * (1 - t / 0.12)))); im.alpha_composite(fl)
    if sub_nudge:
        bounce = abs(np.sin(t * 6)) * 18
        sub_button(im, W // 2, int(1810 - bounce), 0.8)
    return im

def end_frame(bg, t):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d)
    s = back(t / 0.35)
    for k, ln in enumerate(["How many did", "you get right?"]):
        d.text((W // 2, 620 + k * 145), ln, font=font(max(10, int(112 * s))), fill=WHITE, anchor="mm", stroke_width=9, stroke_fill=DARK)
    paste_emoji(im, "👇", W // 2, 950, 150 * s, angle=0)
    # subscribe button gets "tapped" at 1.6s
    pressed = t > 1.6
    bs = back((t - 0.4) / 0.35) * (0.92 if 1.5 < t < 1.7 else 1)
    if t > 0.4: sub_button(im, W // 2, 1280, 1.3 * bs, pressed)
    if 0.9 < t < 2.2:  # pointer finger moving to the button
        p = ease((t - 0.9) / 0.6)
        paste_emoji(im, "👆", W // 2 + 260 - 140 * p, 1600 - 230 * p, 150)
    if pressed:
        for k in range(14):
            a = k / 14 * 2 * np.pi; r = 320 * ease((t - 1.6) / 0.5)
            paste_emoji(im, ["🎉", "⭐", "🧠"][k % 3], W // 2 + r * np.cos(a), 1280 + r * np.sin(a) * 0.7, 70)
        d = ImageDraw.Draw(im)
        d.text((W // 2, 1620), "New quiz every day!", font=font(60), fill=YEL, anchor="mm", stroke_width=6, stroke_fill=DARK)
    return im

# ---------- audio ----------
def tone(freq, dur, vol=0.5, decay=8):
    t = np.arange(int(SR * dur)) / SR
    return vol * np.sin(2 * np.pi * freq * t) * np.exp(-decay * t)

def sweep(f0, f1, dur, vol=0.4):
    t = np.arange(int(SR * dur)) / SR; f = f0 + (f1 - f0) * t / dur
    return vol * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-3 * t)

def noise(dur, vol, decay, rng):
    t = np.arange(int(SR * dur)) / SR
    return vol * rng.standard_normal(len(t)) * np.exp(-decay * t)

def whoosh(rng, dur=0.35):
    n = rng.standard_normal(int(SR * dur)); n = np.convolve(n, np.ones(30) / 30, "same")
    env = np.sin(np.linspace(0, np.pi, len(n))) ** 2; return 0.5 * n * env

def drumroll(dur, rng):
    out = np.zeros(int(SR * dur)); t = 0.0
    while t < dur:
        hit = noise(0.04, 0.12 + 0.18 * t / dur, 60, rng); i = int(t * SR)
        out[i:i + len(hit)] += hit[: len(out) - i]; t += 0.055
    return np.convolve(out, np.ones(4) / 4, "same")

def boing():
    t = np.arange(int(SR * 0.45)) / SR; f = 300 + 180 * np.sin(2 * np.pi * 9 * t) * np.exp(-5 * t)
    return 0.35 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-5 * t)

def chime():
    a = tone(1046, 0.7, 0.35, 5); b = np.pad(tone(1568, 0.55, 0.3, 5), (int(0.12 * SR), 0)); b = np.pad(b, (0, max(0, len(a) - len(b))))[: len(a)]
    return a + b

def music(total, seed=0):
    rng = np.random.default_rng(seed)
    key = [0, 2, -3, 5, -1, 3][seed % 6]; bpm = [100, 104, 96, 108, 102, 98][seed % 6]; beat = 60 / bpm
    progs = [[[5, 9, 12, 16], [4, 7, 11, 14], [2, 5, 9, 12], [0, 4, 7, 11]],
             [[0, 4, 7, 11], [9, 12, 16, 19], [5, 9, 12, 16], [7, 11, 14, 17]],
             [[9, 12, 16, 19], [5, 9, 12, 16], [0, 4, 7, 11], [7, 11, 14, 17]]]
    prog = progs[seed % 3]; hz = lambda s: 261.63 * 2 ** ((s + key) / 12)
    n = int(SR * (total + 0.5)); out = np.zeros(n)
    def put(sig, at):
        i = int(at * SR)
        if i < n: out[i:i + len(sig)] += sig[: n - i]
    def pad(fr, dur):
        t = np.arange(int(SR * dur)) / SR; env = np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.3)
        return 0.03 * sum(np.sin(2 * np.pi * f * dd * t) for f in fr for dd in (0.997, 1.003)) * env
    def pluck(f, dur=0.5):
        t = np.arange(int(SR * dur)) / SR
        s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t)
        return 0.085 * s * np.exp(-7 * t) * np.minimum(1, t / 0.005)
    def bass(f, dur):
        t = np.arange(int(SR * dur)) / SR; return 0.17 * np.sin(2 * np.pi * f * t) * np.exp(-2 * t) * np.minimum(1, t / 0.01)
    def kick():
        t = np.arange(int(SR * 0.3)) / SR; return 0.4 * np.sin(2 * np.pi * (50 + 100 * np.exp(-25 * t)) * t) * np.exp(-12 * t)
    def snap(): return noise(0.12, 0.12, 30, rng)
    def hat(): x = rng.standard_normal(int(SR * 0.05)); return 0.03 * np.diff(x, prepend=0) * np.exp(-70 * np.arange(len(x)) / SR)
    bar = 4 * beat; t = 0.0; ci = 0; patt = [0, 2, 1, 3, 2, 1, 3, 2]
    while t < total + 0.5:
        ch = prog[ci % 4]
        put(pad([hz(s) for s in ch], bar + 0.3), t)
        put(bass(hz(ch[0] - 24), beat * 1.5), t); put(bass(hz(ch[0] - 24), beat), t + 2.5 * beat)
        for k in range(8): put(pluck(hz(ch[patt[k]] + 12)), t + k * beat / 2)
        for b in range(4):
            put(kick(), t + b * beat) if b in (0, 2) else put(snap(), t + b * beat)
            put(hat(), t + b * beat + beat / 2)
        t += bar; ci += 1
    out = np.convolve(out, np.ones(5) / 5, "same")
    fd = int(SR * 0.6); out[:fd] *= np.linspace(0, 1, fd); out[-fd:] *= np.linspace(1, 0, fd)
    return out

_K = None
def say(text, speed=1.15, voice="am_adam"):
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(TTS_DIR, "kokoro-v1.0.onnx"), os.path.join(TTS_DIR, "voices-v1.0.bin"))
    s, vsr = _K.create(text, voice=voice, speed=speed, lang="en-us")
    s = np.asarray(s, dtype=float); nz = np.where(np.abs(s) > 0.01)[0]
    if len(nz): s = s[max(0, nz[0] - 200): nz[-1] + 1200]
    x = np.linspace(0, len(s) - 1, int(len(s) * SR / vsr))
    s = np.interp(x, np.arange(len(s)), s); return 0.9 * s / max(1e-6, np.abs(s).max())

# ---------- main ----------
def main(cfg_path, out):
    cfg = json.load(open(cfg_path)); qs = cfg["questions"]; n = len(qs)
    seed = cfg.get("seed", 0); rng = np.random.default_rng(seed); bg = make_bg(seed)
    v_hook = say(cfg.get("hook_voice", "Stop scrolling! " + cfg["hook"] + "!"), 1.2)
    v_q = [say(it["q"], 1.18) for it in qs]
    v_cd = say("Three... two... one!", 1.0)
    v_r = [say(it["roast"], 1.15) for it in qs]
    v_end = say(cfg.get("end_voice", "How many did you get? Comment your score, and subscribe, or your brain cells will unsubscribe from you!"), 1.18)
    L = lambda s: len(s) / SR
    hook_d = max(2.4, L(v_hook) + 0.6)
    show_d = [max(1.4, L(v) + 0.2) for v in v_q]
    rev_d = [max(1.8, L(v) + 0.45) for v in v_r]
    end_d = max(3.2, L(v_end) + 0.6)
    total = hook_d + sum(show_d) + n * CD + sum(rev_d) + end_d
    N = int(SR * (total + 0.5)); sfx = np.zeros(N); vox = np.zeros(N)
    def add(buf, sig, at, g=1.0):
        i = int(at * SR)
        if i < N: buf[i:i + len(sig)] += g * sig[: N - i]
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             out + "_v.mp4"], stdin=subprocess.PIPE)
    done = [0]
    def run(dur, fn):
        s = done[0]; tgt = int(round((s / FPS + dur) * FPS))
        for f in range(s, tgt): proc.stdin.write(fn((f - s) / FPS).convert("RGB").tobytes())
        done[0] = tgt
    # hook
    add(sfx, sweep(900, 120, 0.35, 0.45), 0); add(sfx, tone(55, 0.5, 0.7, 6), 0.02); add(sfx, boing(), 0.5)
    add(vox, v_hook, 0.15)
    run(hook_d, lambda t: hook_frame(bg, cfg, t))
    t0 = hook_d
    for i, it in enumerate(qs):
        add(sfx, whoosh(rng), t0)
        for k in range(3): add(sfx, tone(700 + 150 * k, 0.12, 0.25, 25), t0 + 0.32 + 0.18 * k)
        add(vox, v_q[i], t0 + 0.1)
        run(show_d[i], lambda t: q_frame(bg, i, n, it, "show", t))
        cs = t0 + show_d[i]
        add(sfx, drumroll(CD, rng), cs); add(vox, v_cd, cs + 0.05, 0.85)
        run(CD, lambda t: q_frame(bg, i, n, it, "cd", t, CD - t))
        rt = cs + CD
        add(sfx, noise(0.25, 0.35, 12, rng), rt); add(sfx, chime(), rt); add(sfx, boing(), rt + 0.15)
        add(vox, v_r[i], rt + 0.3)
        nudge = (i == 1)
        run(rev_d[i], lambda t: q_frame(bg, i, n, it, "reveal", t, sub_nudge=nudge))
        if nudge: add(sfx, tone(1318, 0.25, 0.2, 10), rt + 0.4)
        t0 = rt + rev_d[i]
    add(sfx, sweep(300, 900, 0.3, 0.3), t0); add(sfx, tone(1500, 0.06, 0.4, 60), t0 + 1.6)  # tap click
    add(sfx, chime(), t0 + 1.65); add(vox, v_end, t0 + 0.2)
    run(end_d, lambda t: end_frame(bg, t))
    proc.stdin.close(); proc.wait()
    env = np.convolve(np.abs(vox), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.6 * np.clip(env / 0.05, 0, 1)
    mus = music(total, seed)[:N]; mus = np.pad(mus, (0, N - len(mus)))
    audio = 0.5 * sfx + 1.0 * vox + 0.9 * mus * duck
    audio = audio / max(1.0, np.abs(audio).max() / 0.92)
    with wave.open(out + "_a.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((audio * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + "_v.mp4", "-i", out + "_a.wav", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    os.remove(out + "_v.mp4"); os.remove(out + "_a.wav")
    print("done", out, round(total, 1), "s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
