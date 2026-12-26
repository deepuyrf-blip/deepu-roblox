# AST Roblox Shorts · Blender Studio 7.2.1 Natural

**7.2.1 · [Mistakes and prevention](prevention.md)** — New voiced briefs use `camera_rhythm:"action"` with Khronos PBR Neutral. Each word retains its timing. The camera can follow a whole action and settle before contact. For older story JSON, set `camera_rhythm` explicitly; the per-word examples below describe `"word"` mode.

Run `python3 tools/check_performance.py measurements.json` from the skill directory to check measured blink, mouth and reveal samples. The public kit keeps its original Deepu D and modular NPC rigs. `template/portrait.py` provides layered eyes, gaze and mouth geometry for compatible custom face prints. It does not replace the public rigs automatically. The private cast and film assets are excluded.

**Pehle har scene ka prompt likho.** Read [scene-prompts.md](scene-prompts.md) before staging. Keep the original line intact. If it contains two or three actions, write two or three separate `shots[].prompt` directions. Include the location, light, motion, emotion, camera path and handoff. Run `python3 studio.py prompts` before alignment, then check the timed sheet after `plan`. Resolve missing directions before building.

Start outdoors with a fast descending drone where the subject stays readable; use a high crane indoors. Vary tracking, height and angle with each word. Keep actors alive through pauses with breathing, eye movement and weight shifts. Preserve grip, foot contact and movement across cuts. Use smooth fingerless, thumbless hands. Time VFX to the physical event: splash on wet ground, dust on dry ground, no effect for quiet dialogue. Keep the original voice, pauses, BGM and mix levels unchanged.

**Har word ka apna shot.** [5-second editable Blender demo](assets/Word-Shots-6.4.blend) · [Frame guide](word-shots.md) · [Motion FX](motion-fx.md). Demo mein 13 alag cameras aur 5 continuous actions hain. F1–11 mein drone neeche aata hai. F81 se F109 tak camera badalte hue bhi ball aur dono characters ki nazar follow karo. F131 aur F139 par dono taaliyan alag check karo. Demo silent hai.

**Nayi story:** Awaaz ki speed, pauses aur repetitions same rakho. `beats[].shots` se action direct karo. Har word ke liye `cues` mein ek alag visible change likho. Angle ke liye `view`, pose ke liye `pose` aur pause ke andar movement ke liye `keys` use karo. `motion_fx:"auto"` event ke hisaab se effects lagata hai. Halke effects ke liye `motion_strength` ko `0.5` karo.

**Update:** Purane `deepu-roblox/` folder ka backup alag rakho. Nayi copy hamesha khaali folder mein extract karo. Projects aur outfit history skill ke bahar rakho.

**Phone par:** [Teal jacket wala 3D model](assets/Deepu/Mobile/deepu-teal.glb) kisi GLB viewer mein ghuma kar dekho. [Offline gallery](assets/Deepu-6.4-Phone.html) mein 92 model references hain. Ye pehle ki photos hain. Natural lighting, camera aur depth ke liye Blender demo ka GPU preview dekho. [Saare assets](assets/index.html) · [Guide](assets/README.md)

