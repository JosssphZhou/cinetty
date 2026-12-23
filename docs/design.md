# cinetty design

Revision 4 (cinetty 2.0). When code and this note disagree, fix the note in the same commit.

## What the repository is

cinetty renders architecture and flow animations in a user’s terminal or as 3D trailers. Each template has a fixed layout, palette and rhythm, and a set of named fields. You fill the fields with your own system and the layout stays the same.

The templates come from six pieces we made in October 2026 for our own projects: a self-improving agent harness in landscape, in portrait and with real photos, an agent workflow board, a screen-flow board, and a keyboard circuit board. Each was a one-off script. cinetty turns them into one engine and six templates, so another team can describe their own system and get the same kind of video.

The intended user is a coding agent working for a person. The agent reads the person's repository, picks a template, writes one `project.yaml`, runs the check until it passes, and plays it. `AGENTS.md` is that agent's manual; `README.md` is the person's.

## The flow

```
make templates ──▶ read template.yaml ──▶ write project.yaml ──▶ make check ──┬─▶ make play
 (purpose, preview)  (fields, limits)        (repository facts)  (field paths) └─▶ make trailer
```

`make check` exits non-zero and lists every problem with a code, the field path in `project.yaml`, the measured width, the limit and a hint. It never shortens, shrinks or rewraps text: a template that silently cut a label would produce a wrong video that looks right. The agent shortens the text and runs the check again.

## Layers

```
┌────────────────────────┐  {{field.path}}  ┌────────────────────────────┐
│ project.yaml (user)    │ ───────────────▶ │ template                   │
│ template, version,     │  values by type  │ template.yaml: fields,     │
│ name, fields, events   │                  │   limits, example, preview │
└────────────────────────┘                  │ scene.yaml: fixed layout   │
                                            └─────────────┬──────────────┘
                                                          │ resolved scene (plain data)
                                            ┌─────────────▼──────────────┐
                                            │ engine: render_frame(t)    │
                                            │ round driver  (scene.py)   │
                                            │ event boards  (board.py,   │
                                            │   workflow.py, phone.py)   │
                                            └─────────────┬──────────────┘
                                                          │ cells and Kitty images
                                            ┌─────────────▼──────────────┐
                                            │ terminal or 3D renderer    │
                                            └────────────────────────────┘
```

`render_frame(t)` depends only on the project and the time. Boards whose state builds up over time (the workflow and phone boards) replay their events frame by frame from the start, with seeded randomness, so the same `t` always gives the same frame. That makes four things possible: `make once` prints any frame, `make check` plays the whole timeline, a development script (not shipped) compares the engine with the original scripts cell by cell, and the live player can drop frames without drifting.

## Why values are passed by type

The template's scene file says `title: "{{title}}"` or `rounds: "{{rounds}}"`. When a reference is the whole string, the project's value goes in with its type: a list stays a list, a number stays a number. When a reference is part of a longer string, the value is inserted as escaped text. Project text is wrapped as literal, so braces a user types are never evaluated as bindings. Substituting YAML text instead would let a user's colon or quote change the structure of the scene, and a user's brace run code.

Scene strings may contain bindings such as `{round.task}` or `{max(round.part_scores):.2f}`, evaluated per frame with a fixed set of names and builtins. They belong to the template author; users never write them.

## Three engines under one interface

The round driver (`cinetty/scene.py`) plays the three harness templates: an intro, N rounds of the same phases, an all-lit hold, a freeze on a chosen frame and an outro that fades back to the first frame, so the video loops. Boxes, wires, packets and components are data in `scene.yaml`. This is the free layout: a template author can build a new round-based template without writing Python.

The event boards play timed events. The circuit board (`cinetty/board.py`) is also data-driven: modules, wires and labels are in `scene.yaml`, and its events are low-level verbs (`pulse`, `light`, `log`, `status`, `highlight`), so it fits any system with eight blocks and the same wiring. The workflow board (`cinetty/workflow.py`) and the phone board (`cinetty/phone.py`) are fixed layouts written in Python. Their originals were state machines with queues and gated packets; describing that as YAML would have produced a second programming language. Their scene files hold the palette, timing and the texts.

All event boards read one event format: `{t, type, …}` with `t` in seconds from the start. Times never go back, same-time events play in list order, and unknown types, keys and references are errors. Log clocks show a `clock_start` from the project plus the event time, never the system clock, so repeated playback is deterministic.

All templates share one visual language, so they read as a family: the rainbow spaced title with a white sweep, `■ name` legends, single-line boxes with a light running around the border (faster on the active box) and a flash when a packet arrives, dashed orthogonal wires, packets with an eight-step trail, thin and gradient bars, typed text, and a `key [value]` status line.

## Fields and checks

Every field in `template.yaml` has a type and limits: `max_cells` for text, exact or minimum and maximum item counts for lists, ranges with units for numbers, enums, references to other fields, and files. Fields are named by purpose (`decision.handoff`, `devices[1].name`), not by position. Our own content lives only in the example projects; templates have no defaults, so an agent that forgets a field gets an error instead of our text in its user's video.

