# AST Roblox Shorts · Blender Studio 6.3 Natural

**Motion FX:** [5-second editable Blender demo](assets/Motion-6.3.blend) · [Controls and examples](motion-fx.md). Nayi stories mein action ke saath effects automatic lagte hain. Agar effects halke chahiye toh `motion_strength` ko `0.5` karo. `motion_fx` ko `"off"` karne se ye saare effects band ho jayenge.

**Update:** Purane `deepu-roblox/` folder ka backup alag rakho. Nayi copy hamesha khaali folder mein extract karo. Projects aur outfit history skill ke bahar rakho.

**Phone par:** [Teal jacket wala 3D model](assets/Deepu/Mobile/deepu-teal.glb) kisi GLB viewer mein ghuma kar dekho. [Offline gallery](assets/Deepu-6.3-Phone.html) mein 92 model references hain. Ye pehle ki photos hain. Natural lighting, camera aur depth ke liye Blender demo ka GPU preview dekho. [Saare assets](assets/index.html) · [Guide](assets/README.md)

**Install:** Follow the [installation guide](https://github.com/deepuyrf-blip/deepu-roblox#install) for the OpenCode command or Claude Code. The standalone `.skill` file is a ZIP with `deepu-roblox/SKILL.md` and its supporting files. From this folder run `python3 -B tools/verify_release.py`, then `python3 -B -m unittest discover -s tests` with Pillow installed. External Blender, FFmpeg, GPU access and speech recognition models are separate.

**Natural** is the only scene look. [Deepu](deepu.md) keeps his face, cyan forelock, D locket and five-outfit rotation. Material changes affect all five Blender models and their GLB exports. [Supporting actors](npc.md) share a rounded rig for plain and printed clothing. Local light sources, sky, wet paving, distant haze, contact shadows and eye focus respond to the shot. See [lighting and camera](look.md).

For your own script, follow [direction.md](direction.md). Use `python3 -B design.py /path/to/lines.txt --project ~/projects/new-story` in `template/`. Set `--series` for recurring episodes; leave it off for independent productions. The included silent project is a timing and framing test.

Read [character direction](natural.md) for clothing, expression and crowd controls. In the template, `python3 library.py --check` verifies the local assets. From this folder, `blender -b --factory-startup --python-exit-code 1 -P tools/check_blender.py` constructs garment shaders, opens the part library and checks expression keys. `tools/sew.py` can regenerate the nine studio clothing sets.

This independent edition uses the `deepu-roblox` skill ID and preserves the AST story methods and original-voice workflow. Credits: Mr omi and Abhijeet Tomar / Grow With AST. See `LICENSE` and individual media licences.

## Start a project

To reproduce the group-photo test, copy the entire `template` folder to a fresh location. Use Python 3.10+, Blender 4.5.9 LTS with glTF support, FFmpeg/FFprobe with libass and H.264, and Pillow for contact sheets. If Blender isn't on PATH, set `BLENDER` to its executable. `bpy` runs inside Blender. Colab bundles support matching Blender 4.5.9 and 5.2.3 builds. The sample uses Deepu as Kabir, Pia as a modular NPC and 36 extras.

From the project directory:

```sh
python3 -m pip install Pillow
python3 studio.py doctor
python3 studio.py catalog
python3 studio.py plan
python3 studio.py check
python3 studio.py bake
```

`check` builds a fresh scene without drawing. `bake` additionally writes `out/<revision>/scene.blend`. The [included demo](assets/Studio-6.3.blend) opens on the first shot. Scrub the timeline, press Numpad 0 to leave the camera or Shift + Alt + Z for overlays. Solid view shows approximate colours. Check the final materials and lighting on the GPU. The sample has illustrative word times and no recording. The scene contains animation, cameras, markers, lighting and materials; audio and captions are post-production tracks.

On an authorized render runtime, for example a Colab GPU, use:

```sh
python3 studio.py preview --device gpu --select 15,84,120
```

Use the approved GPU for previews and masters. EEVEE Next needs an NVIDIA graphics runtime with the EGL driver and provider manifest. A compute-only runtime can lack graphics support. Stop on a failed GPU check; keep the chosen account and engine. The explicit `"engine":"cycles"` option uses a GPU with OpenImageDenoise. Default preview size is 864×1536 with 24 samples; use `--width 1080` for native detail. Master frames are 1080×1920 at 30 fps.

## Review motion on a Colab GPU

From a **project copy** run:

```sh
python3 -B studio.py bundle --range 30:52
```

This bakes a scene locally with the chosen engine. It writes a matching `Colab-Motion.ipynb`, `motion-<id>.zip` and JSON receipt to `out/<revision>/`. Use an inclusive range inside the project. Choose up to 150 frames or 2–3 key shots for initial approval. Review the inputs before any upload: the Blender scene contains visible assets and word markers. Audio and transcripts from the project folder are excluded, but marker names can disclose dialogue. Use only your own trusted packed scenes.

1. In the approved Colab account, open the generated notebook, choose a GPU, run the cell and upload **one** matching motion ZIP. Keep the tab open during transfer. The notebook verifies the Blender archive matching the bake. Preview receipts record EEVEE temporal anti-aliasing samples or Cycles GPU denoising.
2. A repeated upload in the same runtime reuses complete PNGs with matching dimensions and hashes. Use the exact same ZIP and notebook. A reset runtime loses its temporary cache. The halfway file records progress; keep an independent backup of frames and checkpoints for long production jobs.
3. Save `preview-<id>.zip` locally. From that same project run `python3 -B studio.py review-motion --input /absolute/path/to/preview-<id>.zip`. The command checks the request, revision, packed scene, video hash, buffer, reported GPU, timing, frame coverage and decoded picture. Inspect `review-<id>/preview.mp4` and `screening.json`. Holds, very dark or white frames and unplanned jumps need individual review.

After successful download and verification, disconnect the runtime immediately. Use `python3 -B studio.py motion --device gpu --range 30:52` when the full working project is already on the authorized GPU machine. Inspect the new view visually, including a few frames before and after each important event. Get the person's preview approval before the master.

## Real production

See `SKILL.md` for the creative workflow and `api.md` for exact fields. The sample does not authorize a master. `python3 -m pip install faster-whisper` enables local speech recognition; alternatively import the user's checked word timestamps. `align` never replaces the locked file. A new recording requires new timing.

`python3 studio.py frames --device gpu` writes individual native PNGs on your render machine. For a new runtime, transfer the full working project and the same Blender version including `out/<revision>/frames/` and its checkpoint. Resume using the identical command. `python3 studio.py finish` mixes the original take, captions, music and effects into `master.mp4`; `python3 studio.py verify` checks the downloaded copy. Save enough disk space for the PNGs. The shot plan and baked scene are distinct: if you change a pose inside the Blender UI, port that edit to project Python before using the automated renderer, which rebuilds from source.

### Multiple approved GPU runtimes

For a 300-frame film on two GPUs, give each runtime its own copy of the reviewed revision. Run `python3 studio.py frames --device gpu --worker acct-1 --range 1:150` on the first and `python3 studio.py frames --device gpu --worker acct-2 --range 151:300` on the second. Each writes a checkpoint after every frame. Transfer the complete `out/<revision>/frames/acct-N/` folders, including `checkpoint.json`, into the matching local project. Continue a dropped job with its verified folder and original command, or assign only missing numbers to a new worker. `studio.py finish` checks every range, engine, Blender build, revision, frame number, hash and size, then copies the ordered sequence and encodes once. Reserve enough local space for both sets of frames. Keep a single-GPU job in its own project copy.

## Migration

Make a fresh project and bring over the recordings, exact lines, supplied models and verified timing. Use `look:"natural"` or omit the field. Use `npc.hair` for hair geometry and `hair` for its colour. A wardrobe ID changes only the print. For facial cues use `face`, `blink`, `brow`, `pose.gaze` and timed phonemes. Verify scale, wrist targets, walking paths and seat height. Build a fresh preview and keep previous projects archived.

## Repeat the release checks

From the skill root, use an output directory outside the template. These checks build and inspect scene data locally without rendering. `tests/release-checks.json` records the original AST 6.3 benchmark before packaging for GitHub, including the original project revision IDs.

```sh
python3 -B tools/verify_release.py
python3 -B -m unittest discover -s tests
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
- `studies.py`: twelve acting and prop studies plus `motion-fx`. For example, `python3 studies.py transfer ../my-transfer` creates a separate project.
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
