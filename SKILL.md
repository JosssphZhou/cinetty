---
name: cinetty
description: Turn a software architecture, agent workflow or circuit into a terminal animation or a 3D chip trailer from one project.yaml. Use for cinetty projects, six-shot Blender renders, Colab GPU exports and beat-synced edits of silent cinetty masters with an original stereo techno score. For static diagrams, screen recordings or general video editing, use another workflow.
---

# cinetty

Run every command from the directory that holds this file, the cinetty repository root. The terminal player and 3D camera use the same project. Keep the selected template’s layout and fill its named fields.

| Starting point | Next step |
|---|---|
| A repository or a description of a system | Choose a template in step 1, write the project in step 2 and validate it in step 3. |
| An existing `project.yaml` | Start at step 3. Choose terminal playback in step 4 or a still or movie in step 5. |
| A silent cinetty master and its original project | Check the project in step 3, then go straight to [the scored edit](#cut-the-master-to-the-beat). |

## Install

On macOS or Linux, use Bash, Make and Python 3.12 or newer (or uv). Run this once per checkout.

```sh
make setup
```

This creates `.venv` and installs the dependencies for the five text templates, validation of all six templates and local postproduction. Installation caches stay in this directory. If setup stops, read the last line for the missing prerequisite.

Run `make setup-photo` before playing or rendering new frames for `photo-loop`. It installs the photo dependencies and downloads two local models. The first run prepares outlines and effects, which later runs reuse. Checking a project or editing a finished master only requires the light setup.

Both setup commands need network access. If the network blocks installation, ask the user to run the same command in their terminal, then continue. Keep dependencies in this checkout and use the supplied setup commands.

## 1. Choose a template

```sh
make templates FORMAT=json
```

Match the structure of the system to the template’s `purpose`. Check the `preview`, `terminal` size and `duration`. Keep the chosen template even if some facts are missing. Step 2 covers incomplete inputs.

| Template | Use it for |
|---|---|
| `loop-landscape` | A wide view of repeated trials, scoring and selection |
| `loop-portrait` | A fast live loop above a slower learning loop |
| `photo-loop` | A vision model reading photos while a background loop improves it |
| `pipeline` | A planner, a router, one to three workers and an advisor |
| `screen-flow` | An agent reading and operating a phone or another screen |
| `circuit-flow` | Signals moving between eight modules along sixteen fixed wires |

## 2. Write project.yaml

1. Read `templates/<id>/template.yaml`. Its `notes` describe the picture. Its `fields` define the required values, types, cell limits, item counts, ranges and allowed choices.
2. Open the matching language under `example` and copy the complete project to the requested location. Keep its `template` and `template_version`, give it a `name` and replace the contents of `fields`.
3. For `pipeline`, `screen-flow` and `circuit-flow`, set `events` to a list of events or the path to a JSONL file with one event per line. Each event has a `type` and a time `t` in seconds from the start. Keep times in nondecreasing order. See the template’s `events` for the keys each type accepts.

Use the user’s repository and description as the source for labels, actions and numbers. Scores, confidences and counter changes come from fields or events. Leave unknown optional values out. An empty status value appears as `--`.

If the user supplies only a short description, build an illustrative version from the parts and actions it implies. Keep the example’s scores, confidences, counts and timings as placeholders. Identify the illustration and list the fields that still contain sample values when you deliver it.

- Write one language per project. For another language, copy the file and translate the text.
- Measure widths in terminal cells. A CJK character occupies two cells. Separate words with commas or use separate fields instead of spaced dots (` · ` or ` • `).
- Text is literal except for declared `placeholders` such as `{n}`.
- Resolve photo paths relative to `project.yaml`. Use photos the user may publish and mark faces and number plates with `blur` rectangles. If no photos are supplied, keep both sample photos in `assets/photos/` with the example’s blur rectangles and disclose that choice.
- Keep the `made with cinetty` credit unless the user asks to remove it. In that case, set `credit: false` at the top level.

## 3. Validate the project

```sh
make check INPUT="path/to/project.yaml" FORMAT=json
```

The checker validates fields and events, then plays the timeline to catch text that overflows only at certain times. Follow each problem’s `path` and `hint`. Use `over` to see how many cells to cut and `time` or `round` to locate an overflow. Shorten the wording in the project. Keep words intact and leave the template limits unchanged.

Continue when the command exits with code 0, `ok` is true and `problems` is empty.

## 4. Play in a terminal

```sh
make play INPUT="path/to/project.yaml"
```

Use an interactive terminal at least as large as the template’s `terminal` size. Enlarge the window or reduce the font size if needed. Playback holds the last frame for six seconds. Press Ctrl-C to stop or add `LOOP=1` to repeat.

- `photo-loop` needs Kitty graphics support, available in Ghostty, Kitty and WezTerm. The other five templates use text cells only. `screen-flow` shows the board alone.
- Without an interactive terminal, inspect a text frame with `make once INPUT="path/to/project.yaml" AT=12` and give the user the playback command to run in their terminal.
- Use a screen recorder only for a recording of the terminal window itself. For a 3D film, use step 5.

## 5. Make a 3D chip trailer

Choose the requested deliverable before rendering. A PNG needs one frame. The silent master uses six shots. The 15-second version adds a faster edit, tracked light and music to that master. Preserve the original project and master. Choose an unused `OUTPUT` path for each export.

### Render new frames

Use an authorized host with Blender 5 and Cycles. For a movie, add FFmpeg with libx264 and allow several GB of temporary disk space. See the [renderer guide](docs/trailer.md) for camera timing, fonts, sizes and device options.

**Colab GPU.** When rendering off the editing machine, follow the [Colab instructions](docs/trailer-colab.md) for both the still and the master. Inspect the archive before upload. Include only the approved renderer, project, events and assets. Blur settings affect rendered pixels, so redact private originals before upload. Stop at sign-in, CAPTCHA or second-factor prompts and notify the operator. Confirm the Cycles log names an OPTIX or CUDA device. Download and verify the master before releasing the runtime.

**Preview.** On a GPU render host, inspect the lifted chip at 10.9 seconds. For a still-only request, use the requested time and quality instead.

```sh
make trailer-still INPUT="path/to/project.yaml" DEVICE=gpu AT=10.9 SIZE=960x540 SAMPLES=8 OUTPUT=out/detail.png
```

Check the lettering, reflections, gold leads and clearance around the raised glass. The renderer applies the terminal-black grade once, bringing dark glass down to pure black while protecting fine strokes, gold and saturated signals. Check the full board at 19.9 seconds if labels are crowded.

**Silent master.** After approving the preview, render all six shots. The camera moves from ignition through an orbit, a focus pull, assembly and response to a full-board view.

```sh
make trailer INPUT="path/to/project.yaml" DEVICE=gpu SIZE=1920x1080 DURATION=20 FPS=60 SAMPLES=48 OUTPUT=out/master.mp4
```

Confirm 1,200 consecutive frames at 60 fps and a readable final view. Stop here for a silent delivery. Keep the project, event files, template and camera revision with the master.

### Cut the master to the beat

Use the exact project and camera revision that produced the master. A layout change can move the light off the chip even when all stream checks pass. For new labels, geometry or framing, render a new master.

Use the untrimmed 20-second master with one silent video stream, zero-based timestamps, square pixels, no rotation, limited-range BT.709 and sRGB transfer. The command checks these properties with ffprobe. Run it locally with FFmpeg supporting libx264, AAC and `-fps_mode`. This step needs no Blender, GPU or model downloads.

```sh
make trailer-techno INPUT="path/to/project.yaml" MASTER=out/master.mp4 OUTPUT=out/techno.mp4
```

The [production guide](docs/trailer-techno.md) explains the three passes to check.

- **Contrast and light.** The high-contrast pass removes haze from broad reflections and adds a tight glow to bright strokes. Ice-blue and violet pulses follow glass edges, exposed contacts and active wires at the original camera position. The edge sweeps fade before the last beat.
- **Timing.** Speed ramps shift between 2× and 1×, selecting whole source frames to keep type sharp. The five cuts land on kicks at output frames 100, 250, 400, 550 and 700, counting from zero. The final view settles at native speed.
- **Sound.** Oscillators and seeded noise synthesize an original 144 BPM Berlin underground techno score in stereo. The kick and ducked bass stay centered. Metallic hats and synth chords spread across the stereo field. Wire launches trigger short ticks. Each beat spans 25 frames and 20,000 samples per channel at 48 kHz.

### Verify the export

Run the [decode, matched-frame and audio checks](docs/trailer-techno.md#check-the-export). Confirm 900 frames at 60 fps, 15 seconds of 48 kHz stereo AAC, five on-beat cuts and at least 1 dB of true-peak headroom. Compare the lifted chip and final board against the corresponding master frames. Look for clear text, separate pin tips and light that stays on the moving surfaces.

Report the project and output paths, settings, checks performed and anything left unverified. Share or publish only as requested.

## Common problems

| Code | What to do |
|---|---|
| `too_long`, `too_long_on_screen` | Follow the hint: shorten the text at the path by the number of cells it names. When the hint names several fields, the total of the cuts must reach that number. |
| `too_many`, `too_few` | The template takes a fixed or limited number of items at that path. |
| `missing`, `empty`, `unknown_field` | Use exactly the fields in `template.yaml`; every required field needs a value. |
| `unknown_ref` | Use one of the names the hint lists; references must name an item that exists. |
| `out_of_range` | Use a value inside the range in the hint, or add the items it asks for. |
| `count_mismatch` | A count disagrees with the numbers it counts, for example `fallbacks` against `confidences` and the gate. Write the number the hint gives, or change the numbers or the gate. |
| `wrong_type` | Quote text that YAML would read as a number, a date or a mapping, for example `'roles: admin'`. |
| `time_goes_back`, `bad_time` | Event times are seconds from the start and never decrease. |
| `unknown_event` | Use the event types listed under `events` in `template.yaml`. |
| `spaced_dot` | Replace the spaced dot with a colon or a comma, or move the second part into another field. |
| `unsure_width` | Replace the symbol the hint names with another one, for example a symbol from the template's example. Terminals disagree on its width. |
| `no_split` | Write the text as `<before> → <after>`, for example `v1 → v3`. The comparison's divider runs through the arrow. |
| `cannot_draw` | Two fields disagree, for example a count larger than its list. Fix the round named in the path. |

## Changing a layout

Layouts live in `templates/<id>/scene.yaml` and are drawn by the engine in `cinetty/`. Edit them only when the user asks for a different layout; `docs/scene-reference.md` describes the format. Content never needs a layout change.
