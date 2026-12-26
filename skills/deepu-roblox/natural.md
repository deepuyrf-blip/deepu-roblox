# Directing characters · Studio 7.1

Follow the [word-camera clock](word-shots.md) while keeping body mechanics on the take clock. Stagger eyes, head, shoulder and hand. Let the foot push before the hip passes it and let the torso brake after the last plant. Check the first, last and contact frames of each word at recording speed. A camera move over motionless acting needs another performance pass.

For the stock throw and catch, Blender measures each open palm, fits the ball and directs gaze toward its moving centre. Inspect the fingertips, wrist silhouette and eye lead from release to catch. Generated parcels use a carrying sling; apples and cups use offset grips. Inspect `word-proof.json` for hand probes, palm gaps, ownership and support clearances. Check custom grips against the supplied mesh separately.

Before approving a performance, watch the approach, hit and recovery together. A correct wrist coordinate on one frame can hide a later collision. For a pickup, compare the bottom of the object with the supporting surface until it is clear. For a clap, inspect both palms and their reopening. For a catch, follow the listener's eyes through the apex of the arc. Keep the natural variations that help the story while guarding the precise contact frames.

## Choose the cast

Direct the story around [Deepu D](deepu.md). Change only his costume between films and keep the gold pendant and cyan forelock visible in a clear establishing shot. Use the supplied avatar and its actual rig when specified. For supporting characters and extras, choose modular NPCs as in `npc.md`. Check the silhouette at phone size.

```json
{
  "at":[-1.02,-0.26], "yaw":12, "size":1,
  "npc":{"hair":3, "eyes":2, "nose":6, "mouth":1},
  "shirt":"218784", "skin":"bf815b"
}
```

- Run `python3 library.py wardrobe`, `python3 library.py npc_hair`, `python3 library.py face` or `python3 library.py surface` in the project to list matching IDs.
- A printed `wardrobe` always dresses the rounded shirt and shorts. The catalog contains 111 clothing entries, including `tide cherry saffron pine orchid cobalt mint ember sea`. Select a base wardrobe and optionally mix layers with `shirt_id` and `pants_id`. Check fabric seams and skin coverage from both sides.
- `npc.hair` selects geometry (1–10, or 0 for bald). `hair` sets the colour. For example, `"npc":{"hair":8},"hair":"39261f"` selects brown waves. Check the temples, scalp, chin, shoulders and eyes through a turn.
- `face` and `reaction` direct the 3D controls. The catalog accepts 48 expression names and three aliases; related names may share a pose. Use `brow`, `blink`, `pose.gaze` and head angles to refine the emotion. Add real accessories for eyewear. Time lip closures against the recording.
- `extras` on a place accepts a list of wardrobe IDs for NPC shirts. An empty list uses unprinted extras. Avoid matching the leads. Place pedestrians behind the action and reserve actual actor tracks for any speaking or close-up extra. Count refers to people in the set, not a promise they are all visible at once.

## Animate weight and gaze

Plan contact first. Let the eyes lead the head by about 3–6 frames. Breathing offsets the elbows and weight shift; a gesture settles through the wrist. The NPC hair and shirt follow the body with a small lag. Deepu’s pendant follows torso motion. The rigs use animation keys. Use `pose` to specify `twist`, `elbowL`, `elbowR`, `wristL` or `wristR` in degrees. Positive elbow flexion bends the arm. Set explicit return keys. Give a heavy reach more anticipation.

In a walk the support foot stays planted. The two-link leg solves knee bend and the ankle compensates for leg rotation. Examine turns, changing heights and foot contact on adjacent frames. Check extreme poses for gaps, mesh overlap and sleeve or prop clipping. Inspect repeated words as separate accents. Give speaking, listening and background actors distinct timing.

## Light and camera

See [Natural lighting](look.md) for light and focus controls. The daylight HDR supplies indirect light and reflections. Mapped finishes such as `brick` and `concrete` have paired colour and normal maps. Six terrain finishes use procedural tint and relief. Trees combine tapered branches and individual folded leaves. Place textured surfaces near enough for their scale to make sense on a phone.

Start at a three-quarter angle with foreground, subject and distant background on separate planes. Introduce the location with a wide, cut on intent, track a real path and hold the result. Use a 35–55 mm lens to start; adjust `span` for shoulder width. Keep hand silhouettes separate from eyes and hair. Rack focus only if it changes what a viewer understands. Check lighting and silhouette against the surrounding shots.

## Library provenance

The clothing atlases, environments and surface maps come from the AST kit. Preserve original credits and asset notices. See `LICENSE` and `template/textures/LICENSE.txt`. Six terrain finishes use procedural shaders; the original terrain maps are excluded. Check the rights for your chosen assets before distributing a film or repackaging media. The package excludes account details, production history and voice recordings.
