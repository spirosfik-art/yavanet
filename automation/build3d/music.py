# Μουσική για τα 3D reels: ζεστό pad + «μπουζούκι» (Karplus-Strong) + whoosh στις αλλαγές + καμπανάκια το βράδυ.
#   python3 music.py <cuts_json> <out.wav>   cuts_json: {"bpm":..,"cuts":[t1,t2,...],"total":T,"night":t6}
import sys, json, numpy as np
SR = 44100
cfg = json.load(open(sys.argv[1])); out = sys.argv[2]
T = cfg["total"]; BEAT = 60 / cfg["bpm"]; N = int(SR * (T + 1.5))
rng = np.random.default_rng(3)
mix = np.zeros((N, 2))

def note(m): return 440 * 2 ** ((m - 69) / 12)
def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i >= N: return
    l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    mix[i:j, 0] += sig[: j - i] * gain * l; mix[i:j, 1] += sig[: j - i] * gain * r

def onepole_lp(x, a):
    y = np.empty_like(x); s = 0.0
    for k in range(len(x)): s += a * (x[k] - s); y[k] = s
    return y

# --- pad (Dm Bb C A ...) ---
D, Bb, C, Am, A, Dmaj = [50, 53, 57, 62], [46, 50, 53, 58], [48, 52, 55, 60], [45, 52, 57, 60], [45, 49, 52, 57], [50, 54, 57, 62]
BAR = 4 * BEAT
prog = [D, Bb, C, A, D, Bb, C, A, Dmaj, Dmaj]
POP = cfg.get("style") == "pop"
if POP:
    Cm_, G_, Am_, F_ = [48, 52, 55, 60], [43, 50, 55, 59], [45, 52, 57, 60], [41, 48, 53, 57]
    prog = [Cm_, G_, Am_, F_] * 8; Dmaj = Cm_
nbars = int(np.ceil(T / BAR)) + 1
for b in range(nbars):
    ch = prog[min(b, len(prog) - 1)] if b < nbars - 1 else Dmaj
    if (b + 1) * BAR > T: ch = Dmaj
    dur = BAR + 0.6; t = np.arange(int(dur * SR)) / SR
    env = np.minimum(1, t / 0.35) * np.minimum(1, (dur - t) / 0.6)
    s = np.zeros_like(t)
    for m in ch:
        f = note(m)
        for det in (-0.12, 0.12):
            ph = 2 * np.pi * f * (1 + det / 100) * t
            s += np.sin(ph) * .6 + .25 * np.sin(2 * ph) + .1 * np.sin(3 * ph)
    s = onepole_lp(s * env, 0.08)
    add(s / 14, b * BAR, 1.0)
    # μπάσο
    f = note(ch[0] - 12); bt = np.arange(int(BAR * SR)) / SR
    bass = (np.sin(2 * np.pi * f * bt) + .3 * np.sin(4 * np.pi * f * bt)) * np.exp(-bt * 1.2) * np.minimum(1, bt / .01)
    add(bass * .22, b * BAR)

# --- «μπουζούκι»: αρπέζ σε όγδοα με Karplus-Strong και tremolo ---
def pluck(f, dur=0.9, bright=0.5):
    n = int(SR / f); buf = rng.uniform(-1, 1, n); out_ = np.zeros(int(dur * SR))
    for k in range(len(out_)):
        v = buf[k % n]; out_[k] = v
        buf[k % n] = 0.4985 * (v + buf[(k + 1) % n])
    return out_ * np.exp(-np.arange(len(out_)) / SR * 2.2)
cache = {}
def pl(m):
    if m not in cache: cache[m] = pluck(note(m))
    return cache[m]
