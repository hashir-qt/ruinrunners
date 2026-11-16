# STATE: Ruinrunners

Last updated: 2026-11-17 (Claude Code session 3, overnight)

## NOW: EPISODE 1 v2 "Finders" (3:06 + title)
- Script: episodes/ep01/script_ep01_v2.md (52 lines, 4 voices). Voices: voices/ep01/line_NN.wav + lines.json (Chatterbox, whisper-checked; line 117 take picked by hand).
- Builder: episodes/ep01/ep01_v2_build.py on scene_test/rooftop_v2.blend -> ep01_v2.blend + timeline_v2.json.
- Render + mix + assemble run DETACHED: tools/ep_pipeline.py (log D:\rr_assets\tmp\pipeline.log). Resume after a crash/reboot:
  `D:\rr_assets\tts_venv\Scripts\python.exe tools\ep_pipeline.py skipbuild` (finished frames are kept).
- Outputs: episodes/ep01/ep01_finders_v2.mp4 (captions burned in) and ep01_finders_v2_clean.mp4 (no captions).
- v1 (ep01_build.py, frames/ 1180 of 3366 rendered) is abandoned in favour of v2.
- Known weaknesses of v2: no walking (entrances/exits on cuts), one set, arms-crossed pose approximate, eyelashes do not follow blinks, Mara's jacket has no biker details, voices auto-picked (Hashir to re-pick), 480p render upscaled to 1080p.
- Next for ep1: Hashir's notes; 9:16 shorts from the 4 beats (hook, peaches, theft, beam) with separate vertical cameras; thumbnail (Wren's face lit cyan + the beam).

