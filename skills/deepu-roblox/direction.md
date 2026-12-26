# Direct a new script · Studio 7.1

## Start from the story

Read the entire script and listen to the original take. Decide what the audience knows before and after each line. Put only the spoken words in the source, one approved line per row. Keep names, punctuation, repeated words and incomplete endings. Leave production notes out of the recording text.

Read [Word shots](word-shots.md). Keep one camera per timed occurrence, including repeated words and connectors. Each actor follows one continuous physical trajectory through the cuts. Write down what becomes visible on each word. A runner can cross the painted line in a low tracking view, drive off the foot from a second angle and meet the listener's gaze on the third. Use a moving aerial to establish the outdoor route before the critical contact.

| Story clue | Decide before building |
|---|---|
| A family argument over a phone | Who has it first? Show the contested phone, the receiving hand and the changed relationship in the next shot. |
| A student discovers something missing | Establish where the item should be. Let the audience see the empty space before the reaction. |
| A relay race | Keep the direction of travel consistent. Show the release, flight and catch; give spectators distinct reaction delays. |
| A rule affects a town | Stage a normal routine, the exception, the first witness and the crowd's eventual reaction. |

Cast Deepu as the main character. Keep the approved names in speech, captions and cast IDs. Use the cue that changes the situation to choose the lead role; set `--lead` explicitly if the first speaker is a bystander. Keep friends, family, opponents and crowds distinct. Light the location for the time of day. Decide where the camera stands relative to the action. Vary the opening, rhythm, staging and reveal for each production. Build or import any required geometry missing from the library.

## Create a working project

Run these examples from `template/` using absolute input paths and a new project directory outside the template. Use UTF-8. The writer can instead provide a JSON brief with a `lines` array.

```sh
python3 -B design.py ~/scripts/scene.txt --project ~/roblox-shorts-blender/scene-v01
python3 -B design.py ~/scripts/episode2.json --series courtyard --cast-from ~/roblox-shorts-blender/episode1/story.json --project ~/roblox-shorts-blender/episode2
```

`--project` creates an independent copy containing local media, Python, `story.json`, `source-lines.json`, `direction.json` and a `voice/` folder. Copy in any external avatar, prop, recording or score under its project-relative path. Without a recording the planner provides **illustrative** word times and marks the project `demo` and `draft`. With `voice` specified, supply the recording and align it before `plan`. Omitting `--project` writes only the draft and design report to `drafts/` in the working directory.

**Independent story:** omit `--series`. With recent history, up to 14 seeded options are scored against the last 64 designs. The comparison includes cast, clothes, hair, place, palette, lighting, opening, camera sequence, acting, actor positions, weather, dressing and crowd size. Recent openings and palettes receive additional penalties. With no history, the first candidate is deterministic. `--take 2` requests another starting point. Inspect the result. Matching a required location or camera can be appropriate.

**Series:** keep `--series` and actor IDs stable. `--cast-from` imports supporting appearances and Deepu's identity. For a continuation add `--continue-look`. A new episode advances Deepu's outfit unless a look is specified. Map a renamed character using `identity`; list all cast IDs explicitly when a reference has ambiguous aliases. Keep supplied models and textures with the new project. `lock_sets:true` stabilizes the dressing seed and default palette for the same place ID.

**History:** `--project` reserves one design automatically after successful creation. Use `--no-reserve` for a test, or `--reserve` with a draft to count it. Reuse its directory for edits. The default `~/.local/state/ast-studio-v6/history.json` holds up to 512 signatures, including the last look and a digest of the role ID. The planner also reads an older signature when its clothing list names exactly one Deepu outfit. Use `--history /path/to/channel.json` or `AST_HISTORY` to separate channels. Keep it local. An empty history starts with teal. Preserve the history when moving to another machine or use `--cast-from` for the last project.

## Plan many scripts

Keep the draft folder private. In one UTF-8 JSONL file put a separate object on each line. Give every script a unique short ID. `brief` accepts a string with escaped line breaks or the same object as `design.py`.

```jsonl
{"id":"door-01","brief":"Ira ne darwaza khola.\nKaun hai?"}
{"id":"court-02","series":"court","brief":{"set":"school","lines":["Avi waved.","Tara smiled."]}}
```

```sh
python3 -B slate.py plan ~/scripts/queue.jsonl ~/projects/slate-01 --history ~/projects/channel.json --reserve
python3 -B slate.py select ~/projects/slate-01 court-02 --project ~/projects/court-02
```

