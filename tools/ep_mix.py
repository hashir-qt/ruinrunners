"""Mix an episode soundtrack from timeline.json: dialogue + looping ambience + drone + title sting.
D:/rr_assets/tts_venv/Scripts/python.exe tools/ep_mix.py episodes/ep01 [title_seconds]
"""
import sys, json, numpy as np, soundfile as sf, librosa
from scipy.signal import butter, lfilter

EP = sys.argv[1]
TITLE = float(sys.argv[2]) if len(sys.argv) > 2 else 4.0
SR = 48000
tl = json.load(open(f"{EP}/timeline.json"))
total = tl["end"] + TITLE + 0.5
mix = np.zeros(int(total * SR) + SR)
dlg = np.zeros_like(mix)


def load(p):
    a, sr = sf.read(p, always_2d=False)
    if a.ndim > 1: a = a.mean(1)
    return librosa.resample(a.astype(np.float32), orig_sr=sr, target_sr=SR) if sr != SR else a


def lp(a, hz):
    b, a_ = butter(2, hz / (SR / 2)); return lfilter(b, a_, a)


for L in tl["lines"]:
    a = load(L["file"])
    a = a / (np.abs(a).max() + 1e-9) * 0.7
    if L["n"] == 31:                       # Cass shouting from the stairwell: far, muffled, echo
        a = lp(a, 2500) * 0.5
        e = np.zeros(len(a) + int(0.5 * SR)); e[:len(a)] += a
        for dly, g in ((0.11, 0.35), (0.23, 0.2), (0.37, 0.1)):
            o = int(dly * SR); e[o:o + len(a)] += a * g
        a = e
    if L["n"] == 15:
        a = a * 0.85
    s = int(L["t0"] * SR)
    dlg[s:s + len(a)] += a[:len(dlg) - s]
# ambience loop with crossfades
amb = load(f"{EP}/scene_test/ambience.wav")
xf = int(1.5 * SR); pos = 0; ramp = np.linspace(0, 1, xf)
while pos < len(mix):
    seg = amb.copy()
    seg[:xf] *= ramp; seg[-xf:] *= ramp[::-1]
    n = min(len(seg), len(mix) - pos); mix[pos:pos + n] += seg[:n] * 0.45
    pos += len(seg) - xf
end_amb = int(tl["end"] * SR)
mix[end_amb:] *= np.linspace(1, 0.15, len(mix) - end_amb) ** 2
# duck ambience under dialogue
env = np.convolve(np.abs(dlg), np.ones(4800) / 4800, mode="same")
mix *= 1 - 0.5 * np.clip(env / 0.05, 0, 1)
# drone: starts when Cass leaves (line 31), swells to the cut
t = np.arange(len(mix)) / SR
d0 = [L for L in tl["lines"] if L["n"] == 31][0]["t0"]
drone = (np.sin(2 * np.pi * 55 * t) + 0.5 * np.sin(2 * np.pi * 82.4 * t) + 0.3 * np.sin(2 * np.pi * 110.3 * t + np.sin(t * 0.7)))
g = np.clip((t - d0) / 20, 0, 1) * (t < tl["end"])
mix += lp(drone, 400) * g * 0.07
# sting on the smash cut
s = int(tl["end"] * SR) - int(0.6 * SR)
k = np.arange(int(3 * SR)) / SR
boom = np.sin(2 * np.pi * (60 - 20 * k) * k) * np.exp(-k * 1.6) + lp(np.random.randn(len(k)), 900) * np.exp(-k * 5) * 0.4
mix[s:s + len(k)] += boom * 0.25
out = mix + dlg
out = out / (np.abs(out).max() + 1e-9) * 0.89
sf.write(f"{EP}/audio/mix.wav", out.astype(np.float32), SR)
print("MIX", len(out) / SR)