## Done
- Concept, world and character bible written (Claude Doc linked in CLAUDE.md).
- Visual direction locked: 2008 to 2010 game look, Blender EEVEE.
- Episode length decided: 5 to 8 minutes. Shorts in 9:16.
- Blender 5.3 installed at D:\Blender. BlenderMCP addon installed and enabled.
- MPFB extension installed and initialized in Blender.
- uv / uvx downloaded to C:\Users\DELL\Downloads\blender-mcp\.
- Voice test 1 (Kokoro blends): rejected, flat.
- Voice test 2/3 (Chatterbox on Colab): failed on torch/torchvision conflict; v3 notebook with --no-deps fix sent, not yet confirmed working.
- A Three.js primitive teaser was made and rejected (not real characters). Do not repeat.
- **Session 1 (2026-11-15):**
  - BlenderMCP registered in Claude Code (`claude mcp add blender ...`, local scope). Scene read confirmed over the socket (port 9876). The `mcp__blender__*` tools appear after Claude Code restarts.
  - Hardware: GPU is Intel HD Graphics 630 (integrated). D: 26.8 GB free, C: 6.4 GB free. EEVEE 960x540 at 32 samples takes ~47 s per frame.
  - Folders created: characters/, sets/, props/, episodes/ep01/{audio,renders}, voices/, tools/shortsforge/, tools/look/, docs/.
  - MPFB works headless (create human, Mixamo rig, targets).
  - MakeHuman system assets (CC0) downloading to D:\rr_dl; MPFB user data junctioned to D:\rr_assets\mpfb_data.
  - Shared look module: tools/look/rr_look.py (EEVEE settings, light rig, backdrop, region grades, post grain/vignette).
  - Props module: props/rr_props.py (Wren's glasses with taped cracked lens, notebook).
  - Wren build script: characters/wren/build_wren.py (all look decisions are numbers in SPEC).
  - CC0 asset pack installed (skins, hair, clothes, eyes). Wren v0.2 built: casualsuit05 jacket, short02 hair (tinted dark), boots, glasses with taped/cracked left lens, notebook in right hand, hunch, relaxed arms, 5 fabric patches. Master: characters/wren/wren_master.blend. WIP renders in characters/wren/renders/.
  - v0.3 (after director notes): handsome face targets, olive skin, eyebrow008, no glasses, procedural wavy strand hair (25k+ strands). Hair close but sides still too bowl-like; front now covered.
  - v0.2 known issues (partly fixed in v0.3): hair reads as a helmet (stock MakeHuman hair, needs a real messy hair cards mesh); skin too pale and pink; patches lost on the dark jacket; notebook floats off the palm; head close-up camera framed too high; eyes glow in wide shot.

## Next (in order)
00. EP01 TEST EPISODE "Finders" (overnight 2026-11-16, Hashir asleep): script episodes/ep01/script_ep01_v1.md (36 lines, Wren/Cass/Mara, Gen Z banter, cliffhanger: map signed with Wren's dad's name). Pipeline: voices/gen_lines.py (Kokoro timbre ref + Chatterbox performance + whisper auto-pick) -> voices/ep01/lines.json -> episodes/ep01/ep01_build.py (on scene_test/rooftop_v2.blend, writes ep01.blend + timeline.json) -> render anim to renders/frames -> tools/ep_mix.py -> tools/ep_assemble.sh -> episodes/ep01/ep01_finders_v1.mp4. Cass/Mara masters: characters/{cass,mara}/*_master.blend via characters/build_char.py. Talk shape key: tools/anim/rr_face.py (Wren patched via build_char.py -- wrenpatch).
    Status: voices done (36/36 lines, whisper-verified, 112 s of dialogue, voices/ep01/). Mara v2 per Hashir (light brown hair + eyes, fair, black leather jacket, knee-high boots). Episode = 2:20 + 4.5 s title (shorter than the 3 min asked: dialogue ran faster than estimated; extend with more beats in v2). Render running to episodes/ep01/renders/frames (resumable: rerun the anim render command, existing frames are skipped). Mix at episodes/ep01/audio/mix.wav. Finish: sh tools/ep_assemble.sh episodes/ep01 RUINRUNNERS "EP 1  FINDERS" ep01_finders_v1
    Known v1 weaknesses: no walking (entrances/exits happen on cuts), arms-crossed pose is approximate, Mara's jacket has no biker zips/buckles, takes auto-picked (Hashir to re-pick).
0b. ROOFTOP v2: episodes/ep01/scene_test/rooftop_v2.py -> rooftop_v2.mp4. Ruined + overgrown set, open notebook held on the palm. Known: thumb slightly clips the near page, towers share one window grid style, hair hairline shows blocky chunks in close-up, far haze flat.
0a. SCENE TEST delivered: episodes/ep01/scene_test/rooftop_test_v1.mp4 (14 s, 1920x1080, 3 shots: wide over-shoulder, medium reading, close-up push-in as he looks up; sea+wind ambience). Hashir: Wren "looks fine in the video, it's good" (PS2 Wren approved in motion; the disappointment was with the stills). Known scene issues: towers read too intact/clean (not drowned enough, sea barely visible in wide), sheared windows on tilted towers, no dialogue/voice yet, jacket reads black/flat, hair fins visible in profile.
0. LOOK = PS2 era (DMC3 / San Andreas), per Hashir. Wren PS2 look test delivered: characters/wren/renders/ps2/ps2_v1.png (close-up, 3/4 medium, full body). Script: characters/wren/render_ps2.py. ~2 s/frame after shader compile. Awaiting notes. Known issues: jacket patches hidden (need baking into the jacket texture), test backdrop is a plain gradient with a hard edge in the 3/4 shot, jeans too bright blue vs the rest, notebook reads small. Older polished test (reel CGI style) kept at characters/wren/renders/looktest/.
1. Wren v0.3 turnaround delivered: characters/wren/renders/wren_turnaround_v03.png. Awaiting Hashir's notes. Known fixes: square temple hairline corners, hair curlier/spikier than ref, 2 jacket patches float off the jacket (left arm, right back hem).
2. Build Cass and Mara the same way.
3. Build the Drowned Coast rooftop set with the region grade.
4. Get Chatterbox (or another expressive open model) working on free GPU; design voices for Wren, Cass, Mara; Hashir picks.
5. First real deliverable: Wren and Cass on the rooftop, the fragment moment, about 20 seconds with voices, 16:9 and 9:16.
6. Write the episode 1 script and shotlist.
7. Build ShortsForge v1 (cut, captions, export).

## Open problems
- GPU is integrated Intel HD 630. With the PS2 look (~2 s/frame at 480p) a 6-min episode is ~5 h of local render: feasible overnight, free. Zero budget: verify Blender EEVEE on free Kaggle GPU; fallback local overnight with limited-animation render savings.
- Claude desktop (Store build) did not load the local MCP config.
- Wren's ethnicity and skin tone are not in the bible (placeholder: mixed, light olive). Needs Hashir's call.
- Bible doc still lists episode length as open; CLAUDE.md says 5 to 8 min.
