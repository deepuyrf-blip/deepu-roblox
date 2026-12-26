# Blender Studio 7.1 Natural · project format

Start with `direction.md` for briefs, series and history, `npc.md` for modular casting and `natural.md` for acting and lighting. New random characters and extras use Deepu's neutral NPC kit. Use `python3 studio.py catalog` and `python3 library.py` for the exact lists.

A project is a copy of `template/`. `story.json` is the directing source. All paths are relative to the project; copy in files rather than referencing outside it. `voice/timing.json` contains the confirmed take. `out/<revision>` separates changes to code, assets, script, captions or timing. Keep `out/` and the project together when resuming.

## Timeline

Use `cut_mode:"word"` for voiced work. [Word shots](word-shots.md) covers timing, directing examples, fast links and the moving preview. An omitted `cut_mode` uses word cuts. `authored` is reserved for older silent studies; a story with `voice` rejects it.

Time in seconds starts at zero. Film frames are 1-based. Frame `f` starts at `(f-1)/30`. Each interval `[f,stop)` includes `f` and excludes `stop`. Quantize word boundaries to the nearest frame; a word lasts at least one frame. The tail ends at `ceil(duration*30)`. Check colliding onsets against the voice, preserving repetitions and spoken speed.

For verified fast speech set `fast_words:true` in the story. The planner minimizes squared onset error while choosing a distinct frame immediately before or after each original start. If the clip cannot accommodate every onset it stops. Compare `plan.frame_adjustments` with the recording. After checking, record the exact `[[global_word_id,frame],…]` pairs in `voice/timing.json` under `reviewed_frames`; regenerate and review the new revision. Unconfirmed shifts block the master. The source timestamps and audio remain unchanged.

- Timing: `{"duration":1.1,"lines":[{"text":"Ruk ruk","start":0.1,"end":0.8,"words":[{"word":"Ruk","start":0.1,"end":0.35},{"word":"ruk","start":0.55,"end":0.8}]}]}`. For a real take include `voice_sha256`, `reviewed:true` and resolve the alignment flags. Timing and script tokenization must agree, including punctuation.
- `python3 studio.py align` reads the configured `voice` path. Optional `--model small` or local model directory, or `--transcript words.json` containing a flat ordered array of `word,start,end` objects in seconds. Local recognition may download model weights on first use. Put spelling equivalents in a top-level `aliases` map, e.g. `{"ruko":"रुको"}`. The approved script and captions stay verbatim.
- Inspect `voice/heard.json` and `voice/timing.draft.json`. ASR isn't proof of accuracy. Correct every `check` or `estimated` token and mark each corrected one `verified`. Inspect any `unmatched` material against the actual take, resolve with the person if necessary. Recheck the first/last syllable and every repeated hit. Keep the verified lines, original audio hash and exact decoded duration, then set `reviewed:true` and save as `voice/timing.json`. Do not rename or approve an unchecked draft.
- `words.json` contains global `id`, line number, local token index, shot, start/stop, original seconds and cue. `frames.jsonl` has one row per output frame, including pauses: `word:null` closes speech; `visual` continues the relevant action. `performance.jsonl` from Blender contains individual actors' controls at each frame. `plan.json` includes cut ranges, poses to direct, and audio envelope when available.

## Story and shots

Use `template/story.json` as the working example. The top level specifies `title`, `lang`, `voice`, `seed`, `cast`, `places`, `beats`, optional `captions` (default true), `music`, `engine` (`eevee` by default, `cycles` on request) and `samples` (24). `look` accepts only `"natural"` and defaults to that value. AgX uses Medium High Contrast. `shutter` is in frames (0–1, default 0.22; zero disables blur). `exposure` is in stops (−8 to 8, default −0.18). `demo:true` keeps the project in rehearsal. For the shot and lighting report see [look.md](look.md).

The input brief accepts `lead` (`"auto"` or a cast ID), `hero_look` (one of the five avatar IDs) and `continue_look` (boolean, requires an imported look). Use `"lead":false` only for an explicitly requested alternate cast or a test. A generated story stores the resolved role in `lead` and the exact costume in `cast[lead].avatar`. The lead's `identity` defaults to `Deepu`. `plan.json` lists `lead`, `hero_look`, `hero_shots`, `engine` and `look`. Missing hero coverage adds a direction issue. An explicit `keep` list controls which actors the shot protects. A camera target alone cannot guarantee visibility.

