# Finish a terminal animation as a chip trailer

Start with the same project that drives the terminal. Follow the [skill](../SKILL.md) for a new project, or reuse an approved master when changing only timing, light or sound.

## Choose the source

- **Have a silent master?** Keep the original file. Pair it with the exact project, event files, template and camera revision that made it. The edit reads their geometry and event times. A different project can have valid metadata and still put a glint on the wrong chip.
- **Need new geometry, content, focus or camera positions?** Check the YAML, then render the six-shot master with [Blender and Cycles](trailer.md) on an authorized render host. For remote work use [Colab GPU](trailer-colab.md). Keep the default 20-second, 60 fps clock for this cut. A still at 10.9 seconds tests the moving glass and contacts. A second still at 19.9 seconds tests every label.
- **Only need the terminal or a silent movie?** Stop after the corresponding step. The music and light pass is optional.

Run from the repository root. The example assumes `out/master.mp4` came from the keyboard project. Run `make setup` once for NumPy and Pillow. Install FFmpeg with libx264, AAC, `-fps_mode` and ffprobe on the editing host.

```sh
make check INPUT=examples/circuit-flow/project.en.yaml FORMAT=json
make trailer-techno INPUT=examples/circuit-flow/project.en.yaml MASTER=out/master.mp4 OUTPUT=out/techno.mp4
```

The command writes a new 15-second MP4 at the master’s resolution. After setup it runs locally without Blender, a window, a GPU, network calls or sample downloads. Use the same command with the matching YAML for any of the six templates. It reads the existing photo pixels from the video. It does not prepare photos again.

