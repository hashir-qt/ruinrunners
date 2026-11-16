"""Episode soundtrack v2: dialogue + ambience + synth score + beam + sting, and burned-caption file.
D:/rr_assets/tts_venv/Scripts/python.exe tools/ep_mix2.py episodes/ep01 timeline_v2.json mix_v2.wav caps_v2.ass
Prints the title-card length it expects (seconds).
"""
import sys, json, numpy as np, soundfile as sf, librosa
from scipy.signal import butter, lfilter

EP, TL, OUT, CAPS = sys.argv[1:5]
SR = 48000
tl = json.load(open(f"{EP}/{TL}"))
L = {x["n"]: x for x in tl["lines"]}
END = tl["end"]
sting = L.get(119)
TITLE = (sting["dur"] + 4.2) if sting else 4.5
total = END + TITLE
n_tot = int(total * SR) + SR
t = np.arange(n_tot) / SR
dlg = np.zeros(n_tot); bed = np.zeros(n_tot); mus = np.zeros(n_tot); fx = np.zeros(n_tot)


def load(p):
    a, sr = sf.read(p, always_2d=False)
    if a.ndim > 1: a = a.mean(1)
    return librosa.resample(a.astype(np.float32), orig_sr=sr, target_sr=SR) if sr != SR else a


def filt(a, hz, kind="low"):
    b, a_ = butter(2, hz / (SR / 2), kind); return lfilter(b, a_, a)


def env(t0, t1, fi=1.5, fo=1.5):
    return np.clip((t - t0) / fi, 0, 1) * np.clip((t1 - t) / fo, 0, 1)


def echo(a, taps):
    e = np.zeros(len(a) + int(0.8 * SR)); e[:len(a)] += a
    for dly, g in taps:
        o = int(dly * SR); e[o:o + len(a)] += a * g
    return e


# ---------------- dialogue
for x in tl["lines"]:
    a = load(x["file"])
    a = a / (np.abs(a).max() + 1e-9) * 0.7
    n = x["n"]
    if n == 31:      # Cass from the stairwell
        a = echo(filt(a, 2500) * 0.5, ((0.11, 0.35), (0.23, 0.2), (0.37, 0.1)))
    if n == 101:     # opening voice over: close, a touch of room
        a = echo(a, ((0.09, 0.12), (0.19, 0.06)))
    if n == 119:     # Seraphine: big cold hall
        a = echo(a * 0.9, ((0.13, 0.3), (0.29, 0.2), (0.47, 0.12), (0.7, 0.06)))
    s = int(x["t0"] * SR)
    dlg[s:s + len(a)] += a[:n_tot - s]

# ---------------- ambience (sea + wind), out at the smash cut
amb = load(f"{EP}/scene_test/ambience.wav")
xf = int(1.5 * SR); pos = 0; ramp = np.linspace(0, 1, xf)
while pos < n_tot:
    seg = amb.copy(); seg[:xf] *= ramp; seg[-xf:] *= ramp[::-1]
    m = min(len(seg), n_tot - pos); bed[pos:pos + m] += seg[:m] * 0.4
    pos += len(seg) - xf
bed *= (t < END)

# ---------------- score: soft detuned pad, chords in A minor
CH = {"Am": (110, 130.81, 164.81, 220), "F": (87.31, 130.81, 174.61, 220), "C": (130.81, 164.81, 196, 261.63),
      "G": (98, 123.47, 146.83, 196), "Dm": (73.42, 110, 146.83, 174.61), "E": (82.41, 123.47, 164.81, 207.65)}


def pad(chord, t0, t1, gain, fi=2.0, fo=2.5, bright=700):
    a = np.zeros(n_tot)
    for f in CH[chord]:
        for det in (-0.6, 0.0, 0.7):
            ph = 2 * np.pi * (f + det) * t
            a += np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)
    return filt(a, bright) * env(t0, t1, fi, fo) * gain / 12


def seq(t0, t1, chords, bar=6.0, gain=0.1, bright=700):
    a = np.zeros(n_tot); k = 0; c0 = t0
    while c0 < t1:
        c1 = min(c0 + bar, t1)
        a += pad(chords[k % len(chords)], c0 - 0.6, c1 + 0.9, gain, 1.2, 1.5, bright)
        c0 += bar; k += 1
    return a * env(t0, t1 + 1.0, 2.0, 2.0)