```json
{
  "line": "Ruk ruk",
  "place": "lane", "who": "Asha", "listener": "Kavi", "speaker": "Asha",
  "shots": [{"on":1,"hit":2,"action":"stop","face":"worried","reaction":"surprise","camera":"two","move":"push","speed":0.9}],
  "cues": [
    {"job":"Left hand lifts; eyes find Kavi","pose":{"left":88,"right":0,"turn":16},"view":{"camera":"two","move":"truck-right","az":-14}},
    {"job":"Second hand stops him","pose":{"left":44,"right":100,"turn":4},"view":{"camera":"medium","move":"arc-left","az":22,"protect_hands":true}}
  ]
}
```

`on` and `hit` in **source** `beats[].shots` are local, 1-based word indices. `on` starts at 1 and increases strictly. It begins a continuous take. `hit` selects the stressed word inside that take. In `plan.takes`, `hit` is the absolute action frame. `plan.shots` has a separate camera per occurrence with `first == last == id`, its own `hit` at the word onset and `take` linking the physical action. The example above gives two cameras and one stop. The first word inherits the take's explicit opening angle unless overridden. Set `cue.view` for a specific word. Change `who`, `listener` or `speaker` by beginning another take. A null speaker is off-screen narration. Keep actor IDs stable.

For an initial draft, omit `shots` to suggest action ranges. Keyword suggestions cover a limited Hindi/Hinglish/English vocabulary. Author the final takes and one `cue` per word, including connectors and repeats. Give each `job` a distinct visible change; a text note alone cannot animate a character. Use `pose`, `keys`, `sfx` and `view` as needed. `keys` is an ordered list of `{"offset":7,"actor":"Kavi","job":"Turn towards the door","pose":{"turn":19}}` inside the current camera. Offsets are whole frames from the word onset. Use `pose` for zero. Keep the camera running through the original pause.

### Acting and chant sync

Example actions: `walk run jump wave point stop cheer laugh no shock think shrug bow dance nod stomp reach talk hold reveal custom`. Use `to:[x,y]` in metres for `walk`, `run`, `sneak`, `swim` and `drive`. The endpoint and heading persist at that location. Default `pace:"natural"` accelerates and brakes; `metres_per_second` controls travel independently of camera `speed`. Check the reported `peak_speed`. Shorten an impossible route or allocate more of the existing take to it. Reserve takeoff and landing around the stressed word. A boundary jump can move its apex inward; inspect `review`. Use `custom` with pose keys or project-local Python for a new action.

`pose` overrides channels at that occurrence, eased between specified values. `left/right` are shoulder-forward degrees. `spread`, `spreadL/R`, `elbowL/R` and `wristL/R` shape the arms. `turn/tilt/pitch` control the head; `lean/twist/roll` the torso. `lift/sway/bend/hips` are metres. `gaze` is normalized, typically −1 to 1. Use neutral return keys. Give repeated words independent accents. Put `sfx` at actual hits. `crowd:true` adds a staggered reaction; `crowd_jump:true` makes extras jump in a ripple. `chorus:["Pia"]` repeats a stationary action or jump. Add independent shot `tracks` such as `{"Tara":{"action":"run","to":[1.3,-4],"metres_per_second":3.1}}`. Track `on`, `hit`, `until` use local word indices, with `until` exclusive. Use a lead shot for transfers and state changes.

`actor` on a cue directs that person's keys. `do` begins an action on the word. Use `interpret:false` on literal notes to disable keyword interpretation. `face`, `blink`, `brow` and `pose.gaze` control the 3D expression. Set `blink:true` on a word for an intentional blink. Use `python3 library.py face` to list the available expression names. `bubble` accepts short text or `{"kind":"thought","text":"?","frames":18}`. `effect` supports `burst impact question surprise heart arrow check cross sparkle ring count idea`. Example: `{"job":"Reveal two cups","effect":{"kind":"count","value":2,"frames":12},"quantity":{"kind":"cup","count":2}}`. Verify the physical count on screen; the planner counts matching object entries.

### Props and ownership

Declare persistent objects in `places.<id>.props`, for example `{"gift":{"kind":"parcel","owner":"Dev","hand":"right"}}`. A free object needs `at:[x,y,z]` at its grip origin. Optional `file`, `grip_offset`, `model_rot`, `base_offset` and `scale` fit custom geometry. A shot can use `{"on":1,"hit":4,"action":"give","prop":"gift","hand":"right","receive_hand":"left","listener":"Tara"}`. Provide `contact:[x,y,z]` for a specific reach; `to_at` sets a placement or landing point. Ground, owner and contacts use place-local coordinates. For paired pickups and releases add `also_pickup` or `also_release` with the second prop ID. Check the sequence in `plan.events` and the actual wrist positions in `performance.jsonl`.