The master must have one silent video stream, 1,200 frames starting at zero, square pixels, no rotation, sRGB transfer, BT.709 primaries and matrix, limited range, and one of the four [supported sizes](trailer.md#change-the-subject-or-the-edit). A cropped, retimed, regraded or previously scored copy cannot stand in for the master. The exporter checks stream properties and timestamps. Confirm the project and framing visually.

## Build black glass with readable type

The [stage](../cinetty/trailer/studio.py) projects a shared terminal texture onto the real board and moving panels. At 1080p use 32 × 60 texture pixels per cell. Keep the 52 mm lens, horizontal 36 mm sensor and nine aperture blades. The glass rises by up to 24 mm. Its contact carrier travels 44% of that distance while the socket stays fixed.

| Surface | Linear RGB | Metallic | Roughness | Detail |
|---|---|---:|---:|---|
| Glass | .004, .009, .018 | .05 | .32 | Specular IOR level .018, emission 2.3 |
| PCB solder mask | .004, .009, .016 | .14 | .37 | Specular IOR level .08 |
| Gold pads and leads | .78, .40, .13 | .97 | .21 | 3 mm lead pitch |
| Titanium shield | .29, .34, .41 | .94 | .23 | Beveled rim catches the moving strip |
| Graphite | .031, .043, .062 | .78 | .28 | Separate the package from the board |

Use AgX with Medium High Contrast, world strength .23, a cool 3.6 W key, a warm 2 W strip and a 1.4 W traveling rim. The other two strips supply 1.25 and 5 W. Board lettering emits at 2.6, light guides at 6.0, and active signal lights peak at .065 W. The initial fog glow uses threshold .9, size .37 and strength .67. Keep the physical highlights for the finishing pass.

1. **Grade the master.** [grade.py](../cinetty/trailer/grade.py) uses a fixed 33³ sRGB lookup table. The black curve combines 11% smoothstep over levels 6–38 and 89% over 30–168. Warm contacts and saturated signals have separate protection. A positive local contrast mask uses a box radius of width / 240. Avoid applying this pass twice.
2. **Separate type from reflections.** [optics.py](../cinetty/trailer/optics.py) separates strokes from broad fill by subtracting the local average at radius width / 180. The stroke mask rises over levels 3–40. For 8-bit brightness `Y` the stroke gain is `1.94 − 0.98 × Y / 255`. Broad reflections use gain .37–.99 over 75–209. Keep the black point fixed. Sharpen at radius width / 1920, 39%, threshold 4, easing away between 128 and 210 to keep white letters and pin tips distinct.
3. **Light the letters.** Add a tight halo only around bright strokes with a box radius of width / 600 and RGB weights .04, .06, .11. Use ice blue (.16, .60, 1) and violet (.54, .26, 1) for traveling light. Shift mint highlights toward blue while preserving warm metal, pink and amber. Do not lift the whole screen to make letters brighter.
4. **Track in 3D.** Project in the original camera pose at the retained source frame. Match both glass edges, active wire paths including turns and reverse travel, the moving carrier and fixed pads. Occlude wire light behind glass and carriers. Keep the brightest glints away from labels. Fade decorative sweeps before the final reading beat. The two edge lights take two beats to travel and the outer rails take four. Panels without wire events keep their edge movement.

## Cut and score on one clock

[edit.py](../cinetty/trailer/edit.py) reads source frames in order. At 144 BPM, a quarter note is exactly 25 frames or 20,000 stereo sample pairs at 48 kHz. Frame `n` starts at sample `800 × n`. Count from zero. The opening bar leads into four six-beat moves and an eight-beat pullback.

| Shot | Master frames | Output frames | First beat | First audio sample |
|---|---:|---:|---:|---:|
| Ignition | 0–161 | 0–99 | 0 | 0 |
| Orbit | 162–389 | 100–249 | 4 | 80,000 |
| Focus pull | 390–575 | 250–399 | 10 | 200,000 |
| Assembly | 576–758 | 400–549 | 16 | 320,000 |
| Response | 759–947 | 550–699 | 22 | 440,000 |
| Overview | 948–1199 | 700–899 | 28 | 560,000 |

Preserve both frames on either side of each hard cut. The speed ramps spend 42, 29, 20, 26, 15 and 52 extra source frames on entry, respectively. The rest go on exit. A quadratic easing window with up to eight frames on each side joins 2× and 1× travel. Keep native frames to avoid double lettering. The final view settles at native speed. Recompute the camera, lift and pulse position at the **source** time. Place audio and rim accents at the **output** time.

[score.py](../cinetty/trailer/score.py) synthesizes the Berlin underground techno cue from oscillators and seeded noise. It uses no recordings, loops or sampled songs. Keep the F♯1 kick and ducked bass in the center. Swing the quiet sixteenths only. Spread the metallic hats, detuned synth, minor stabs and damped reflections across the stereo field. Pull back before beat 16 and open up on beat 28. Trigger one metallic tick at the first selected frame of each active wire launch. Group simultaneous launches and skip events that never reach the cut. The keyboard example has 23 distinct launch frames.

Encode H.264 with YUV 4:2:0, CRF 12, square pixels and the original color tags. Force keyframes on each cut. The original stereo mix lasts 720,000 sample pairs, with a 100 ms final fade and a peak ceiling of .745 before AAC encoding at a target of 320 kb/s.

## Check the export

```sh
ffprobe -v error -count_frames -show_entries stream=codec_name,width,height,avg_frame_rate,nb_read_frames,start_time,duration,color_transfer,color_space,sample_rate,channels -of json out/techno.mp4
ffmpeg -nostdin -v error -xerror -i out/techno.mp4 -map 0:v -map 0:a -f null -
ffmpeg -nostdin -i out/techno.mp4 -map 0:a -af ebur128=peak=true -f null -
ffmpeg -nostdin -n -v error -i out/techno.mp4 -vf "select='eq(n,0)+eq(n,346)+eq(n,453)+eq(n,899)'" -fps_mode passthrough out/check-%02d.png
```

- Check 900 frames at 60 fps, two audio channels at 48 kHz and both streams from 0 to 15 seconds. Listen for a clean kick at each cut, intact low end in mono and no clipped transients. Check true peak on the decoded AAC. Leave at least 1 dB of headroom.
- Compare output frames 0, 346, 453 and 899 to master frames 0, 506, 655 and 1199. In the keyboard example, check the dim charger labels, level converter, visible rows of gold pins and final eight panels. Look for sharp thin strokes, near-black blank glass and a clean separation of pin tips, substrate and pads.
- If moving highlights drift, first check that the project, layout, timing and camera match. If halos obscure text, reduce local emission or glint strength before changing exposure. If the cut drifts from the kick, check frame timestamps and the sample clock before changing the score.
