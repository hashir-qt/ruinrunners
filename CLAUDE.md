# RUINRUNNERS: project context for Claude Code

Read this file fully at the start of every session, then read `STATE.md`. Update `STATE.md` at the end of every working session (what changed, what is next, open problems). Log every creative or technical decision in `DECISIONS.md` with a date and a one-line reason.

## Who you are working with

- Hashir Hussain. He is the **director**. You are the production team: writer's room, 3D artist, technical director, editor.
- He wants to be a real director: expressive, touching stories about things people do not usually talk about, a main character with side characters who matter just as much, real character development. He wants to "drop a banger" that is also built on viral formulas and platform algorithms (hooks, thumbnails, delivery, direction, camera movement, shot types, character lingo and accents).
- Communication: terse, direct, no filler, no em dashes. Show results fast. He gets frustrated by long setup and explanations without something to see or hear.
- His time is limited. He will NOT record voices or wear mocap (no iPhone). His job: approve scripts, pick takes, give notes. Everything else is yours.
- Never present placeholder or primitive geometry as "the show". If something is a blockout, say so before showing it. He rejected a Three.js primitive clip for this reason.
- Verify every visual by rendering and looking at it before you show him. Never ship blind.

## The show

- **Title (working):** Ruinrunners
- **Formats:** YouTube episodes of 5 to 8 minutes, each ending on a cliffhanger. Shorts for YouTube Shorts, Instagram Reels and TikTok (9:16).
- **Language:** English.
- **Genre:** adventure and mystery first. Plus competition, found family and bonding, safety (home base between dangers), survival, uncertainty, comedy, and a slow-burn avoidant romance.
- **Story reference vibe:** Uncharted 2 (treasure-hunt adventure, crew banter, cinematic set pieces, rival hunters). This is for story and pacing only. The LOOK reference is the reel below.
- **Logline:** In a world rebuilt on the ruins of the old one, a brilliant but hesitant relic hunter watches everyone around him rise on his work, until he finds the clue that leads to where the world ended, and has to decide whether he will finally take what is his.
- **Core theme:** the people who do the real work rarely get the credit. What it costs to keep building anyway, and when quiet determination has to become courage.

### Full bible

The complete world and character bible is a Claude Doc: https://claude.ai/artifact/Fu4vDLDsNdWEsKBkEbUWK5 ("Ruinrunners: World & Characters"). Summary below; the doc wins if they differ. Ask Hashir to paste or export it if you need the full text.

### World

- About 200 years after **the Breaking** (cause unknown), survivors live on a cracked continent, **the Sunder**.
- **The Spires:** walled cities, clean water, power, medicine. Entry needs citizenship or money.
- **The Houses:** ruling families of the Spires. They buy old-world relics to stay ahead.
- **The Outskirts:** scrap towns outside the walls. Debt is normal. Relic hunting is the way out.
- **Relic economy:** Writs (hunting licenses sold by Houses), crews of 3 to 8 where the captain holds the writ, signs sales and gets the name and biggest cut, **the Ledger** (public ranking of crews), **Readers** (rare people who can read old-world script, maps and machines; almost never the captain).
- **Regions (arc locations):** Drowned Coast (sunken megacity, towers in the sea), Green Maw (city swallowed by jungle), White Mile (frozen highway through mountains), Glass Flats (desert of fused glass and buried towers), the Hush (zones where sound dies).
- **Rules:** old machines called Wardens guard deep ruins. Deeper means older and more valuable. Hunters' code (no stealing a find mid-dig) that everyone breaks. The center of the Sunder, where the Breaking began, is forbidden by the Houses.

### Characters

