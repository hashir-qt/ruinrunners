"""Detached overnight pipeline for episode 1 v2: build scene -> render (2 Blender workers, resumable)
-> mix + captions -> assemble MP4. Safe to re-run: finished frames are skipped.
D:/rr_assets/tts_venv/Scripts/python.exe tools/ep_pipeline.py [skipbuild]
Log: D:/rr_assets/tmp/pipeline.log
"""
import subprocess, sys, os, time, json, glob

ROOT = "D:/All Projects/Ruin-Runners"
EP = ROOT + "/episodes/ep01"
BL = "D:/Blender/blender.exe"
PY = "D:/rr_assets/tts_venv/Scripts/python.exe"
FR = EP + "/renders/frames_v2"
LOG = open("D:/rr_assets/tmp/pipeline.log", "a", buffering=1)


def log(*a):
    LOG.write(time.strftime("%H:%M:%S ") + " ".join(str(x) for x in a) + "\n")


def run(cmd, **kw):
    log("RUN", cmd if isinstance(cmd, str) else " ".join(cmd)[:300])
    return subprocess.run(cmd, stdout=LOG, stderr=subprocess.STDOUT, **kw).returncode


os.makedirs(FR, exist_ok=True)
if "skipbuild" not in sys.argv:
    for f in glob.glob(FR + "/*.png"):
        os.remove(f)
    rc = run([BL, "-b", EP + "/scene_test/rooftop_v2.blend", "--python", EP + "/ep01_v2_build.py", "--", "build"])
    log("BUILD rc", rc)
tl = json.load(open(EP + "/timeline_v2.json"))
N = int(round(tl["end"] * tl["fps"])) + 1
log("FRAMES", N)

EXPR = ("import bpy; sc=bpy.context.scene; sc.render.use_overwrite=False; sc.render.use_placeholder=True; "
        "sc.render.filepath=r'%s/f_'; bpy.ops.render.render(animation=True)" % FR)


def good():
    return sum(1 for f in glob.glob(FR + "/f_*.png") if os.path.getsize(f) > 2000)


for attempt in range(6):
    if good() >= N:
        break
    for f in glob.glob(FR + "/f_*.png"):          # drop placeholders left by a dead worker
        if os.path.getsize(f) <= 2000:
            os.remove(f)
    log("RENDER attempt", attempt, "have", good(), "of", N)
    ws = [subprocess.Popen([BL, "-b", EP + "/ep01_v2.blend", "--python-expr", EXPR],
                           stdout=open("D:/rr_assets/tmp/render_w%d.log" % i, "w"), stderr=subprocess.STDOUT)
          for i in range(2)]
    while any(w.poll() is None for w in ws):
        time.sleep(60)
        log("PROGRESS", good(), "/", N)
log("RENDER DONE", good(), "/", N)

rc = run([PY, ROOT + "/tools/ep_mix2.py", EP, "timeline_v2.json", "mix_v2.wav", "caps_v2.ass"])
log("MIX rc", rc)
L119 = [x for x in tl["lines"] if x["n"] == 119]
title = (L119[0]["dur"] + 4.2) if L119 else 4.5
font = "C\\:/Windows/Fonts/arialbd.ttf"
R = EP + "/renders"
run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", "24", "-i", FR + "/f_%04d.png",
     "-vf", "scale=1920:1080:flags=bilinear,noise=alls=3:allf=t,format=yuv420p", "-c:v", "libx264", "-crf", "17", "-r", "24", R + "/_body_v2.mp4"])
a1 = "if(lt(t,0.5),0,if(lt(t,1.3),(t-0.5)/0.8,if(lt(t,%.2f),1,max(0,(%.2f-t)/0.8))))" % (title - 0.9, title - 0.1)
a2 = "if(lt(t,1.1),0,if(lt(t,1.9),(t-1.1)/0.8,if(lt(t,%.2f),1,max(0,(%.2f-t)/0.8))))" % (title - 0.9, title - 0.1)
vf = ("drawtext=fontfile='%s':text='RUINRUNNERS':fontcolor=white:fontsize=120:x=(w-text_w)/2:y=(h-text_h)/2-40:alpha='%s',"
      "drawtext=fontfile='%s':text='EP 1  FINDERS':fontcolor=0xC8A070:fontsize=44:x=(w-text_w)/2:y=(h/2)+70:alpha='%s',format=yuv420p"
      % (font, a1, font, a2))
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=black:s=1920x1080:d=%.2f:r=24" % title,
     "-vf", vf, "-c:v", "libx264", "-crf", "17", R + "/_title_v2.mp4"])
open(R + "/_list_v2.txt", "w").write("file '_body_v2.mp4'\nfile '_title_v2.mp4'\n")
run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", "_list_v2.txt", "-c", "copy", "_cat_v2.mp4"], cwd=R)
# clean version (no captions) and captioned version
af = "loudnorm=I=-14:TP=-1.5:LRA=11"
run(["ffmpeg", "-y", "-loglevel", "error", "-i", "_cat_v2.mp4", "-i", EP + "/audio/mix_v2.wav", "-map", "0:v", "-map", "1:a",
     "-c:v", "copy", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", EP + "/ep01_finders_v2_clean.mp4"], cwd=R)
rc = run(["ffmpeg", "-y", "-loglevel", "error", "-i", "_cat_v2.mp4", "-i", EP + "/audio/mix_v2.wav", "-map", "0:v", "-map", "1:a",
          "-vf", "subtitles=caps_v2.ass", "-c:v", "libx264", "-crf", "18", "-af", af, "-ar", "48000", "-c:a", "aac", "-b:a", "192k",
          "-shortest", EP + "/ep01_finders_v2.mp4"], cwd=R)
log("ASSEMBLED rc", rc)
log("ALL DONE")
