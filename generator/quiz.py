"""Brain Blitz quiz Short generator. Usage: python3 quiz.py quiz.json out.mp4"""
import json, sys, subprocess, wave, os
TTS_DIR = os.environ.get("TTS_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), "tts"))
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

W, H, FPS = 1080, 1920, 30
F = "/usr/share/fonts/truetype/google-fonts/Poppins-Bold.ttf"
P1, P2 = (88, 28, 220), (190, 40, 210)
YEL, WHITE, DARK = (255, 214, 10), (255, 255, 255), (30, 10, 70)
GREEN, RED = (40, 200, 110), (230, 60, 90)
font = lambda s: ImageFont.truetype(F, s)

# timing
HOOK, QSHOW, CD, REVEAL, END = 2.0, 1.5, 3.0, 1.6, 2.6

def make_bg():
    y = np.linspace(0, 1, H)[:, None]; x = np.linspace(0, 1, W)[None, :]
    t = (x * 0.4 + y * 0.6)[..., None]
    arr = (np.array(P1) + (np.array(P2) - np.array(P1)) * t).astype(np.uint8)
    img = Image.fromarray(arr).convert("RGBA")
    ov = Image.new("RGBA", (W, H)); d = ImageDraw.Draw(ov)
    rng = np.random.default_rng(3)
    for _ in range(40):
        cx, cy = rng.integers(0, W), rng.integers(0, H)
        d.text((cx, cy), "?", font=font(int(rng.integers(50, 130))), fill=(255, 255, 255, 35), anchor="mm")
    return Image.alpha_composite(img, ov)

def bolt(d, cx, cy, s, fill=YEL):
    pts = [(0.15, -1), (-0.55, 0.12), (-0.05, 0.12), (-0.2, 1), (0.55, -0.15), (0.05, -0.15), (0.3, -1)]
    d.polygon([(cx + a * s, cy + b * s) for a, b in pts], fill=fill, outline=DARK, width=6)

def wrap(d, text, f, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        t = (cur + " " + w).strip()
        if d.textlength(t, font=f) <= maxw: cur = t
        else: lines.append(cur); cur = w
    lines.append(cur); return lines

def header(d):
    bolt(d, 300, 150, 55)
    d.text((W // 2 + 30, 150), "BRAIN BLITZ", font=font(78), fill=WHITE, anchor="mm", stroke_width=6, stroke_fill=DARK)

def ease(t): return 1 - (1 - min(max(t, 0), 1)) ** 3

def hook_frame(bg, q, t):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d)
    s = 0.6 + 0.4 * ease(t / 0.35)
    f = font(int(120 * s))
    lines = wrap(d, q["hook"], f, 950)
    y0 = H // 2 - (len(lines) - 1) * 75
    for i, ln in enumerate(lines):
        d.text((W // 2, y0 + i * 150), ln, font=f, fill=YEL if i == len(lines) - 1 else WHITE, anchor="mm", stroke_width=8, stroke_fill=DARK)
    d.text((W // 2, H - 380), "Answer before the timer!", font=font(54), fill=WHITE, anchor="mm")
    return im

def q_frame(bg, i, n, item, phase, t, cd_left=None):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d)
    d.rounded_rectangle([W // 2 - 110, 250, W // 2 + 110, 330], 40, fill=DARK)
    d.text((W // 2, 290), f"{i + 1}/{n}", font=font(48), fill=YEL, anchor="mm")
    # question card
    slide = ease(t / 0.3) if phase == "show" else 1
    off = int((1 - slide) * 300)
    d.rounded_rectangle([70, 400 + off, W - 70, 850 + off], 50, fill=WHITE, outline=DARK, width=8)
    f = font(66); lines = wrap(d, item["q"], f, 840)
    cy = 625 + off - (len(lines) - 1) * 42
    for k, ln in enumerate(lines):
        d.text((W // 2, cy + k * 84), ln, font=f, fill=DARK, anchor="mm")
    # options
    for k, opt in enumerate(item["options"]):
        y = 960 + k * 190
        a = ease((t - 0.15 * k) / 0.3) if phase == "show" else 1
        if a <= 0: continue
        x_off = int((1 - a) * 900)
        fill, txt = YEL, DARK
        if phase == "reveal":
            if k == item["answer"]: fill, txt = GREEN, WHITE
            else: fill, txt = (150, 120, 200), (90, 70, 140)
        d.rounded_rectangle([110 + x_off, y, W - 110 + x_off, y + 150], 75, fill=fill, outline=DARK, width=7)
        d.text((190 + x_off, y + 75), "ABC"[k], font=font(64), fill=txt, anchor="mm")
        d.text((W // 2 + 40 + x_off, y + 75), opt, font=font(62), fill=txt, anchor="mm")
        if phase == "reveal" and k == item["answer"]:
            d.text((W - 190, y + 75), "✓", font=ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 80), fill=WHITE, anchor="mm")
    # timer
    if phase == "cd":
        num = int(np.ceil(cd_left)); frac = cd_left - (num - 1)
        r = 120; cx, cy2 = W // 2, 1640
        d.ellipse([cx - r, cy2 - r, cx + r, cy2 + r], fill=DARK)
        d.arc([cx - r + 10, cy2 - r + 10, cx + r - 10, cy2 + r - 10], -90, -90 + 360 * (cd_left / CD), fill=YEL if num > 1 else RED, width=18)
        d.text((cx, cy2), str(num), font=font(int(110 + 30 * (frac - 0.8) * (frac > 0.8))), fill=WHITE, anchor="mm")
    if phase == "reveal" and item.get("fact"):
        f2 = font(44); ls = wrap(d, item["fact"], f2, 900)
        for k, ln in enumerate(ls):
            d.text((W // 2, 1600 + k * 60), ln, font=f2, fill=WHITE, anchor="mm", stroke_width=4, stroke_fill=DARK)
    return im

def end_frame(bg, t, text):
    im = bg.copy(); d = ImageDraw.Draw(im); header(d)
    s = 0.7 + 0.3 * ease(t / 0.3)
    for k, ln in enumerate(["How many did", "you get right?"]):
        d.text((W // 2, 820 + k * 150), ln, font=font(int(115 * s)), fill=WHITE, anchor="mm", stroke_width=8, stroke_fill=DARK)
    d.rounded_rectangle([140, 1150, W - 140, 1300], 75, fill=YEL, outline=DARK, width=7)
    d.text((W // 2, 1225), text, font=font(62), fill=DARK, anchor="mm")
    return im

def tone(freq, dur, sr, vol=0.5, decay=8):
    t = np.arange(int(sr * dur)) / sr
    return vol * np.sin(2 * np.pi * freq * t) * np.exp(-decay * t)

def music(total, sr, seed=0):
    """Soft lo-fi loop: maj7 pads, plucked arpeggio, warm bass, light drums."""
    rng = np.random.default_rng(seed)
    key = [0, 2, -3, 5, -1, 3][seed % 6]
    bpm = [84, 88, 92, 80, 86, 90][seed % 6]
    beat = 60 / bpm
    progs = [[[5, 9, 12, 16], [4, 7, 11, 14], [2, 5, 9, 12], [0, 4, 7, 11]],
             [[0, 4, 7, 11], [9, 12, 16, 19], [5, 9, 12, 16], [7, 11, 14, 17]],
             [[9, 12, 16, 19], [5, 9, 12, 16], [0, 4, 7, 11], [7, 11, 14, 17]]]
    prog = progs[seed % 3]
    hz = lambda semi: 261.63 * 2 ** ((semi + key) / 12)
    n = int(sr * (total + 0.5)); out = np.zeros(n)
    def put(sig, at):
        i = int(at * sr)
        if i >= n: return
        out[i:i + len(sig)] += sig[: n - i]
    def pad(freqs, dur):
        t = np.arange(int(sr * dur)) / sr
        env = np.minimum(1, t / 0.4) * np.minimum(1, (dur - t) / 0.4)
        s = sum(np.sin(2 * np.pi * f * d * t) for f in freqs for d in (0.997, 1.003))
        return 0.035 * s * env
    def pluck(f, dur=0.6):
        t = np.arange(int(sr * dur)) / sr
        s = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.1 * np.sin(6 * np.pi * f * t)
        return 0.09 * s * np.exp(-6 * t) * np.minimum(1, t / 0.005)
    def bass(f, dur):
        t = np.arange(int(sr * dur)) / sr
        return 0.16 * np.sin(2 * np.pi * f * t) * np.exp(-1.5 * t) * np.minimum(1, t / 0.01)
    def kick():
        t = np.arange(int(sr * 0.3)) / sr
        return 0.35 * np.sin(2 * np.pi * (50 + 90 * np.exp(-25 * t)) * t) * np.exp(-12 * t)
    def hat():
        t = np.arange(int(sr * 0.05)) / sr
        x = rng.standard_normal(len(t)); x = np.diff(x, prepend=0)
        return 0.025 * x * np.exp(-70 * t)
    bar = 4 * beat; t = 0.0; ci = 0
    patt = [0, 1, 2, 3, 2, 1, 3, 2]
    while t < total + 0.5:
        ch = prog[ci % 4]
        put(pad([hz(s) for s in ch], bar + 0.4), t)
        put(bass(hz(ch[0] - 24), bar * 0.95), t)
        put(bass(hz(ch[0] - 24), beat * 1.4), t + 2.5 * beat)
        for k in range(8):
            put(pluck(hz(ch[patt[k]] + 12)), t + k * beat / 2)
        for b in range(4):
            if b in (0, 2): put(kick(), t + b * beat)
            put(hat(), t + b * beat + beat / 2)
        t += bar; ci += 1
    # gentle lowpass + fades
    k = np.ones(6) / 6; out = np.convolve(out, k, mode="same")
    fade = int(sr * 0.8); out[:fade] *= np.linspace(0, 1, fade); out[-fade:] *= np.linspace(1, 0, fade)
    return out

_K = None
def say(text, sr, speed=1.1, voice="am_adam"):
    global _K
    if _K is None:
        from kokoro_onnx import Kokoro
        _K = Kokoro(os.path.join(TTS_DIR, "kokoro-v1.0.onnx"), os.path.join(TTS_DIR, "voices-v1.0.bin"))
    s, vsr = _K.create(text, voice=voice, speed=speed, lang="en-us")
    s = np.asarray(s, dtype=float)
    nz = np.where(np.abs(s) > 0.01)[0]
    if len(nz): s = s[max(0, nz[0] - 200): nz[-1] + 1200]
    x = np.linspace(0, len(s) - 1, int(len(s) * sr / vsr))
    s = np.interp(x, np.arange(len(s)), s)
    return 0.85 * s / max(1e-6, np.abs(s).max())

REACTS = ["It's {a}!", "The answer is... {a}!", "Yep, it's {a}!", "Boom! {a}!", "It's {a}! Did you get it?"]

def main(cfg_path, out):
    cfg = json.load(open(cfg_path))
    qs = cfg["questions"]; n = len(qs)
    bg = make_bg(); sr = 44100; seed = cfg.get("seed", 0)
    v_hook = say(cfg["hook"] + "!", sr, 1.15)
    v_q = [say(it["q"], sr, 1.12) for it in qs]
    v_r = [say(REACTS[(seed + i) % len(REACTS)].format(a=it["options"][it["answer"]]), sr, 1.1) for i, it in enumerate(qs)]
    v_end = say("How many did you get right? Comment your score!", sr, 1.15)
    L = lambda s: len(s) / sr
    hook_d = max(HOOK, L(v_hook) + 0.35)
    show_d = [max(QSHOW, L(v) + 0.25) for v in v_q]
    rev_d = [max(REVEAL, L(v) + 0.4) for v in v_r]
    end_d = max(END, L(v_end) + 0.5)
    total = hook_d + sum(show_d) + n * CD + sum(rev_d) + end_d
    N = int(sr * (total + 0.5))
    sfx = np.zeros(N); vox = np.zeros(N)
    def add(buf, sig, at):
        i = int(at * sr); buf[i:i + len(sig)] += sig[: N - i]
    proc = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}",
                             "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                             out + "_v.mp4"], stdin=subprocess.PIPE)
    def emit(img): proc.stdin.write(img.convert("RGB").tobytes())
    frames_done = [0]
    def run(dur, fn):
        start = frames_done[0]; target = int(round((start / FPS + dur) * FPS))
        for f in range(start, target): emit(fn((f - start) / FPS))
        frames_done[0] = target
    add(sfx, tone(880, 0.25, sr, 0.4) + tone(1320, 0.25, sr, 0.3), 0)
    add(vox, v_hook, 0.1)
    run(hook_d, lambda t: hook_frame(bg, cfg, t))
    t0 = hook_d
    for i, it in enumerate(qs):
        add(sfx, tone(600, 0.15, sr, 0.3, 20), t0)
        add(vox, v_q[i], t0 + 0.1)
        run(show_d[i], lambda t: q_frame(bg, i, n, it, "show", t))
        cs = t0 + show_d[i]
        for s in range(3): add(sfx, tone(1000, 0.08, sr, 0.35, 40), cs + s)
        run(CD, lambda t: q_frame(bg, i, n, it, "cd", t, CD - t))
        rt = cs + CD
        add(sfx, tone(1046, 0.6, sr, 0.35, 5) + np.pad(tone(1568, 0.45, sr, 0.3, 5), (int(0.15 * sr), 0))[: int(0.6 * sr)], rt)
        add(vox, v_r[i], rt + 0.2)
        run(rev_d[i], lambda t: q_frame(bg, i, n, it, "reveal", t))
        t0 = rt + rev_d[i]
    add(sfx, tone(784, 0.3, sr, 0.35) + tone(1175, 0.3, sr, 0.25), t0)
    add(vox, v_end, t0 + 0.2)
    run(end_d, lambda t: end_frame(bg, t, cfg.get("cta", "Comment your score!")))
    proc.stdin.close(); proc.wait()
    # duck music under the voice
    env = np.convolve(np.abs(vox), np.ones(4410) / 4410, mode="same")
    duck = 1 - 0.55 * np.clip(env / 0.05, 0, 1)
    mus = music(total, sr, seed)[:N]; mus = np.pad(mus, (0, N - len(mus)))
    audio = 0.45 * sfx + 0.9 * vox + mus * duck
    audio = audio / max(1.0, np.abs(audio).max() / 0.9)
    with wave.open(out + "_a.wav", "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((audio * 32767).astype(np.int16).tobytes())
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", out + "_v.mp4", "-i", out + "_a.wav", "-c:v", "copy",
                    "-c:a", "aac", "-b:a", "160k", "-shortest", out], check=True)
    print("done", out, round(total, 1), "s")

if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