Automatic supports, an initial owner and a door closer are staging suggestions. Change them where the story calls for an existing table, a different first appearance or a hand on the knob. Use `seat:{"height":0.38,"built_in":false}` for an existing chair, then `stand` before travel. The driving preset builds an open buggy; a specifically requested vehicle needs its own model and driver fit.

**Across places.** `design.py` enables `travel_props:true`. Older manual stories default to `false`. An array such as `["gift","key"]` enables only those IDs. Declare a portable prop once, at its starting place. While held, it follows its owner into the next set containing that actor, even after an intervening shot elsewhere. Placement leaves it there. A second physical parcel needs a second ID. Doors and chairs stay local. Read `plan.transitions` or `continuity.json`, then verify the owner, hand and visible replica in `performance.jsonl` and Blender. Position, seating, support geometry and wardrobe changes require their own direction.

**Claps.** A `clap` uses both free palms and closes once on `hit`. For repeated words, `{"on":1,"action":"clap","hit":2,"clap_on":[2,3,4]}` uses ordered local word numbers with at least six frames between hits. For “teen baar taali” use `clap_count:3` instead. This keeps one hit on the stressed word and fits the other contacts around it. Counts from 1 to 10 are supported. If they cannot fit, change the blocking. Every contact is listed in `clap_frames`; deliberate impacts between words have `word:null` in the sound plan. The designer recognizes common counts, repeated words and simple negation. Review the results against the recording. Automatic accents use `snap` unless overridden, silenced or disabled.

**Flight and lift.** A matched throw and catch use the same arc for gaze and prop position, with a slight lead for the eyes. Explicit `pose` channels take precedence. `follow_flight:false` disables tracking on that shot. Use `clear_supports:false` when hand-directing clearance on a custom surface; inspect the whole motion. `grip_width` sets the separation of the two wrist targets during a transfer.

### Lens and motion

Word cuts default to `motion_fx:"auto"` and `motion_strength:1`. Silent `authored` studies default to `manual`. A brief, continuous take or word cue can control accents. See [Motion FX](motion-fx.md). `plan.json` includes `motion_mode` and a `motion_fx` event list. Each row of `frames.jsonl` lists active event IDs. `motion-fx.json` contains the schedule; Blender writes `motion-bake.json` with cameras, object groups and set-local samples.

Run `python3 studio.py catalog` for the complete list. Angles:

```
extreme-wide wide full cowboy medium medium-close close extreme-close
insert macro low high worm bird top drone profile back three-quarter dutch
two group ots reverse-ots pov eye ground reaction
```

Moves:

```
locked push pull truck-left truck-right pedestal-up pedestal-down pan-left
pan-right tilt-up tilt-down arc-left arc-right orbit crane-up crane-down
follow lead zoom-in zoom-out dolly-zoom handheld rack whip impact
drone-in drone-rise drone-pass
```

`two`, `ots`, `reverse-ots`, `pov` and `rack` need `listener`. `reverse-ots` changes the focus subject; `pov` looks from the listener toward the lead. Place partners facing each other for over-shoulder setups. For `insert`/`macro`, supply `target:[x,y,z]` for a fixed detail or `focus_prop:"id"` for a moving mesh. Choose one. Exterior `drone` views need a drone path and at least six frames. Review reverse angles for missing scenery. Tune `az`, `el`, `roll` in degrees, `span` (vertical metres at focus), `lens` (12–200 mm), `fstop` (0.7–32), `speed` (0.1–3 for camera motion) and `ease` (`smooth linear in out sine ramp hold`). `lead_room` on a single actor sets horizontal space on the gaze side in frame widths (−0.24 left to +0.24 right). Use `pace` independently for walking. Blender evaluates actual focus and framing.

`keep` selects cast IDs, `protect_hands:true` includes hands in a close shot, `show_props` adds named objects and `safe_margin` defaults to 0.035 per side. Blender checks the entire shot and may adjust its axis and focal length uniformly. `auto_fit:false` rejects a required adjustment. Read the final camera in `framing.json`. Check foreground occlusion, focus and expressions on actual frames.

## Actors, assets and crowds

