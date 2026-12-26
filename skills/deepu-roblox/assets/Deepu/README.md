# Deepu D | Blender character collection

`Blender/deepu-teal.blend` is the starting look based on the supplied front reference. The other four files change his clothes: cherry varsity, mango street hoodie, cobalt racing gear and a purple sherwani. All five share the sculpted hair and cyan forelock, skin tone, face, hands, chain and bevelled gold D pendant. Back views, unseen details and four new outfits are artistic interpretations.

## Working with the models

- Open a `.blend` in Blender 4.5 LTS or a compatible newer version. Each contains a single character collection, fitted costume, local materials and one armature. There are no external textures or linked rigs. The model faces −Y, stands on Z=0 and starts in a relaxed spread pose. For another scene use **File → Append → Collection**. Open `Deepu-D-Lineup.blend` in this folder to compare the five outfits.
- Turn on viewport overlays to reveal the `Deepu.D` rig. Select the armature, switch to Pose Mode, and use `Root`, `body`, `head`, the shoulders, elbows, wrists, legs and ankles. `Digit0` is the thumb; the other three fingers and their tips are poseable. `Pendant` pivots at the bail. Adjust fingers around a specific prop and inspect clothing on deep bends.
- The face starts in a confident grin. Select a face mesh and open **Object Data Properties → Shape Keys**. Use `Blink`, `Look.L`, `Look.R`, `Lift`, `Relax`, `Worry`, `Furrow` and mouth keys. Blend the mouth between `Closed` and a speaking shape, keeping their total at one. `Basis` is the open reference smile.
- `Mobile/` contains binary glTF exchange copies. A compatible GLB viewer can rotate and zoom the character. Procedural Blender fabric relief and some shading details vary by viewer. Use the `.blend` files for production.

## Using the upgraded AST skill

Studio 7.1 Natural casts Deepu automatically and rotates the five looks across new projects. To lock an outfit, choose `deepu-teal`, `deepu-varsity`, `deepu-street`, `deepu-racer` or `deepu-royal`. For example:

```json
{"cast":{"Deepu":{"avatar":"deepu-teal","identity":"Deepu","at":[0,0],"size":1}}}
```

The skill automatically adds the selected rig, binds the animation channels and handles speech cues. Do not combine this preset with a separate wardrobe, NPC or model.

## Rebuild and verify

Work in a new copy: rebuilding replaces the generated assets. From this directory, run the following with Blender 4.5.9 LTS:

```sh
blender -b --factory-startup --python-exit-code 1 -P source/build.py
blender -b --factory-startup --python-exit-code 1 -P source/check.py
blender -b --factory-startup --python-exit-code 1 -P source/fit.py
blender -b --factory-startup --python-exit-code 1 -P source/lineup.py
blender -b --factory-startup --python-exit-code 1 -P source/verify_skill.py -- /path/to/deepu-roblox/template
```

`index.json` pairs the original Blender files with their rig mapping and checksums. Keep the files and manifest together when updating `template/kits/deepu/`. `checks.json` covers geometry, skin weights, shared identity, front feature samples and GLB structure. `pose-checks.json` covers Studio binding, speech states, grip and foot targets. These tests use Blender scene data. Lighting, motion and picture likeness still require GPU review.
