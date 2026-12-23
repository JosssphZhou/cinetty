<p align="center">
  <b>English</b> | <a href="README.zh-CN.md">Simplified Chinese</a> | <a href="README.ja.md">Japanese</a>
</p>

<p align="center">
  <img src="docs/logo.png" alt="cinetty" width="476"><br>
  <b>cinetty 2.0 turns one YAML file into a terminal animation or a 3D trailer.</b>
</p>

<p align="center">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue.svg" alt="License: MIT"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-3.12+-blue.svg" alt="Python 3.12+"></a>
  <a href="https://github.com/JosssphZhou/cinetty"><img src="https://img.shields.io/badge/terminal-Kitty%20%7C%20ANSI-orange.svg" alt="Terminal Kitty / ANSI"></a>
  <a href="https://x.com/openmys"><img src="https://img.shields.io/badge/author-@openmys-black.svg" alt="X @openmys"></a>
</p>

<p align="center">
  <a href="docs/trailer.md"><img src="docs/trailer.webp" width="100%" alt="The keyboard circuit running on a 3D board, from a close-up of its pins to the full terminal"></a>
</p>

<p align="center">
  Play any of the six templates in your terminal or use the same project to render a 1080p movie at 60 fps.
</p>

<p align="center">
  <a href="#templates-gallery">Templates Gallery</a> |
  <a href="#how-it-works">How It Works</a> |
  <a href="#requirements">Requirements</a> |
  <a href="#quick-start">Quick Start</a> |
  <a href="#render-a-3d-trailer">3D Trailer</a> |
  <a href="#use-it-as-a-skill">Use as a Skill</a> |
  <a href="#make-your-own">Make Your Own</a> |
  <a href="#license">License</a>
</p>

---

## Templates Gallery

<p align="center">
  <a href="templates/loop-landscape/"><img src="templates/loop-landscape/preview/clip.gif" width="720" alt="loop-landscape"></a><br>
  <a href="templates/loop-landscape/"><code>loop-landscape</code></a>
</p>

<p align="center">
  <a href="templates/circuit-flow/"><img src="templates/circuit-flow/preview/clip.gif" width="720" alt="circuit-flow"></a><br>
  <a href="templates/circuit-flow/"><code>circuit-flow</code></a>
</p>

<p align="center">
  <a href="templates/screen-flow/"><img src="templates/screen-flow/preview/clip.gif" width="720" alt="screen-flow"></a><br>
  <a href="templates/screen-flow/"><code>screen-flow</code></a>
</p>

<p align="center">
  <a href="templates/loop-portrait/"><img src="templates/loop-portrait/preview/clip.gif" width="360" alt="loop-portrait"></a><br>
  <a href="templates/loop-portrait/"><code>loop-portrait</code></a>
</p>

<p align="center">
  <a href="templates/photo-loop/"><img src="templates/photo-loop/preview/clip.gif" width="360" alt="photo-loop"></a><br>
  <a href="templates/photo-loop/"><code>photo-loop</code></a>
</p>

<p align="center">
  <a href="templates/pipeline/"><img src="templates/pipeline/preview/clip.gif" width="360" alt="pipeline"></a><br>
  <a href="templates/pipeline/"><code>pipeline</code></a>
</p>

Select a preview to see the template’s layout and fields. Each `template.yaml` points to a complete [example project](examples/).

[Watch the 10-second terminal demo](docs/hero.mp4)

---

## How It Works

The terminal player and 3D renderer read the same project file and follow the same events.

- **Templates** define the layout, colors and motion. Supply the components, values and events in your project file.
- **Terminal playback** draws text and wires directly in terminal cells. The photo template uses the Kitty graphics protocol to display images.
- **3D trailers** turn each panel into a physical module. The camera follows a signal and shifts focus to a chip as it lifts from its socket, then pulls back to reveal the board.
- **Coding agents** can read your repository, choose a template, write the YAML and run `make check` until the content fits. [AGENTS.md](AGENTS.md) walks through playback and export.

---

## Requirements