Local Z is up, the default camera is on negative Y, and an unrotated actor faces −Y. For a generated brief use `{"lead":"Avi","cast":{"Avi":{},"Asha":{"npc":7,"shirt":"d71d58"}},"lines":["Avi waved.","Asha smiled."]}`. For a directed `story.json`, supply an `at` position for every actor, e.g. `"Avi":{"at":[-0.84,0],"avatar":"deepu-teal","identity":"Deepu"}`. `npc` accepts an integer 1–10 or a map, e.g. `{"hair":7,"eyes":3,"nose":4,"mouth":2,"seed":651}`. Colours are six hex digits without `#`. See `npc.md` for overrides. A bare entry or a `wardrobe` entry uses the same modular rig. Select a base `wardrobe` before overriding `shirt_id` or `pants_id`.

For a user-supplied **separate-part** avatar, add `model:"models/hero.glb"` or a packed `.blend`, optional `model_scale`, and `parts` mapping the Blender object names to control pivots. Example: `{"body":"Torso","head":["Head","Hair"],"left":"LeftArm","right":"RightArm","legL":"LeftLeg","legR":"RightLeg","mouth":"Mouth"}`. Map every visible attachment to its corresponding pivot. Use a clean standing pose, feet at ground, approximately 2.35 m high, hips at .81, shoulders at 1.46, face centre at 1.96. Align the separate mouth to the mouth pivot; it opens using measured audio energy plus timed vowel/closure heuristics. `speaking:false` permits silent models without a mouth. The importer preserves supplied appearance; it cannot infer an arbitrary skinned skeleton or facial rig. For a single skinned mesh, retarget bones and visemes in the project copy before checking. Do not replace a requested model.

For a skinned avatar, map `bones` instead of `parts`: `body head left right legL legR` are required. Optional `kneeL/R`, `ankleL/R`, `elbowL/R`, `wristL/R`, `jaw`. A mapping is a bone name or `{"name":"UpperArm.R","axis":[0,90,0],"weight":1}`. Choose `armature` by name. Set `morphs` to a map such as `{"mouth":"JawOpen","blink":"EyesClosed","viseme_a":"AA"}`. Speech needs a jaw or mouth shape. Test the actual rig; orientations, constraints, finger and prop binding vary.

**Calibrated armature reaches.** A two-link skinned arm needs a mapped upper arm and its directly connected forearm (`right` + `elbowR`, or `left` + `elbowL`), positive uniform bone scales and no constraints on these two bones. Set `grips` on the cast entry, e.g. `{"right":{"at":[0,0.316,0],"pole":[-0.24,0.22,-1]},"left":{}}`. `at` is a grip point in forearm bone coordinates, defaulting to the tip. `pole` is the actor-local elbow bend direction. Calibrate to the real mesh and use `contact` for its actual reach. Unreachable targets stop the build. This adapter checks the socket; verify the deformed hand, sleeve, fingers and orientation on the supplied mesh. For claps, use a built-in rig or provide a custom palm-surface adapter and validate the mesh contact.

Place example: `"lane":{"set":"street","time":"golden","npcs":36,"actors":["Asha","Kavi"],"at":{"Kavi":[0.84,0]},"assets":[{"file":"vehicles/kenney/van.glb","at":[-5,11.5,0.04],"rot":[0,0,90],"scale":1.2,"path":[[1,-5,11.5,0.04],[90,5,11.5,0.04]]}]}`. `path` uses absolute `[frame,x,y,z]` keys. Set names: `bathroom beach bedroom cafeteria campus city classroom custom diner downtown forest hallway hills kitchen library living market meadow office oldtown park plaza school space sports street studio suburb`. `custom` requires supplied geometry. Set `floor:false` for an existing floor. Times: `day golden night`. For the main light set `key_side` to 1 or −1 and `key_power` to 0–8 (multiplier). Themes: `bright heritage garden modern`. Weather: `clear rain snow leaves sparks smoke confetti mist`. `traffic` is street-only. Give imported assets a `footprint:[width,depth,height]` in world metres for routing. Use `solids` or `platforms` arrays of `[xmin,ymin,xmax,ymax,topZ]`. Check actual clearance on moving tracks, terrain edges and steps.

For hand props attach an asset entry to a cast member's `props`, with `parent` = `left`, `right`, `head` or `body` and a local `at`/`rot`/`scale` (palm approximately `[0,0,-0.59]`). Verify the grip from both sides; animate changes of owner deliberately. `kits/` offers furniture, restaurant, kitchen pieces; `vehicles/` includes a van, SUV and emergency vehicles. Preserve all referenced textures/binaries. For new geometry use the project copy of `stage.py`. `custom/` can hold imported helper modules; explicitly call them from the project, never execute arbitrary data.

