"""Generate dialogue for an episode script.
1) Character timbre: a synthetic Kokoro preset voice (Apache-2.0, not a real person) speaks a neutral
   reference paragraph -> voices/ref_<char>.wav  (locked voice reference)
2) Performance: Chatterbox (MIT) speaks every line with that reference, exaggeration per line.
3) QA: faster-whisper transcribes each take; best word match wins -> voices/<ep>/line_NN.wav
D:/rr_assets/tts_venv/Scripts/python.exe voices/gen_lines.py episodes/ep01/script_ep01_v1.md ep01 [takes]
"""
import sys, os, re, json, difflib
import numpy as np, soundfile as sf

ROOT = r"D:/All Projects/Ruin-Runners"
VO = ROOT + "/voices"
script, ep = sys.argv[1], sys.argv[2]
TAKES = int(sys.argv[3]) if len(sys.argv) > 3 else 2
OUT = f"{VO}/{ep}"; os.makedirs(OUT, exist_ok=True)

CAST = {  # kokoro preset, speed, chatterbox cfg_weight (lower = slower, more deliberate)
    "WREN": ("am_michael", 1.0, 0.5),
    "CASS": ("am_puck", 1.05, 0.45),
    "MARA": ("af_nicole", 0.95, 0.5),
    "SERA": ("bf_emma", 0.9, 0.35),
}
REF_TEXT = ("Okay, so here's the thing. I've been out here for three days, and honestly? "
            "I'm tired, I'm hungry, and I still think we can pull this off. Just trust me on this one.")

lines = []
for row in open(script, encoding="utf-8"):
    m = re.match(r"\|\s*(\d+)\s*\|\s*(WREN|CASS|MARA|SERA)\s*\|\s*(.+?)\s*\|\s*(.*?)\s*\|\s*([\d.]+)\s*\|", row)
    if m:
        lines.append({"n": int(m[1]), "who": m[2], "text": m[3], "note": m[4], "ex": float(m[5])})
print("LINES", len(lines))

# ---- 1) references
import torch
torch.set_num_threads(4)
for who, (preset, spd, _) in CAST.items():
    ref = f"{VO}/ref_{who.lower()}.wav"
    if os.path.exists(ref):
        continue
    from kokoro import KPipeline
    pipe = KPipeline(lang_code="b" if preset.startswith("b") else "a")
    audio = np.concatenate([a for _, _, a in pipe(REF_TEXT, voice=preset, speed=spd)])
    sf.write(ref, audio, 24000)
    print("REF", who, len(audio) / 24000)

# ---- 2) performance
from chatterbox.tts import ChatterboxTTS
_load = torch.load
torch.load = lambda *a, **k: _load(*a, **dict(k, map_location="cpu"))
model = ChatterboxTTS.from_pretrained(device="cpu")
from faster_whisper import WhisperModel
asr = WhisperModel("base.en", device="cpu", compute_type="int8")


def norm(s):
    return re.sub(r"[^a-z' ]", " ", s.lower()).split()


def trim(w, sr, thr=0.012):
    a = np.abs(w)
    idx = np.where(a > thr)[0]
    if len(idx) == 0:
        return w
    pad = int(0.06 * sr)
    return w[max(0, idx[0] - pad): min(len(w), idx[-1] + pad)]


meta = []
for L in lines:
    final = f"{OUT}/line_{L['n']:02d}.wav"
    if os.path.exists(final):
        d, sr = sf.read(final); meta.append(dict(L, file=final, dur=len(d) / sr)); continue
    best = None
    for t in range(TAKES):
        torch.manual_seed(1000 * L["n"] + t)
        cfg = CAST[L["who"]][2]
        wav = model.generate(L["text"], audio_prompt_path=f"{VO}/ref_{L['who'].lower()}.wav",
                             exaggeration=L["ex"], cfg_weight=cfg, temperature=0.8)
        w = trim(wav.squeeze(0).numpy(), model.sr)
        tp = f"{OUT}/line_{L['n']:02d}_t{t}.wav"; sf.write(tp, w, model.sr)
        import librosa
        segs, _ = asr.transcribe(librosa.resample(w.astype(np.float32), orig_sr=model.sr, target_sr=16000), beam_size=1)
        heard = " ".join(s.text for s in segs)
        score = difflib.SequenceMatcher(None, norm(L["text"]), norm(heard)).ratio()
        dur = len(w) / model.sr
        words = len(norm(L["text"]))
        if dur > 1.2 + words * 0.75:      # rambling / hallucinated tail
            score -= 0.3
        print(f"LINE {L['n']} take {t} score {score:.2f} dur {dur:.1f} heard: {heard.strip()}", flush=True)
        if best is None or score > best[0]:
            best = (score, tp, dur)
        if score > 0.92:
            break
    import shutil; shutil.copy(best[1], final)
    meta.append(dict(L, file=final, dur=best[2], score=best[0]))
    json.dump(meta, open(f"{OUT}/lines.json", "w"), indent=1)
json.dump(meta, open(f"{OUT}/lines.json", "w"), indent=1)
print("DONE", sum(m["dur"] for m in meta))
