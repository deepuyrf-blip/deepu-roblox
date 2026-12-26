# Har scene ka prompt pehle

`/deepu-roblox` ke saath pehle script padho. Jahan action, nazariya, jagah ya natija badalta hai, wahan naya prompt likho. Ek hi line mein 2–3 alag moments aa sakte hain. Ek hi action ko sirf angle badalne ke liye dobara shuru mat karo.

## 1. Break down the script

Keep the exact recording line once. Give each action a local word range. Include what the actor starts doing, what changes on the important word, where the action ends, what the viewer should notice, the camera path and how the next view continues. Specify the surface, time of day, light direction, foreground object, background activity, and any effect that helps explain the action. State when to leave the frame clean.

**Example:** “Deepu sadak par dauda, phir kooda aur ruk gaya.”

| Words | Scene prompt | Camera and motion |
|---|---|---|
| 1–4 · Deepu sadak par dauda, | Evening rain. Sweep down over the wet street to Deepu. A paving seam passes under his shoes. Follow his last long stride into the crouch. | Fast descending drone → low lead → shoulder track → full follow. Stay on the same side of his path. |
| 5–6 · phir kooda | Let his hips sink before takeoff. Rise with him. Keep both feet and their shadows in the frame. A little water kicks out when the soles land. | Side arc → rising crane. Leave the air clear at the top of the jump. |
| 7–9 · aur ruk gaya. | Keep the droplets falling in the same place. The feet plant, shoulders brake, gold D locket settles and his eyes find the end of the street. | Side track → arc toward the locket → close push. No new effect. |

**1 line → 3 prompts → 9 cameras.** The spoken word onsets determine the cuts. The three actions run continuously through them. For “Ruk, ruk, ruk!”, one stop can use three camera views and three progressive gestures. Preserve genuine repeated actions and give each its own contact and recovery. Never split a person's name or a count into unrelated actions.

## 2. Write the prompts before building

Put directions in a JSON brief, separate from the exact dialogue. A fully directed scene can use `shots` with `on`, `hit`, `action`, `prompt` and any required controls directly. This shorter form uses automatic action suggestions:

```json
{
  "lead": "Deepu",
  "cast": {"Deepu": {"at": [-1.05, 0.35], "yaw": 43}},
  "set": "street", "time": "golden", "weather": "rain", "narrated": true,
  "places": {"street": {"npcs": 0}},
  "lines": [{
    "text": "Deepu sadak par dauda, phir kooda aur ruk gaya.",
    "prompts": [
      "Bank down the wet street to Deepu. Track his feet crossing the paving seam and stay on his left.",
      "Follow his crouch and both airborne shoes. Catch a small splash where he lands.",
      "Let the shoulders settle above planted feet. Finish on his gaze down the street with no extra graphics."
    ]
  }]
}
```

From `template/`, use `python3 -B design.py /path/to/brief.json --project /absolute/new-folder`. A plain text input creates starter suggestions. Inspect the split against the story. Correct uncertain actions, missing subjects, negations and handoffs by explicitly authoring the `shots`. The parser can miss implied actions. If a line changes locations, stage the switch explicitly with the right set and continuity; preserve the approved recording and token order.

In the project, `story.json` is authoritative. Each `beats[].shots[].prompt` holds one specific direction. If `cue.do` creates another physical action, provide its `cue.prompt`. A `cue.view` can change angle inside one action without introducing a new take. Supply each word's visible change in `cue.job`. Write actual `pose`, `keys`, `to`, `tracks`, contact and camera settings to perform it. The prompt itself never animates the rig.

`python3 -B studio.py prompts` regenerates the readable `scene-prompts.md` before voice alignment. It needs no audio, GPU or online service. Preserve manual edits to a sheet by moving them into `story.json` and renaming the old sheet. `studio.py plan` writes the timed copy under `out/<revision>/` and reports missing, duplicate or placeholder prompts in `pace.json`. Use at least four words per direction. Replace generic suggestions before production. Changing a stored prompt changes the revision. A directed word camera in Blender has the original `scene_prompt`, `place` and `job` in its Custom Properties.

### Ek hi line mein jagah badalti hai

“Deepu gali mein dauda, school gate par ruka aur class mein muskuraya.” Keep this exact line intact. In `school-route`, `beat.place` is `lane` and the next two shots use the `gate` and `room` overrides:

| Local words | Set | What must carry across the cut |
|---|---|---|
| 1–4 | `lane` → `street` | The opening drone drops to street level. Track Deepu and the book in his left hand. |
| 5–8 | `gate` → `campus` | Match the book against the iron gate as he stops. Keep the left grip intact. |
| 9–12 | `room` → `classroom` | Match the bent elbow. Reveal the desks, then arc close enough to read the smile. |

Run `python3 -B studies.py school-route /absolute/new-study` in `template/`, then `python3 -B studio.py plan` inside the new project. The five-second study has one line, three places, three prompts and twelve word cameras. The book is declared once; `travel_props:["book"]` carries it across both cuts at F52 and F100. Check `continuity.json`. On a new script, use the actual recording's word boundaries. Specify `place` on each shot that differs from the line's default.

## 3. Direct and verify

- **Opening:** Establish on the first safe exterior word with at least six frames. A moving aerial should reveal a route or place, drop toward the character and cut into the action. For an interior start with a ceiling-safe high glide. Protect any essential first contact or count and stage a drone on the first suitable exterior. Check the camera against the roof, walls, tree canopy and edges of the set.
- **Coverage:** Use the [word camera guide](word-shots.md). Start moving on frame 1. Vary the route, height, focal length and side angle while keeping travel direction consistent. Preserve the voice clock. Inspect the fitted drone's `entry_mps`, `mean_mps`, vertical and horizontal travel. Fast words get a small advancing angle that preserves head position.
- **Performance:** Match strides, arm swings, grip and prop ownership across cuts. Give the listener a delayed reaction. For stationary dialogue animate a task, gaze and weight transfer; avoid sliding feet. `pace.json` flags very short routes and empty holds. `pace-bake.json` checks the featured actor across cuts. Twelve successive frames with less than 2 mm of measured movement and almost unchanged gaze need attention. A bystander, camera move or blinking alone cannot prove the performance.
- **Look:** Check [Natural lighting](look.md) and [acting](natural.md). Give each place three planes of depth. Match sky, light direction, reflections, wet or dry paving, real contact shadows and clothing highlights to the action. Verify shadow detail and clean colours with actual footage at phone size.
- **VFX:** For each [effect](motion-fx.md) identify its source, first and last frame and visible payoff. Check the motion with effects off, then on. Keep clean dialogue clean. Verify one real moving preview on the selected GPU and wait for approval before rendering the master.

To inspect the directed example without rendering, run `python3 -B studies.py wet-landing /absolute/new-study` from `template/`, then `python3 -B studio.py plan` in the new folder. This example uses an illustrative four-second clock. It does not replace the five-second approval preview for a longer film.
