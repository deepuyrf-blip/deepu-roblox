# Deepu's modular NPCs

Use this kit for random cast members, speaking side characters and crowds. For Deepu use `deepu.md`. Keep the clay library neutral. Blender assigns object-level materials to the film scene when it builds the shot. Each actor has a stable selection and colour seed, independent of the camera, frame and location.

```json
{
  "cast": {
    "Deepu": {},
    "Tara": {"role":"friend","npc":{"hair":10,"eyes":3,"nose":1,"mouth":6}},
    "Vendor": {"role":"vendor","npc":4,"shirt":"a44847"},
    "Visitor": {"role":"visitor"}
  },
  "places": {"market":{"set":"market","npcs":12,"roles":["local","shopkeeper","courier"]}}
}
```

Use the snippet inside a `design.py` brief with the actual lines. The empty Deepu entry lets the planner select his next outfit. For direct `story.json` authoring, give each person an `at` position and Deepu an explicit `avatar`. Scenes instantiate the 65-part library from `kits/npc/NPC-Parts.blend`. See `python3 library.py npc_part` for all IDs, [the gallery](assets/index.html#cast) for labelled previews or [the kit guide](assets/NPC/README.md) for posing and rebuilding.

* `npc: 1` through `npc: 10` choose one complete reference row. An object mixes parts independently. Hair 1–10: spikes, side sweep, coils, curtains, quiff, high ponytail, bob, waves, twin buns, braid. Hair 0 is bald. Eyes include brows. Eye 7 is a closed smile; pick another set for gaze. Mouth 6 includes braces. Teeth, pupils and eyebrows are geometry.
* Leave optional choices out for automatic casting. Keep the `npc` map, its seed and any colour overrides with the actor across sets. For repeat episodes use `--series` and `--cast-from`. Use stable actor names or `identity`. A background performer who must recur or speak needs a named cast entry.
* Override `skin`, `hair`, `iris`, `shirt`, `pants`, `trim` and `shoe` on the actor using six hex digits. `npc.hair` is a mesh number. A printed `wardrobe` controls the fabric print. Use `wardrobe: null` for plain cloth. On a place, `extras` supplies optional wardrobe IDs. Never combine `npc` with a custom `model` or Deepu `avatar`.
* For actors, blink, gaze, brows and 11 speech poses follow Studio keys. Hand meshes switch between open, fist and point. Check grip and clap contact, hair clearance, texture seams and expression timing in the GPU preview. Extras share mesh data and use lighter motion with static expressions. For a facial reaction, cast a named actor.
* Test from the skill folder with `python3 -B -m unittest discover -s tests` and `blender -b --factory-startup -t 4 --python-exit-code 1 -P tests/npc_lab.py -- /path/to/test-output`. The tests build scenes without rendering.