- **Wren Asher (main):** early 20s, the best Reader in the Outskirts, the real deal, does not believe it. Nerdy, perfectionist, born positive (since childhood), hesitant and indirect but sometimes bold when someone he cares about is in danger. Gives great advice nobody takes, then they repeat it as their own; never takes his own advice. Often exploited: people benefit from his work in a group and he gets little value. Loses a lot. Makes progress on the outside, not inside. Some opportunities he misses; some he takes and they backfire. Sees the light rarely. Determined, moves on. Look: lean, slightly hunched, messy dark hair, patched multi-pocket jacket, old-world glasses with one taped lens, ink-stained fingers, always carries a notebook. Talks precise and qualified ("technically", "I might be wrong, but"), talks to machines. Catchphrase after every failure: **"Okay. Next one."** Wound: his father was a brilliant Reader who worked for a captain all his life and died in a ruin with nothing. Want: to win, be recognized, get family out of debt, get into a Spire. Need: believe his own worth before anyone else does; stop waiting for permission. Arc pattern: build, hesitate, someone louder takes it (or he takes it late and it backfires), lose, build again stronger.
- **Cass Dorne (best friend, captain):** NOT a villain. Childhood best friend, charming, fast, good at people, deals and fighting, average at reading relics. Loves Wren like a brother and needs him more than he admits. "If you don't take it, someone else will." Because Wren hesitates, Cass jumps on the opportunity and Wren goes back to square one and has to keep building. In the pilot Cass sells Wren's Origin fragment to House Ardent while Wren is still double-checking it; famous overnight; they split. All season they cross paths as rivals who still care. Season question: when Cass must choose between the House and Wren, which does he pick?
- **Mara Venn (love interest):** solo hunter, climber, scout. Sharp, dry, fiercely independent, leaves before she can be left. The only one who sees Wren's worth from day one. She gives him strength when he is at his lowest. **Avoidant dynamic:** perfect together in danger, awkward in calm, jokes instead of feelings, someone always leaves first, near-miss rule (every time one almost says something real, the other pulls back). Rare earned good moments. Wound: a crew left her behind in a ruin. Secret: someone hired her to follow the Origin trail.
- **The crew (found family, travel in a patched armored rig called the Mule):**
  - **Bram:** muscle, few words, unexpectedly poetic. Wants a farm. Did violent work for a House. Secret: he collected Wren's father's debt. Arc: guilt to forgiveness.
  - **Old Haskell:** washed-up legend captain, long half-true stories, drinks. Lost his crew in the Hush. Secret: he has been near the Origin and lied. Arc: bitter legend to mentor.
  - **Pip (14):** mechanic orphan, loud, invents words, fiercely loyal. Secretly building something for Wren. Arc: stray to heart of the crew.
  - **Dex Marlow:** smooth talker and trader, owes dangerous people. Secret: feeds information to Cass's House. Arc: traitor to the one who chooses the crew.
- **Antagonists:** House Ardent and **Lady Seraphine Ardent** (calm, generous, terrifying; wants the Origin buried or owned). **Kade Varro**, House Ardent's elite Reader, ruthless, Wren's mirror. Rotating rival crews on the Ledger.
- **Season 1 mystery:** what is the Origin, and why do old maps point to Wren's family? Layers: the fragment points to the Origin; Wren's father decoded the same trail and died for it; the Houses know where it is and keep it forbidden; the Breaking was something someone did, and the Houses were built on it; finale cliffhanger at the threshold (to decide).
- **Open decisions:** final names, who hired Mara, what Pip builds, whether Wren's family appears on screen, how dark season 1 goes (does a crew member die).

## Look and feel

- **THE LOOK REFERENCE (official, set by Hashir 2026-11-15):** https://www.instagram.com/reel/Dfwq4rTSbsF/ (by craftedbyorbit, "ORBIT 001", 20 s, restaurant scene). This is what Hashir means by "2008 look". Match this, not Uncharted. Watch it with the ReelVision MCP if available.
  - **Style:** mid/late-2000s JRPG cutscene CGI (Final Fantasy-era PS2 to early PS3 cinematics). Stylized-realistic humans: smooth, slightly airbrushed skin, sharp anime-influenced facial features (narrow eyes, strong brows, defined jaw and nose bridge), large sculpted hair made of chunky spiky clumps (his) or loose flowing strands (hers).
  - **Lighting:** soft, warm, almost baked. Practical lamps and sconces glowing, night city through windows, heavy shallow depth of field on backgrounds, gentle rim light. Skin warm and slightly glossy.
  - **Charm details:** slightly low-detail hands and props (chunky fingers) are part of the nostalgic feel; do not chase hyper-realism.
  - **Wardrobe:** detailed, textured clothing reads as premium (worn leather jacket with buttons, zips, stitching).
  - **Shot grammar of the reel (copy for shorts):** shot-reverse-shot dialogue, tight close-ups held on reactions (comedy is in the faces), one insert close-up of the key prop (the jacket), a wide establishing two-shot, a back shot as the button. 20 s, one setup and one punchline. Bold white word-by-word captions with dark outline, centered lower third.
  - Still NOT anime 2D, NOT cartoon primitives, NOT modern photoreal.
- **Renderer:** Blender EEVEE (fast). Real character models only.
- **Color by region:** Drowned Coast teal and rust; Green Maw humid green and gold; White Mile cold blue with warm firelight; Glass Flats bleached orange.
- **Color by emotion:** desaturated when Wren is failing; warm and saturated in rare light moments.
- **Camera language:** handheld in danger, slow push-ins on Wren's face when something lands, wide lonely frames after a loss, low angles for power, high for vulnerability. Fast cuts for jokes, long holds for pain.
- **Acting without mocap:** limited-animation approach. Strong key poses, a per-character expression library (doubt, fake smile, crushed, rare real joy) via shape keys, pose library, Mixamo for walks and gestures, automatic lip sync from audio (Rhubarb Lip Sync). Camera and editing carry emotion.

## Consistency system (build once, reuse forever)