The index lists the lead, outfit and any issues by input line. Invalid rows leave other drafts intact and cause a nonzero exit status. Only `select` copies the media library. It checks the draft digest, keeps the planned outfit and requires a fresh project folder. The clock is illustrative until a recording is aligned. `slate.py plan --reserve` counts valid entries in queue order. Omit it for a trial. When publishing a subset out of order, compare the selected looks with the last published video. Use `--cast-from` and `--continue-look` when an outfit must match exactly.

## Example brief

```json
{
  "title": "The missing key",
  "genre": "mystery",
  "lang": "hi",
  "narrated": true,
  "set": "office",
  "lead": "Deepu",
  "cast": {"Deepu": {}, "Ira": {"role": "student", "wardrobe": "mint", "npc": {"hair": 6, "eyes": 3}}},
  "places": {"office": {"time": "night", "npcs": 0, "theme": "modern"}},
  "lines": [
    {"text": "Deepu ne box khola.", "who": "Deepu", "listener": "Ira", "action": "open", "object": "box", "hit": 4, "camera": "two", "move": "push"},
    {"text": "Chabi kahan gayi?", "who": "Deepu", "action": "question", "face": "confused", "camera": "medium", "move": "arc-left", "show_props": ["box"]}
  ]
}
```

Genres: `family`, `mystery`, `sport`, `school`, `adventure`, `rule`, `comedy`, `emotion`. A line may be a string or an object with `text`, `who`, `listener`, `speaker`, `place`, `set`, time/weather, action and opening camera overrides. For the example above, direct seven word shots: Deepu spots the box → his hand approaches → lid insert → lid opens → empty interior → searching glance → Ira reacts. Use `shots` for takes and `cues` for word jobs, poses and views as in `api.md`. Setting `narrated:true` makes the default speaker off-screen. Declare all actors when giving an explicit cast or assigning IDs in lines. Use a unique place ID for a changed physical arrangement. New designs enable `travel_props`: a held portable object follows its owner into a new set. Name distinct items separately. Check arrivals and direct posture changes explicitly.

## Review and deliver

1. Compare `source-lines.json`, `story.json` and `direction.json`. Resolve pronouns, subjects, implied objects, directions, numbers, negative statements and causal order. Names and verbs are inferred from a finite vocabulary. Give an unrecognized act its own keys and geometry. Assign roles, posture, listener reactions and visible evidence for each word occurrence.
2. Run `python3 -B studio.py plan`, then `python3 -B studio.py check`. Compare `shot-list.json`, `pace.json` and `words.json` with `performance.jsonl`, `framing.json`, `pace-bake.json` and `word-proof.json`. Check the actual hero object, hand, speaking mouth and gaze before and after each cut. Correct the placement, path or acting at source.
3. Build with the reviewed recording, remove `demo` and clear `draft` after directing. Inspect a continuous five-second GPU preview with the original sound and again muted. Get approval of the moving picture before a master. Follow `SKILL.md` for the two full reviews, checkpoint, export and verification.

## Silent studies

From the original template, `python3 -B studies.py relay ~/roblox-shorts-blender/test-relay` creates a stand-alone study. In its folder run `python3 -B studio.py bake`. Use any of these names:

| Name | What to check |
|---|---|
| `word-cuts` | Five seconds of sport. Thirteen real cameras, a descending aerial, landing, pass, catch and two claps. |
| `quick-links` | Eleven Hindi word shots including seven short cuts. Follow camera direction, subject size and screen position. |
| `motion-fx` | Legacy five-camera exercise for the original effects. The remaining interaction exercises also use silent authored cuts. |
| `transfer` | Dev picks up a parcel on frame 38, lifts it clear of the stand and passes it to Tara on frame 89. |
| `seat` | Sitting, reading, standing; chair and outer clothing contact. |
| `paths` | Two independent paths around a planter and a fixed lens. |
| `traffic` | Driver grip, road, vehicle height and wheels. |
| `door` | Handle contact and door swing. |
| `greeting` | Two palms meet, followed by a jump. |
| `cups` | Two cups, two distinct objects and two wrist targets. |
| `mystery` | Hinged lid and a timed question mark. |
| `snack` | Pickup, mouth approach and chewing. |
| `relay` | Left-handed throw, eyes following a ball and a right-handed catch. |
| `applause` | Three palm contacts and three timed effect cues. |
| `journey` | One parcel across three sets, an absent owner, a handoff, a return and placement. |

Each study is an isolated test. Use only the technique that fits the new story.