k = 0; t = 0.0
while t < T - 0.4:
    b = int(t // BAR); ch = prog[min(b, len(prog) - 1)]
    if (b + 1) * BAR > T: ch = Dmaj
    tones = [m + 12 for m in ch] + [ch[1] + 24]
    pat = [0, 2, 1, 3, 4, 3, 2, 1]
    m = tones[pat[k % 8] % len(tones)]
    g = .32 if k % 2 == 0 else .22
    add(pl(m), t, g, pan=-.25)
    if k % 8 == 6: add(pl(m), t + BEAT / 4, .16, pan=-.25)   # tremolo
    k += 1; t += BEAT / 2

# --- ρυθμός (μόνο στο pop): kick, clap, hi-hat ---
if POP:
    def kick():
        t_ = np.arange(int(.35 * SR)) / SR; f = 45 + 95 * np.exp(-t_ * 30)
        return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t_ * 9)
    def hat():
        n = int(.05 * SR); x = rng.normal(0, 1, n); x = x - np.concatenate([[0], x[:-1]])
        return x * np.exp(-np.arange(n) / SR * 90) * .5
    def clap():
        n = int(.18 * SR); x = rng.normal(0, 1, n); x = x - np.concatenate([[0], x[:-1]]) * .6
        env = np.exp(-np.arange(n) / SR * 22); return x * env * .6
    K, H, CL = kick(), hat(), clap()
    t = BAR  # μπαίνει μετά το πρώτο μέτρο
    i = 0
    while t < T - BAR * .5:
        add(K, t, .55)
        if i % 2 == 1: add(CL, t, .25, pan=.1)
        add(H, t + BEAT / 2, .18, pan=.3); add(H, t, .1, pan=.3)
        t += BEAT; i += 1

# --- whoosh πριν από κάθε αλλαγή + «τικ» όταν βγαίνει η ετικέτα ---
def whoosh(dur=0.45):
    n = int(dur * SR); x = rng.normal(0, 1, n); y = np.zeros(n); lp = bp = 0.0
    for i in range(n):
        p = i / n; fc = 300 + 5200 * p ** 2; f = 2 * np.sin(np.pi * fc / SR); q = .35
        hp = x[i] - lp - q * bp; bp += f * hp; lp += f * bp; y[i] = bp
    env = np.sin(np.pi * np.linspace(0, 1, n)) ** 2 * np.linspace(.4, 1, n)
    return y * env / 6
W = whoosh()
def tick(f=1400):
    t_ = np.arange(int(.09 * SR)) / SR
    return (np.sin(2 * np.pi * f * t_) + .4 * np.sin(2 * np.pi * f * 2.01 * t_)) * np.exp(-t_ * 45)
for i, c in enumerate(cfg["cuts"]):
    add(W, c - 0.38, .9, pan=.2 if i % 2 else -.2)
    add(tick(1300 + 60 * i), c + 0.06, .22)
add(tick(1250), 0.15, .2)

# --- καμπανάκια όταν ανάβουν τα φώτα ---
def bell(f):
    t_ = np.arange(int(1.6 * SR)) / SR
    return sum(a * np.sin(2 * np.pi * f * r * t_) * np.exp(-t_ * d) for a, r, d in [(1, 1, 3), (.5, 2.76, 5), (.25, 5.4, 8)])
if cfg.get("night") is not None:
    for j, m in enumerate([86, 90, 93, 98, 93]):
        add(bell(note(m)), cfg["night"] + 0.05 + j * BEAT / 2, .07, pan=(-.5 + j * .25))

# --- αντήχηση + τελικό σβήσιμο ---
irn = int(1.1 * SR); ir = rng.normal(0, 1, irn) * np.exp(-np.arange(irn) / SR * 4.5); ir[0] = 0
from numpy.fft import rfft, irfft
L = N + irn
def conv(x): return irfft(rfft(x, L) * rfft(ir, L), L)[:N]
wet = np.stack([conv(mix[:, 0]), conv(mix[:, 1])], 1) * .012
y = mix + wet
end = int(T * SR); fade = int(1.2 * SR)
y[end - fade:end] *= np.linspace(1, 0, fade)[:, None]; y[end:] = 0
y = y[:end]
y = y / (np.abs(y).max() + 1e-9) * 0.7
import wave
with wave.open(out, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((y * 32767).astype("<i2").tobytes())
print("✓ music", out, f"{T:.2f}s")