1. One master `.blend` per character: model, rig, outfit, expression shape keys, pose library. Never rebuild a character per episode; link or append.
2. Asset library (Blender Asset Browser): the Mule, props, set pieces.
3. Lighting and color-grade presets per region.
4. Style guide doc: palette, shot rules, camera rules, voice reference per character.
5. One episode template: intro sting, title card, end card.

## Production pipeline

- **Blender:** 5.3 at `D:\Blender\blender.exe`. Default graphics falls back from Vulkan to OpenGL (GPU drivers may be old). GPU appears to be Intel integrated (verify in Task Manager); expect slow renders, consider cloud rendering for finals.
- **BlenderMCP:** addon (ahujasid/blender-mcp) installed and enabled in Blender, file at `C:\Users\DELL\Downloads\blender-mcp\addon.py`. In Blender press N > BlenderMCP tab > Connect / Start server (port 9876) each session. Connect it to Claude Code with:
  `claude mcp add blender -- C:\Users\DELL\Downloads\blender-mcp\uvx.exe blender-mcp`
  (uv and uvx are in `C:\Users\DELL\Downloads\blender-mcp\`). Set env `DISABLE_TELEMETRY=true` if possible.
  Note: the Claude desktop app is the Microsoft Store build; its config lives at `%LOCALAPPDATA%\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Roaming\Claude\claude_desktop_config.json` and it did not load the MCP. Claude Code is the main driver now.
- **Headless alternative:** `D:\Blender\blender.exe -b file.blend --python script.py` for building and rendering without the UI. Prefer this for heavy jobs.
- **Characters:** MPFB (MakeHuman for Blender) extension is installed and initialized. Use it for realistic base humans with rigs and face expressions; then customize face, body, hair, clothes to the bible. MPFB system asset packs (skins, hair, clothes) may need to be downloaded separately. Check licensing of any asset pack before use (commercial channel).
- **Video post:** ffmpeg.

## Voices (no human recording)

- Hashir rejected Kokoro (preset voices, flat, "too AI, no emotion, no range"). Kokoro is only for scratch timing audio.
- Plan: **design** each character's voice (a voice-design model such as Parler-TTS generates a voice from a text description), lock it as a reference clip, then perform lines with an expressive model. **Chatterbox (MIT, Resemble AI)** with `exaggeration` (emotional intensity) and `cfg_weight` (pacing) per line. Also consider Dia (Apache 2.0, dialogue with laughs and pauses) and Sesame CSM (Apache 2.0, very expressive). Avoid restricted licenses (e.g. Fish Audio S2 Pro needs a paid commercial license). Verify every model license before production use.
- Never clone a real person's voice.
- Generate several takes per line with emotion and delivery notes; pre-filter; Hashir picks.
- GPU: run voice models on free Colab T4 or Kaggle, or locally if the GPU allows. Known Colab issue: `pip install chatterbox-tts` pins torch 2.6 and breaks Colab's torchvision (`torchvision::nms does not exist`, `_HAS_OPS`). Fix: fresh runtime, `pip install --no-deps chatterbox-tts` then install its other deps (resemble-perth conformer s3tokenizer diffusers librosa omegaconf pykakasi) and keep Colab's torch. This fix is untested; verify.

## Shorts and growth strategy

- Each episode is written as 3 or 4 beats that each work as a standalone short: a set piece, a gut-punch line, a funny crew moment, the cliffhanger.
- First second of every short: motion or a shocking line, never a logo or setup.
- End shorts on an open loop that pushes to the full episode; link the episode from YouTube Shorts.
- Render a 16:9 camera and a separate 9:16 camera per scene. Never just crop.
- Recurring formats: "Wren's notebook" lore drops, crew campfire moments, "Cass took it again".
- Thumbnails: one face, one emotion, one object.

## ShortsForge (tool to build)

Local Python tool plus an MCP server so Claude can run it: ingest episode video and script, transcribe with faster-whisper, detect scene cuts (PySceneDetect), score and pick moments, cut with ffmpeg, burn word-by-word animated captions, add hook title card and end card, export 1080x1920 per platform with safe zones, generate titles, descriptions and hashtags. Later: scheduled posting via YouTube and TikTok APIs, voice generation integrated, ReelVision (Hashir's own MCP) to study trending reels.

## Machine constraints

- Windows 10, user `C:\Users\DELL`. C: drive was nearly full (about 5 GB free after cleanup). Keep the project, assets and renders on **D:**.
- Large leftovers still on C: (Anaconda remnants, .NET SDK, WSL distro disk, AppData caches). Do not delete anything without asking.

## Working rules

- Show something to see or hear as early as possible each session.
- Keep `STATE.md` current. Keep `DECISIONS.md` as an append-only log.
- Folder layout: `characters/`, `sets/`, `props/`, `episodes/epNN/` (script, shotlist, audio, renders), `voices/`, `tools/shortsforge/`, `docs/`.
- Before any big render, test a single frame and look at it.