Static limits do not catch everything: a candidate row's room depends on the widest outcome word, a log line's on the widest tag, and some text appears only at one moment. So the check also plays the timeline. The round driver collects every text that did not fit its slot, with the time and round, and maps it back to a field. The event boards compute their columns the same way the drawing code does and report the event path (`events[9].candidates[0].text`). Boards with fixed or limited counts (one to three workers, two devices, eight modules) report a count outside that range as an error.

## Terminal playback

`make play INPUT=project.yaml` checks the project, prepares any photos, and plays in the current terminal. `make preview` is an alias. The player waits until the terminal has enough cells, then centres the picture; Ctrl-C stops it. `LOOP=1` repeats an animation. `make once INPUT=project.yaml AT=12` prints a text frame.

`photo-loop` needs a terminal that supports the Kitty graphics protocol. The five text-only templates do not. Photo frames are uploaded once and then placed as needed; the terminal needs enough image storage for them. The phone template displays the board alone.

Terminal fonts come from the user's terminal settings. Chinese text needs a CJK font; Sarasa Term SC is an optional choice. Photo labels use Menlo on macOS, DejaVu Sans Mono on Linux, or Pillow's fallback. No font is shipped.

## Offline 3D export

The [trailer commands](trailer.md) share the player’s validation, scene drivers and credit placement. Each output frame samples `render_frame(t)` at an exact fraction of the source duration. Rendering time never affects the animation.

1. `cinetty/trailer/screen.py` draws the normalized cell grid and the current photo and effect layers with Pillow. A single texture per frame keeps all panels in sync.
2. `director.py` derives panel rectangles from the scene, including the occupied worker slots on a workflow board. It plans the camera, focus distance, illuminated edges, assembly motion and wire lights in scene coordinates. The exporter writes those values and the grid textures to a temporary directory.
3. `studio.py` runs inside Blender. It projects the appropriate texture region onto each physical module, builds the chassis and contacts, and renders every frame with Cycles. The scene is constructed once per export.
4. `grade.py` applies the same sRGB color grade to stills and movies. A fixed color lookup table darkens diffuse reflections on the board and glass while preserving warm contacts and saturated light. A local brightness mask protects fine lettering and traces. Each frame is processed independently so a pulse cannot change the exposure of the whole shot.
5. For a movie, the exporter streams the graded RGB frames to FFmpeg in order for H.264 encoding. A still goes directly to PNG.
6. The optional [techno cut](trailer-techno.md) checks the silent master’s color tags and presentation times. `edit.py` maps 900 output frames to distinct source frames. `optics.py` follows the original camera and wire paths. `score.py` converts the same edit clock into stereo audio. `remix.py` decodes the master sequentially and sends each finished frame to the encoder.

All three outputs use the same publication step. After a successful export, a hard link makes the finished file visible atomically. On a filesystem that cannot link, opening in exclusive mode reserves the output name before copying. An interrupted copy is removed only if its file identity still matches. The fallback preserves existing destinations but a reader may see a partial copy until the command returns.

## Photos and models

The photo template uses two CC0 street photos. `make setup-photo` downloads RT-DETR (object detection) and SAM 2.1 tiny (outlines), both Apache-2.0, into `models/` inside the repository. Regions such as number plates are blurred at render time using the rectangles in the project file. The photo files themselves are unchanged apart from removed metadata.

## Parity with the originals

A development script, kept outside this repository, loads an original script read-only (it never writes a cache next to it) and compares its cells with the engine's at every step. The harness, circuit, workflow and phone templates match their originals at 100% of cells, colors included, when fed the original texts. The portrait template was compared with an earlier revision of its original, the one whose texts were kept. Pixel appearance also depends on the terminal font, the SAM 2 implementation and the example content. Parity is a development tool, not a release gate: a template may later change its look on purpose.

## What is not included

- The document renderer, the HTML slides and the phone app screens from the same month are not terminal architecture diagrams.
- A role configuration screen from the dispatch board has the same look but shows a setup form, not a flow. It could become a still template later.
- Field-level `{zh, en}` maps: one project file per language is simpler to check and to translate.

## Commands

| Command | Does |
|---|---|
| `make setup` | creates `.venv`, installs the light packages and keeps installation caches in `.setup-cache/` |
| `make setup-photo` | adds photo dependencies and downloads both models into `models/` |
| `make templates [FORMAT=json]` | lists templates: id, kind, output, purpose, preview |
| `make check INPUT=… [FORMAT=json]` | checks fields and events and plays the timeline |
| `make play INPUT=… [LOOP=1]` | checks, prepares photos and plays in the current terminal; `make preview` is an alias |
| `make once INPUT=… AT=12` | prints one frame |
| `make trailer-still INPUT=… AT=10.9` | renders a 3D PNG at a time in the trailer |
| `make trailer INPUT=…` | renders and encodes a 3D MP4 |
