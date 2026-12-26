# Deepu Roblox

**7.2.1 · [Mistakes and prevention](skills/deepu-roblox/prevention.md)** — New voiced briefs use `camera_rhythm:"action"` with Khronos PBR Neutral. Each word retains its timing. The camera can follow a whole action and settle before contact. For older story JSON, set `camera_rhythm` explicitly; the per-word examples below describe `"word"` mode.

Run `python3 tools/check_performance.py measurements.json` from the skill directory to check measured blink, mouth and reveal samples. The public kit keeps its original Deepu D and modular NPC rigs. `template/portrait.py` provides layered eyes, gaze and mouth geometry for compatible custom face prints. It does not replace the public rigs automatically. The private cast and film assets are excluded.

Create original Roblox-style Shorts in Blender from a Hindi, Hinglish or English brief. Use **`/deepu-roblox`** in OpenCode or Claude Code to write a script, plan a scene around your own recording or prepare a preview.

![Deepu D in his teal, varsity, street, racer and royal outfits](docs/deepu-outfits.jpg)

**AST Blender Studio 7.2.1 Natural** · [Download ZIP](https://github.com/deepuyrf-blip/deepu-roblox/archive/refs/heads/main.zip) · [Releases](https://github.com/deepuyrf-blip/deepu-roblox/releases) · [Blender guide](skills/deepu-roblox/README.md) · [Model guide](skills/deepu-roblox/assets/README.md)

**7.2.1 public edition:** [Write a prompt for each action](skills/deepu-roblox/scene-prompts.md) before staging. One line can cross several locations. Try `school-route` for a three-location run or `wet-landing` for a splash timed to foot contact. This edition uses the public Deepu D rigs and NPC kit. The private Natural Cast library is separate.

Each spoken occurrence keeps a timed marker. Related words can share a camera move. The action continues across cuts, including a reach, a handoff or the flight of a ball. The [five-second Blender study](skills/deepu-roblox/assets/Word-Shots-6.4.blend) has 13 cameras and five continuous actions. Start with the [frame guide](skills/deepu-roblox/word-shots.md) for fast Hindi connectors, moving drone shots, contact checks and preview approval.

## Install

Use Python 3.10 or newer. The download includes the Blender rigs, editable scenes and mobile models. Allow about 2 GB of free space for setup.

**OpenCode**

```sh
git clone --depth 1 https://github.com/deepuyrf-blip/deepu-roblox.git
python3 deepu-roblox/install.py
```

**Claude Code** — after cloning, use this installer option instead:

```sh
python3 deepu-roblox/install.py --client claude
```

**Git nahi hai?** [ZIP download karo](https://github.com/deepuyrf-blip/deepu-roblox/archive/refs/heads/main.zip), extract karo, phir `install.py` wale folder mein terminal khol kar `python3 install.py` chalao. Claude Code ke liye `--client claude` lagao. Windows par `python3` ki jagah `py -3` use kar sakte ho.

The installer verifies the files locally. It installs `skills/deepu-roblox/` and `commands/deepu-roblox.md` under `~/.config/opencode` (or `$XDG_CONFIG_HOME/opencode`). Claude Code reads the skill directly from `~/.claude/skills/deepu-roblox/`. For a project-only installation, pass `--root /path/to/project/.opencode` or `--client claude --root /path/to/project/.claude`.

Open a chat and try:

```text
/deepu-roblox
/deepu-roblox 30 second ki school comedy ka Hindi script likh.
/deepu-roblox Deepu ki teal jacket wala 3D model dikhao.
/deepu-roblox Use my attached voice recording to plan the first five seconds.
```

The first command introduces the skill without starting a GPU or creating a project. Your own accounts, audio and render hardware stay under your control. No extra agent skills are required.

## What you get

| Feature | Included |
| --- | --- |
| [Deepu D](skills/deepu-roblox/deepu.md) | Five rotating outfits with the same face, cyan forelock and gold D pendant. Blender rigs and mobile GLBs. |
| [Supporting cast](skills/deepu-roblox/npc.md) | 10 rigged characters, 65 mix-and-match parts and 111 clothing presets. |
| [Natural lighting](skills/deepu-roblox/look.md) | Weather, eye focus, soft shadows, textured surfaces and AgX colour management. |
| [Word shots](skills/deepu-roblox/word-shots.md) | Moving aerials, low tracking angles, reactions and moving inserts. **7.2.1 public edition:** [Write a prompt for each action](skills/deepu-roblox/scene-prompts.md) before staging. One line can cross several locations. Try `school-route` for a three-location run or `wet-landing` for a splash timed to foot contact. This edition uses the public Deepu D rigs and NPC kit. The private Natural Cast library is separate.

Every spoken occurrence has its own keyed Blender camera. |
| [Motion](skills/deepu-roblox/motion-fx.md) | Speed lines, continuous trails, landing dust, focus pulls, punch zooms, camera shake, optional sparks and shockwaves. |
| [Direction](skills/deepu-roblox/direction.md) | Story planning, word timing, lip-sync checks, contact cues and prop handoffs. |

Open `skills/deepu-roblox/assets/Deepu-6.4-Phone.html` offline to browse 92 character and part references. For the new word cameras open `Word-Shots-6.4.blend`. The earlier `Studio-6.3.blend` and `Motion-6.3.blend` examples remain available in the same folder. The photos above show the models; judge the lighting and timing in a moving GPU preview.

## Blender setup

Script writing and browsing the models can start right away. For scene production, install [Blender 4.5 LTS](https://www.blender.org/download/lts/4-5/) (tested with 4.5.9), [FFmpeg and FFprobe](https://ffmpeg.org/download.html) and Pillow. Put the programs on your PATH or set `BLENDER` to your Blender executable. Use a Python virtual environment for the following commands, run from the repository root:

```sh
python3 -m pip install -r requirements.txt
python3 skills/deepu-roblox/template/studio.py doctor
python3 skills/deepu-roblox/template/studio.py catalog
```

`faster-whisper` is optional for local speech alignment. You can also supply checked timestamps. Keep project files and recordings in a working copy outside the installed skill. The [production guide](skills/deepu-roblox/README.md#start-a-project) covers the silent demo, Colab notebook export and video checks. Rendering needs your own compatible GPU runtime. Review the preview before committing to the 1080 × 1920, 30 fps master.

## Verify or update

Run these from the repository root. Add the same `--client` and `--root` options you used at installation.

```sh
python3 install.py --verify
```

For an update, download the new release and run `python3 install.py --upgrade`. The installer saves the previous copy in a `.deepu-backup-*` directory under your chosen config directory. To uninstall, remove only the skill folder and, in OpenCode, the command file listed above.

To check the package and run the offline tests with Pillow installed:

```sh
cd skills/deepu-roblox
python3 -B tools/verify_release.py
python3 -B -m unittest discover -s tests
python3 -B template/library.py --check
```

## Credits and rights

Based on the original kit by Mr omi and the AST edition by Abhijeet Tomar / Grow With AST. The software is available under the [MIT licence](LICENSE). Keep the included font, audio, model and texture notices; see [asset credits](CREDITS.md). Six terrain materials use procedural shaders. This is an independent Blender project, unaffiliated with Roblox Corporation.