**Install:** Follow the [installation guide](https://github.com/deepuyrf-blip/deepu-roblox#install) for the OpenCode command or Claude Code. The standalone `.skill` file is a ZIP with `deepu-roblox/SKILL.md` and its supporting files. From this folder run `python3 -B tools/verify_release.py`, then `python3 -B -m unittest discover -s tests` with Pillow installed. External Blender, FFmpeg, GPU access and speech recognition models are separate.

**Natural** is the only scene look. [Deepu](deepu.md) keeps his face, cyan forelock, D locket and five-outfit rotation. Material changes affect all five Blender models and their GLB exports. [Supporting actors](npc.md) share a rounded rig for plain and printed clothing. Local light sources, sky, wet paving, distant haze, contact shadows and eye focus respond to the shot. See [lighting and camera](look.md).

For your own script, follow [direction.md](direction.md). Use `python3 -B design.py /path/to/lines.txt --project ~/projects/new-story` in `template/`. Set `--series` for recurring episodes; leave it off for independent productions. The included silent project is a timing and framing test.

Read [character direction](natural.md) for clothing, expression and crowd controls. In the template, `python3 library.py --check` verifies the local assets. From this folder, `blender -b --factory-startup --python-exit-code 1 -P tools/check_blender.py` constructs garment shaders, opens the part library and checks expression keys. `tools/sew.py` can regenerate the nine studio clothing sets.

This independent edition uses the `deepu-roblox` skill ID and preserves the AST story methods and original-voice workflow. Credits: Mr omi and Abhijeet Tomar / Grow With AST. See `LICENSE` and individual media licences.

## Start a project

From `template/`, run `python3 -B studies.py word-cuts /absolute/new-project` with a fresh destination, then open that directory. Use `quick-links` for short Hindi connectors. Copying the original template without selecting a study gives the older silent group-photo exercise. Use Python 3.10+, Blender 4.5.9 LTS with glTF support, FFmpeg/FFprobe with libass and H.264, and Pillow for contact sheets. If Blender isn't on PATH, set `BLENDER` to its executable. `bpy` runs inside Blender. Colab bundles support matching Blender 4.5.9 and 5.2.3 builds.

From the project directory:

```sh
python3 -m pip install Pillow
python3 studio.py doctor
python3 studio.py catalog
python3 studio.py plan
python3 studio.py check
python3 studio.py bake
```

`plan` writes `shot-list.json` and `pace.json` in `out/<revision>/`. Compare `plan.takes` to the physical actions and `plan.shots` to the timed words. `check` builds a scene without drawing. Inspect `pace-bake.json` and `word-proof.json` for per-frame keys, camera travel, sightlines, projected detail and contact frames. `bake` also saves the packed `scene.blend`. The [included study](assets/Word-Shots-6.4.blend) opens on the first shot. Scrub the timeline, press Numpad 0 to leave the camera or Shift + Alt + Z for overlays. Solid view shows approximate colours. Check lighting, sharpness, motion blur and pace on the GPU. The sample has illustrative word times and no recording.

On an authorized render runtime, for example a Colab GPU, use:

```sh
python3 studio.py preview --device gpu --select 15,84,120
```

Use the approved GPU for previews and masters. EEVEE Next needs an NVIDIA graphics runtime with the EGL driver and provider manifest. A compute-only runtime can lack graphics support. Stop on a failed GPU check; keep the chosen account and engine. The explicit `"engine":"cycles"` option uses a GPU with OpenImageDenoise. Default preview size is 864×1536 with 24 samples; use `--width 1080` for native detail. Master frames are 1080×1920 at 30 fps.

## Review motion on a Colab GPU

From a **project copy** run:

```sh
python3 -B studio.py bundle
```

The command reuses the verified packed scene or bakes one locally. It writes `Colab-Motion.ipynb`, `motion-<id>.zip` and a JSON receipt to `out/<revision>/`. Word cuts select five continuous seconds of demanding action, or the whole clip if shorter. Override with an inclusive range such as `--range 1:150`. Shorter excerpts are useful for diagnosis. Approval requires a full five-second moving sample at 864×1536 or above and at least 24 samples, limited by total clip length. Review the inputs before any upload: the ZIP excludes project audio and transcript files, but markers and camera metadata can disclose dialogue and direction. Use only trusted packed scenes.

1. In the approved Colab account, open the generated notebook, choose a GPU, run the cell and upload **one** matching motion ZIP. Keep the tab open during transfer. The notebook verifies the Blender archive matching the bake. Preview receipts record EEVEE temporal anti-aliasing samples or Cycles GPU denoising.
2. A repeated upload in the same runtime reuses complete PNGs with matching dimensions and hashes. Use the exact same ZIP and notebook. A reset runtime loses its temporary cache. The halfway file records progress; keep an independent backup of frames and checkpoints for long production jobs.
3. Save `preview-<id>.zip` locally. From that same project run `python3 -B studio.py review-motion --input /absolute/path/to/preview-<id>.zip`. The command checks the request, revision, packed scene, video hash, buffer, reported GPU, timing, frame coverage and decoded picture. Inspect `review-<id>/preview.mp4` and `screening.json`. Review holds, weak cuts, brightness jumps, dark or white frames and repeated images. For a recorded film, watch `watch.mp4` with the original mix at its exact sample offset, then watch muted. Use the blank `review-template.json` to document the actual checks, findings and approval in `out/<revision>/review.json` as described in [api.md](api.md).

After successful download and verification, disconnect the runtime immediately. Use `python3 -B studio.py motion --device gpu` when the full working project is already on the authorized GPU machine. Inspect the frames around each important event. Get the person's approval of the moving picture before the master.

### Split one moving preview

Count the authorized runtimes with a connected GPU. For example, with five live GPUs:

```sh
python3 -B studio.py bundle --workers 5
```

Studio writes one shared input ZIP and five notebooks under `colab-<id>-5/`. Start the numbered notebooks together, one per runtime. Upload the same input ZIP to each. For 150 frames each GPU draws 30 frames. Global frame numbers, the active camera, the effect history and shutter timing survive worker boundaries. Each notebook keeps its own checkpoint. A repeat in that runtime resumes its verified frames.

Each notebook returns a `part-<id>-acct-N.zip` of numbered PNGs with its receipt. Download into an empty folder. Run `python3 -B studio.py review-motion --input /path/to/part-<id>-acct-1.zip` with the actual file name as soon as each part arrives. This verifies the account's range, hashes and PNG decoding. Disconnect that runtime immediately after verification. Keep the ZIP. Once all five arrive, run:

```sh
python3 -B studio.py review-motion --input /path/to/parts-folder
```

Studio checks the combined frame order and worker receipts, then encodes the moving preview once. Complete the review of the combined clip. A single part cannot authorize a master.

## Real production

See `SKILL.md` for the creative workflow and `api.md` for exact fields. The sample does not authorize a master. `python3 -m pip install faster-whisper` enables local speech recognition; alternatively import the user's checked word timestamps. `align` never replaces the locked file. A new recording requires new timing.

`python3 studio.py frames --device gpu` writes individual native PNGs from the precise packed scene that passed preview. Transfer the whole working project with its reviewed revision, scene, reports, preview, `frames/` and checkpoint. Resume using the same Blender version, engine and command. `python3 studio.py finish` checks and assembles frames and mixes the original take with requested tracks into `master.mp4`; `python3 studio.py verify` checks the downloaded copy. Save enough disk space for the PNGs. Port Blender UI edits to project Python, rebuild and review the changed revision. Editing or replacing the approved scene invalidates its approval.

### Multiple approved GPU runtimes

For a 300-frame film on two GPUs, give each runtime its own copy of the reviewed revision. Run `python3 studio.py frames --device gpu --worker acct-1 --range 1:150` on the first and `python3 studio.py frames --device gpu --worker acct-2 --range 151:300` on the second. Each writes a checkpoint after every frame. Transfer the complete `out/<revision>/frames/acct-N/` folders, including `checkpoint.json`, into the matching local project. Continue a dropped job with its verified folder and original command, or assign only missing numbers to a new worker. `studio.py finish` checks every range, engine, Blender build, revision, frame number, hash and size, then copies the ordered sequence and encodes once. Reserve enough local space for both sets of frames. Keep a single-GPU job in its own project copy.

## Migration

Make a fresh project and bring over the recordings, exact lines, supplied models and verified timing. Set `cut_mode:"word"` and `look:"natural"` or omit both. Legacy `authored` timing is for silent exercises only. Check the first view of each old action, replace repeated visual instructions and direct every extended pause. Use `npc.hair` for hair geometry and `hair` for its colour. A wardrobe ID changes only the print. For facial cues use `face`, `blink`, `brow`, `pose.gaze` and timed phonemes. Verify scale, wrist targets, walking paths and seat height. Build a fresh preview and keep previous projects archived.

## Repeat the release checks

From the skill root, use an output directory outside the template. These checks build and inspect scene data locally without rendering. `tests/release-checks.json` records the measured scope of the 7.1 checks. The synthetic scripts test planning and timing. Only actual footage can establish final visual quality.

```sh
python3 -B tools/verify_release.py
python3 -B -m unittest discover -s tests
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/word_lab.py -- ../qa-words
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/motion_lab.py -- assets/Motion-6.3.blend ../motion-qa.json
python3 -B tests/story_bank.py ../story-checks.json
blender -b --factory-startup --disable-autoexec --python-exit-code 1 -P tests/natural_lab.py -- ../qa-natural
blender -b --factory-startup -t 4 --python-exit-code 1 -P tests/hero_lab.py -- ../qa-hero
blender -b --factory-startup -t 4 --python-exit-code 1 -P tests/npc_lab.py -- ../qa-npc
blender -b --factory-startup -t 4 --python-exit-code 1 -P tests/blender_lab.py -- studies ../qa-motion
blender -b --factory-startup -t 4 --python-exit-code 1 -P assets/NPC/source/split_parts.py -- --check-only
```

For a revised gallery, work on a copy. Run `python3 -B tools/part_refs.py`, `python3 -B tools/phone_gallery.py` and `python3 -B tools/gallery.py` after checking crop locations against the new photos. `tools/package_demo.py` prepares a copy of the sample bake with its textures packed and relative paths pointing into the included template. The original `release.json` checksums describe the unmodified release.

## Files

- `studio.py`: commands, revision hashes and contact sheets.
- `design.py`, `casting.py`, `lead.py`, `intent.py`, `roles.py`: script interpretation, protagonist, outfit cycle, recent history and series identities.
- `deepu.py`, `deepu_motion.py`, `npc.py`, `npc_blender.py`: rig checks, costumes, colour application, hand poses and facial controls.
- `slate.py`: plan a folder of small drafts and materialize selected projects. See `direction.md`.
- `studies.py`: `word-cuts`, `quick-links`, `rain-focus`, twelve interaction studies and the older `motion-fx` exercise.
- `word_cuts.py`, `pace.py`, `sightlines.py`: per-word views, timing, fitted cameras, projected evidence, sightlines and approval checks.
- `ball_contact.py`, `prop_detail.py`, `pitch.py`: evaluated palm contact, detailed stock props and the outdoor sports set.
- `motion.py`, `preview_colab.py`, `screening.py`: GPU motion previews, cache integrity and full decode.
- `lipcheck.py`, `interaction.py`, `continuity.py`: mouth timing, claps, flight tracking, lift clearance and prop ownership across locations.
- `blocking.py`, `space.py`, `business.py`, `objects.py`: speed, independent tracks, routes, ownership, contacts and seats.
- `framing.py`, `graphics.py`, `worlds.py`: camera fit, timed 3D marks, interiors and exteriors.
- `wardrobe.py`, `appearance.py`, `gestures.py`, `skeleton.py`, `speech.py`: body, materials, hair, expressions, animation, retargeting and phonemes.
- `direct.py`: word indexing, framing, motion, path sampling and numeric checks.
- `performance.py`, `cast.py`: speech, poses, foot contacts, clothing, custom character binding and crowds.
- `stage.py`, `natural_stage.py`, `natural.py`: materials, sets, lighting, sky, weather, focus defaults and validation.
- `film.py`: Blender build, cameras, timeline, stills, rendering and resume.
- `voice.py`, `master.py`: original recording analysis, ASS captions, mixing, export and verification.
- `kits/`, `vehicles/`, `fonts/`, `audio/`: local data and licences. No downloads are needed for the silent example.