- **Operating System**: macOS or Linux, with Bash and Make.
- **Terminal playback** works in any standard terminal for text templates. Playing `photo-loop` requires Kitty graphics support, available in Ghostty, Kitty and WezTerm.
- **3D export** runs without a terminal window. Install Blender 5 with Cycles for rendering and FFmpeg with libx264 for MP4 output. On Linux use DejaVu Sans Mono and Noto Sans CJK for Chinese.
- **Runtime**: Python 3.12 or newer, or [uv](https://docs.astral.sh/uv/).
- **Disk Space**:
  - Text templates: `make setup` installs only the three lightweight packages needed for text rendering (about 73 MB, completed in seconds).
  - Photo template: `make setup-photo` adds PyTorch and two vision models (about 2 GB).
- **Optional Font (for Chinese text)**: Sarasa Term SC (`brew install --cask font-sarasa-gothic`) for optimal CJK terminal cell alignment. Without it, macOS falls back to default system CJK fonts.

---

## Quick Start

```sh
# Clone the repository and navigate into it
git clone https://github.com/JosssphZhou/cinetty.git cinetty && cd cinetty

# Fast setup: install text-template dependencies into .venv (about 73 MB)
make setup

# Play an example animation
make play INPUT=examples/circuit-flow/project.en.yaml
```

For the photo template (`photo-loop`), download the vision models first:

```sh
# Add PyTorch and vision models (about 2 GB)
make setup-photo

# Prepare the photos and play the photo example
make play INPUT=examples/harness-photo/project.en.yaml
```

<p align="center">
  <a href="docs/hero.mp4"><img src="docs/hero.gif" width="100%" alt="cinetty running in a terminal"></a>
</p>

### Controls & Tips

- **Stop Playback**: Press `Ctrl-C` at any time.
- **Looping**: Pass `LOOP=1` to repeat playback continuously (`make play INPUT=... LOOP=1`).
- **Preview Alias**: `make preview` is an alias for `make play`.
- **Terminal Sizing**: If the player warns about insufficient terminal cells, maximize your terminal window or decrease font size (`Cmd -`).
- **Screen Recording**: Record your terminal window directly using your preferred recording tool to generate video clips or GIFs.

---

## Render a 3D Trailer

Already have a silent cinetty master and its matching project? Skip to [the 15-second edit](#add-light-and-music).

For new footage, run `make setup` and install Blender 5 with Cycles and FFmpeg with libx264. You can also [render on a Colab GPU](docs/trailer-colab.md). Start with a still of the keyboard controller lifting out of its socket.

```sh
make trailer-still INPUT=examples/circuit-flow/project.en.yaml AT=10.9 SIZE=960x540 SAMPLES=8
```

Open `out/trailer.png` and check the lettering and gold contacts. When the framing looks right, render all six shots.

```sh
make trailer INPUT=examples/circuit-flow/project.en.yaml
```

The default export is a silent 20-second master at 1080p and 60 fps, saved to `out/trailer.mp4`. Blender renders without opening a window and needs several GB of temporary space. Choose a new `OUTPUT` path for each export. See the [renderer guide](docs/trailer.md) for timing, quality and hardware options.

### Add light and music

Use the original 20-second, 60 fps master with the exact project that produced it. The [15-second edit](docs/trailer-techno.md) sharpens the lettering, sends ice-blue and violet pulses along the circuit and cuts to an original 144 BPM stereo techno score. Run `make setup` once on the editing machine. You’ll need ffprobe and an FFmpeg build with libx264 and AAC. This step runs locally without Blender or a GPU.

```sh
make trailer-techno INPUT=examples/circuit-flow/project.en.yaml MASTER=out/trailer.mp4 OUTPUT=out/techno.mp4
```

---

## Use It as a Skill

Clone this repository into your tool’s skills directory and run `make setup` in the clone. Claude Code and OpenAI Codex can then use [SKILL.md](SKILL.md) to create a terminal animation, render a 3D trailer or edit an existing master. Other agents can follow the same instructions in [AGENTS.md](AGENTS.md).

| Environment | All Projects (Global) | Single Project Only |
|---|---|---|
| Claude Code | `~/.claude/skills/cinetty` | `.claude/skills/cinetty` in project root |
| Codex | `~/.agents/skills/cinetty` | `.agents/skills/cinetty` in project root |

```sh
git clone https://github.com/JosssphZhou/cinetty.git ~/.claude/skills/cinetty && make -C ~/.claude/skills/cinetty setup
```

> Directory structures verified on 2026-10-21 against [Claude Code skills](https://code.claude.com/docs/en/skills) and [Codex skills](https://developers.openai.com/codex/skills).

---

## Templates

Run the following command to view the catalog of all available templates:

```sh
make templates
```

| Template | Concept | Terminal Grid | Duration |
|---|---|---|---|
| [`loop-landscape`](templates/loop-landscape/) | An agent harness that improves itself over three rounds, scored by a decision core | 120 × 40 cells | ~35 s |
| [`loop-portrait`](templates/loop-portrait/) | A fast live decision loop on top, a slow learning loop below that improves it | 66 × 48 cells | ~37 s |
| [`photo-loop`](templates/photo-loop/) | A vision model reads real photos with live box effects while a background loop improves it | 66 × 48 cells (Kitty images) | ~36 s (28 s with two rounds) |
| [`pipeline`](templates/pipeline/) | A main agent plans, a router dispatches to one to three workers, an advisor steps in at three moments | 90 × 46 cells | 15 s per cycle |
| [`screen-flow`](templates/screen-flow/) | An agent operates a phone: OCR, a decision model, a pixel-only fallback, and two devices | 94 × 37 cells | 26 s |
| [`circuit-flow`](templates/circuit-flow/) | Eight modules light up as signals run along the wires between them | 120 × 40 cells | 44 s |

Each template directory contains:
- `template.yaml`: Field schema, definitions, types, and cell budget limits.
- `scene.yaml`: Layout definitions, coordinate bounds, and color slots.
- `preview/`: A still frame (`still.png`) and demo animation clip (`clip.gif` / `clip.mp4`).

Every template includes at least one complete example under `examples/`. See `examples/web-service/` for an adaptation of the circuit template to web microservices.

---

## Make Your Own

### 1. Pick a template
Run `make templates` and read `template.yaml` in your chosen template directory.

### 2. Create your project file
Copy an example project and replace the content with your own system definition:

```yaml
template: circuit-flow
template_version: 1
name: my-service
credit: false   # Optional: set to false to omit the "made with cinetty" footer
fields:
  title: MY SERVICE
  # ...
events:
  - {t: 3.0, type: light, box: A, until: 7.0}
  # ...
```

### 3. Check layout constraints
Validate that your text fits the allocated terminal cell budgets:

```sh
make check INPUT=my-service.yaml
```

Every issue identifies the exact field path and cell overflow:

```text
too_long: fields.modules.B.name (38 > 34): shorten to at most 34 cells (a CJK character counts as 2)
```

Widths are measured in terminal cells (a Chinese / CJK character counts as two cells). The checker never auto-truncates text for you.

### 4. Play it
Run the player in your terminal:

```sh
make play INPUT=my-service.yaml
```

Note that `screen-flow` renders the terminal board alone.

### Additional Guides
- **Localization**: One project file holds one language. To create a second language version, copy the YAML file and translate its string values.
- **Custom Layouts**: To customize visual layouts rather than content, see [docs/scene-reference.md](docs/scene-reference.md).
- **Architecture & Engine**: See [docs/design.md](docs/design.md) for how the engine components fit together.

---

## Author

Created by Joseph Zhou ([@openmys](https://x.com/openmys)).

Feedback, issue reports, and template contributions are welcome!

---

## License

- **Code and Templates**: MIT License (see [LICENSE](LICENSE)).
- **Sample Photos**: CC0 (Public Domain).
- **Pre-trained Models**: Apache-2.0 License.
- **Third-Party Assets**: Complete list of third-party assets and sources in [LICENSES.md](LICENSES.md).