Set `npcs` to 0–120 on outdoor/open sets or 0–12 on interiors. Rendered extras have differentiated outfits, scale, skin and hair; lanes include moving and stationary figures with staged delays. NPC count is per set, not necessarily visible at once. Select only as many as make sense; for packed crowds author overflow lanes, camera coverage and occlusion tests. Named actors have independent facial animation and hand poses.

## Original speech and music

`python3 -B studio.py lipcheck` requires the original recording and matching `voice/timing.json`. It writes `out/<revision>/lip-sync.json` with word IDs, speakers, energy, shape, opening, cue source, possible offsets and the intended controls for Deepu and NPC mouths. Inspect the actual performance and listen to the recording together. Check uncertain words, lip closures and short vowel transitions.

The full original `voice` is the master clock and audible recording. Optional `speaker_tracks` maps actors to isolated, full-length, time-aligned recording files for energy measurement. Use a `phonemes` map or JSON path with intervals in absolute seconds, e.g. `{"Asha":[{"start":0.1,"end":0.18,"sound":"m"},{"start":0.18,"end":0.31,"sound":"aa"}]}`. Supported mouth shapes: `rest closed a i e o u f r teeth kiss`; `speech.py` maps common phone labels. Without measured keys the fallback uses spelling and energy. Inspect speech against the real take. For overlapping dialogue supply measured speaker tracks; the main caption timeline still requires ordered tokens.

Optional `score` is a list of `{"file":"audio/bg.mp3","start":0.0,"end":2.7,"volume":0.08,"fade":0.2}`. Music ducks under speech. Timing in `foley` uses 1-based frames: `[{"frame":28,"effect":"click","volume":0.1}]`. Individual word cues can set `sfx` and `volume`. Avoid doubling automatic hits; `auto_sfx:false` disables them.

**Effect alignment.** All 11 bundled WAV files have measured accent positions keyed by file hash. For a different file, use `sync_ms` on the word cue or Foley event to mark the accent within that file. For example, `{"frame":25,"effect":"click","sync_ms":48.2}` places the sound at 48.2 ms into the WAV on frame 25. The default for an unknown file is 0 ms. Planning checks the marker against the file duration. `mix-cues.json` lists delays and any leading trim in 48 kHz samples, with one film frame equal to 1,600 samples. Trimming at the start affects only the effect. Review the final mix by ear.

## Rendering and review

1. Run `studio.py plan`, `check`, then `bundle`. Check `pace.json`, `shot-list.json`, `pace-bake.json` and `word-proof.json`. `bake` writes an editable packed scene. `bundle` reuses a valid bake or builds one. Render the selected five seconds on an approved GPU. Use `review-motion --input /path/to/result.zip` for decoded checks and a local `watch.mp4` containing the original mix. With multiple live GPUs use [bundle --workers N](README.md#split-one-moving-preview) and pass the folder of verified parts to `review-motion`. Review all 150 frames, or the full clip when shorter, at 864×1536 or better with at least 24 samples. Stills can help resolve an individual grip or expression.
2. After watching, approval and both complete reviews, copy `out/<revision>/review-<id>/review-template.json` to `out/<revision>/review.json`. Preserve the generated revision, shot count, preview folder, rapid and inspected word IDs and `watch_sha256`. Fill `pass1` and `pass2` with distinct findings. In `word_review`, record `meaning`, `motion` and `look`, `findings` for flagged words and `screening` for any decoded warnings. Set `look_approved:true` only on actual approval. Keep the file-by-file reviews alongside it. The approved scene, proof, recording, preview, Blender version and engine must still match. Changed sources require a new revision and review.
3. `frames --device gpu`: use persistent storage, monitor printed progress, retain `inputs.json`, `halfway.json`, `frames/checkpoint.json`, matching images and source. Each PNG has a digest. Resume only on the same build. Transfer the snapshot while the job runs; a manifest alone is not a backup.
4. `finish`: H.264/AAC master at native 1080×1920/30, word-synced libass overlay, optional music ducking, Foley on the contact frame. Effects: `snap click drop camera hit break pop ting whoosh-1 whoosh-2 whoosh-3`. Use `auto_sfx:false` to suppress default stomp/reveal accents. Inspect the actual soundtrack against `sfx-plan.json`.
5. `verify`: checks hash, both tracks, count, rate, size, start times, duration and full decode. Also inspect rendered output per shot for clipping, black frames, freezes, flicker, caption overlap, camera occlusion, continuity and synchronized speech. It cannot substitute for watching and listening.
