# Deepu D · recurring Blender character

Deepu is the lead in each new story. These are five costumes for the same person. The front design comes from Deepu’s full-body reference. The back and hidden details were modelled for this collection. Start with teal on a fresh channel, then advance through the table once per new project. Use the teal look when the person asks for the original reference. See [all five looks](assets/Deepu/Deepu-5-Looks.jpg).

| Cast `avatar` | Outfit |
| --- | --- |
| `deepu-teal` | Teal zip bomber with a black hood, striped sleeves, cargo trousers and matching high-tops |
| `deepu-varsity` | Cherry varsity jacket, cream sleeves, star patch, 07 on the back, blue denim |
| `deepu-street` | Mango pullover hoodie with drawcords and pouch, olive cargo trousers |
| `deepu-racer` | Cobalt racing jacket with white bands, protective pads and dark racing trousers |
| `deepu-royal` | Purple sherwani, gold embroidery, cream churidar and curled-toe shoes |

`python3 -B library.py avatar` lists the choices. `python3 -B library.py --check` checks their file hashes. For automatic rotation give `design.py` the original script, optionally `--lead Avi` to specify which role Deepu plays. For a fixed look, use this cast fragment in a brief or `story.json`:

```json
{"cast":{"Deepu":{"identity":"Deepu","avatar":"deepu-teal","at":[0,0],"yaw":0,"size":1}}}
```

The project builder copies `kits/deepu/` automatically. `design.py --cast-from` imports the identity and rotates the outfit. Add `--continue-look` to keep the exact outfit or use `--hero-look deepu-racer` for a specific choice. Reopen an existing project for reshoots. Each rig contains a `Deepu.D` armature, 32 bones and 23 named facial controls. Use the Blender files for production. Mobile GLBs are exchange copies with simpler materials.

## Acting and checks

- The reference expression is the open grin (`face: "grin"`). Speech drives 11 mouth states. The eyes support gaze, blinks, widening and winking. The brow, head, wrists, fingers and pendant remain editable. `lipcheck` reports intended blend weights. Check closures and fast transitions against the recording and decoded footage.
- `deepu_motion.py` uses the armature's rest lengths and foot positions, solves both hand targets and drives the pendant from the body. Use Studio's story props with ownership events. For a close grip, pose the `Digit0` thumb and `Digit1`–`Digit3` bones, including the `.tip` segments, to suit that specific object. Check palms on claps and both grips on handoffs.
- Check collar clearance with the chin down, the cyan fringe on head turns, the open centre of the D, the full shoe sole on planted steps, and the sherwani hem on long steps and seated poses. The garment is skinned, without a live cloth simulation. Adjust the shot or weights if a joint clips.
- Each model is a self-contained Blender collection asset, front facing −Y, +Z up, soles at 0. Open in Blender 4.5 LTS or compatible newer Blender. Toggle overlays to see the rig. Keep set, lights and camera in the production project. Existing projects retain the template they were built from; work in a fresh updated project or explicitly port the asset and adapter together.
- For an approved change, keep a backup, rebuild the affected models from `assets/Deepu/source/build.py` in a separate copy, check `index.json` and rerun `check.py`, `fit.py` and `verify_skill.py`. Ship matching files and manifest. Geometry tests do not replace GPU picture review.
