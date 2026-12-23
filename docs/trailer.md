# Render a 3D trailer

Use any of the [six templates](../templates/) with the same project you play in a terminal. The camera follows the layout of the selected template. Labels, colors, signals, log entries, numbers and photos come from its running scene.

If you have a matching silent 20-second, 60 fps master, go straight to the [15-second techno cut](trailer-techno.md). For new 3D frames on a remote GPU, use the [Colab procedure](trailer-colab.md).

## Quick start

Run these commands from the repository root on macOS or Linux. Run `make setup` once. Install [Blender 5 with Cycles](https://www.blender.org/download/) separately. Put `blender` on your PATH or install the macOS app in `/Applications/Blender.app`. For MP4 output, put [FFmpeg](https://ffmpeg.org/download.html) with the `libx264` encoder on your PATH.

```sh
make setup
make check INPUT=examples/circuit-flow/project.en.yaml
make trailer-still INPUT=examples/circuit-flow/project.en.yaml AT=10.9 SIZE=960x540 SAMPLES=8
make trailer INPUT=examples/circuit-flow/project.en.yaml
```

Open `out/trailer.png` to check the framing before rendering the movie. The last command renders 1,200 frames and writes a **20-second, 1920 × 1080, 60 fps** silent H.264 movie to `out/trailer.mp4`. Both commands wait for Blender to finish and work without a window, TTY or screen recorder. Terminal playback still works without Blender and FFmpeg.

Allow several GB of free space next to the output for the two temporary PNG sequences. Larger frames and longer edits require more disk space. The export can take an hour or more, depending on hardware. Progress lists each cut, the Cycles device and each rendered frame. Ctrl-C cancels the export. Temporary frames are cleaned up on normal exit or cancellation. Choose a new `OUTPUT` to repeat a render, as existing files are preserved.

## Change the subject or the edit

```sh
# Preview a Chinese scene in close-up.
make trailer-still INPUT=examples/phone-use/project.zh.yaml AT=10.9 OUTPUT=out/decision-model.png

# Try the complete edit at a lower resolution and sample count.
make trailer INPUT=examples/agent-workflow/project.en.yaml SIZE=960x540 FPS=24 SAMPLES=4 OUTPUT=out/draft.mp4

# Render a different project at its original 44-second duration.
make trailer INPUT=examples/circuit-flow/project.en.yaml DURATION=44 OUTPUT=out/keyboard.mp4
```

| Make variable | CLI option | Default | Meaning |
|---|---|---|---|
| `INPUT` | positional input | required | Existing project path or example ID such as `circuit-flow:zh` |
| `OUTPUT` | `-o`, `--output` | `out/trailer.mp4` or `out/trailer.png` | New file. Parent directories are created automatically. |
| `AT` for `trailer-still` | `--still` | 0 | Seconds in the **trailer**, from zero up to but excluding its duration |
| `DURATION` | `--duration` | 20 | Total seconds. Duration times FPS must give 1 to 99,999 whole frames. |
| `FPS` | `--fps` | 60 | 24, 25, 30, 48, 50, 60 or 120 |
| `SIZE` | `--size` | `1920x1080` | `960x540`, `1280x720`, `1920x1080` or `3840x2160` |
| `SAMPLES` | `--samples` | 32 | Cycles samples per pixel, 1–4096. More samples reduce noise and increase render time. |
| `DEVICE` | `--device` | `auto` | Prefer a Cycles GPU with CPU fallback. Use `gpu` to require a GPU or `cpu` to force the CPU. |

The direct CLI equivalent for one frame is `.venv/bin/python -m cinetty trailer circuit-flow --still 10.9 -o out/detail.png`. Use `--help` for the full option list.

## What the camera sees

![Silent preview of the keyboard circuit with tracked light in the faster edit](trailer.webp)

The WebP previews the [faster cut](trailer-techno.md). The silent master and stills use a deep black finish that reduces the blue cast on the board and glass while keeping gold pins, colored borders and glowing text visible. The following times refer to the **silent master**.

The edit samples the full project timeline in order, with no extra six-second terminal hold. A source event at 22 seconds in a 44-second project occurs at 10 seconds in the default trailer. Changing `DURATION` stretches both the camera moves and the project together. Frame zero shows the first instant of the project. Frame `n` samples the source at `n × source duration / frame count`.

| Default time | Camera move in the keyboard example |
|---|---|
| 0–2.70 s | Glide over the charger and its gold contacts as the power key lights up. |
| 2.70–6.50 s | Orbit out to reveal the controller and the power rails. |
| 6.50–9.60 s | Shift focus from the reset line to the level converter. |
| 9.60–12.65 s | Separate the controller display, pin carrier and socket, then close them again. |
| 12.65–15.80 s | Cut from the signal line to the keyboard LEDs. |
| 15.80–20 s | Lift to a full view of all modules, status and log. |

The other templates follow the same six beats using their own panels. Even a portrait terminal grid appears in a 16:9 film. Close-ups show details, and the last view fits the whole grid. The project’s `credit` setting also applies to the film.

## Images, fonts and troubleshooting

- For `photo-loop`, run `make setup-photo` before the first export. Preparation uses local models and caches the blurred photos, outlines and split comparison under `build/photos/`. The trailer reads those images directly. Kitty graphics support is only needed for terminal playback.
- Text uses local fonts. On macOS the renderer looks for Menlo, Hiragino Sans GB and STHeiti. On Linux install DejaVu Sans Mono and Noto Sans CJK for Chinese text. The bundled photo example’s 14 icon shapes are drawn in code. If a character has no glyph, the exporter reports the character and its Unicode value.
- If project validation fails, run `make check INPUT=path/to/project.yaml FORMAT=json` and fix the fields it names.
- If encoding is unavailable, check `ffmpeg -hide_banner -encoders` for `libx264`. A still only needs Blender. On GPU-only jobs, confirm Cycles reports the selected GPU before continuing.
- Every command refuses to overwrite existing files. A hard link publishes the finished file atomically when supported. On volumes without hard links an exclusive copy reserves the destination name. Wait for the saved-file message before reading that copy.

See [design notes](design.md) for the data flow and [third-party material](../LICENSES.md) for credits and licenses.