T = lambda n, k="t0": L[n][k]
mus += seq(0.0, T(3), ["Am", "F"], gain=0.11)                                   # the hook
mus += seq(T(8), T(15), ["Dm", "Am"], gain=0.07, bright=500)                    # the Origin reveal
mus += seq(T(23), T(106), ["F", "Am"], gain=0.1)                                # his dad
mus += seq(T(27), T(32, "t1") + 0.5, ["Dm", "E"], gain=0.09, bright=450)        # the theft
mus += seq(T(32, "t1") + 0.5, T(116, "t1"), ["Am", "F", "C", "G"], gain=0.13, bright=900)   # what's left
# pulse under the last act
beat = (np.sin(2 * np.pi * 55 * t) * np.exp(-((t * 1.5) % 1.0) * 9)) * env(T(112), T(116, "t1"), 3, 0.3) * 0.16
mus += beat
# the beam: rising tone + shimmer + low rumble, hard stop at the cut
b0 = T(116, "t1") + 0.7
k = np.clip(t - b0, 0, None)
rise = np.sin(2 * np.pi * (110 * k + 28 * k ** 2)) * np.clip(k / 3.0, 0, 1) ** 2
shim = (np.sin(2 * np.pi * 880 * t) + np.sin(2 * np.pi * 1318.5 * t) + np.sin(2 * np.pi * 1760 * t)) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * t))
rumb = filt(np.random.RandomState(1).randn(n_tot), 90)
on = (t >= b0) & (t < END)
fx += (rise * 0.12 + shim * 0.035 * np.clip(k / 1.5, 0, 1) + rumb * 0.9 * np.clip(k / 2.0, 0, 1)) * on
fx += pad("Am", b0, END, 0.3, 2.5, 0.02, 1400)
# sting on the smash cut + cold drone under the title
s = int(END * SR) - int(0.05 * SR)
kk = np.arange(int(4 * SR)) / SR
boom = np.sin(2 * np.pi * (58 - 14 * kk) * kk) * np.exp(-kk * 1.3) + filt(np.random.RandomState(2).randn(len(kk)), 800) * np.exp(-kk * 6) * 0.5
fx[s:s + len(kk)] += boom[:n_tot - s] * 0.5
fx += pad("Dm", END + 0.8, total - 0.2, 0.12, 2.0, 1.5, 380)

# ---------------- duck music and ambience under speech, sum
dn = np.convolve(np.abs(dlg), np.ones(7200) / 7200, mode="same")
duck = 1 - 0.55 * np.clip(dn / 0.05, 0, 1)
out = dlg + (bed + mus) * duck + fx * (1 - 0.3 * np.clip(dn / 0.05, 0, 1))
out = np.tanh(out * 1.1) / 1.1
out = out / (np.abs(out).max() + 1e-9) * 0.9
sf.write(f"{EP}/audio/{OUT}", out[:int(total * SR)].astype(np.float32), SR)

# ---------------- captions (.ass): short chunks, bold white, dark outline, lower third
def ts(x):
    h = int(x // 3600); m = int(x % 3600 // 60); s_ = x % 60
    return f"{h}:{m:02d}:{s_:05.2f}"


COL = {"WREN": "&H00FFFFFF", "CASS": "&H0078D2FF", "MARA": "&H00E6C8FF", "SERA": "&H00D0D0FF"}
head = """[Script Info]
ScriptType: v4.00+
PlayResX: 1920
PlayResY: 1080
WrapStyle: 2

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Cap,Arial Black,70,&H00FFFFFF,&H00FFFFFF,&H00101010,&H80000000,-1,0,0,0,100,100,1,0,1,5,2,2,80,80,96,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
for x in tl["lines"]:
    words = x["text"].replace("...", "\u2026").split()
    chunks = []; cur = []
    for w in words:
        cur.append(w)
        if len(cur) >= 4 or (w[-1] in ".?!\u2026," and len(cur) >= 2):
            chunks.append(" ".join(cur)); cur = []
    if cur: chunks.append(" ".join(cur))
    tot = sum(len(c) + 2 for c in chunks)
    c0 = x["t0"]
    for c in chunks:
        d = x["dur"] * (len(c) + 2) / tot
        txt = c.upper().replace("\u2026", "...")
        ev.append(f"Dialogue: 0,{ts(c0)},{ts(c0 + d + 0.04)},Cap,,0,0,0,,{{\\c{COL[x['who']]}&\\fad(40,0)}}{txt}")
        c0 += d
open(f"{EP}/renders/{CAPS}", "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
print("TITLE_SECONDS", round(TITLE, 2), "TOTAL", round(total, 2))
