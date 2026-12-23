"""Offline, frame-locked 3D trailers for the existing cinetty templates."""
from __future__ import annotations

import errno
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile

from .. import template as T
from ..engine import build
from . import director


def arguments(parser):
    parser.add_argument("input", help="project.yaml or template id")
    parser.add_argument("-o", "--output", type=Path, help="new .mp4 file (.png for --still)")
    parser.add_argument("--duration", type=float, default=20, help="seconds for the entire edit (default 20)")
    parser.add_argument("--fps", type=int, choices=(24, 25, 30, 48, 50, 60, 120), default=60)
    parser.add_argument("--size", choices=("960x540", "1280x720", "1920x1080", "3840x2160"), default="1920x1080")
    parser.add_argument("--samples", type=int, default=32, help="Cycles samples per pixel (default 32)")
    parser.add_argument("--device", choices=("auto", "gpu", "cpu"), default="auto",
                        help="prefer a GPU, require a GPU, or use the CPU")
    parser.add_argument("--still", type=float, metavar="SECONDS", help="render one PNG at this time in the trailer")
    parser.set_defaults(fn=command)


def settings(args):
    total = args.duration * args.fps
    if not math.isfinite(total) or not 1 <= total <= 99999 or abs(total - round(total)) > 1e-7:
        raise T.TemplateError("--duration times --fps must give a whole number of frames (1 to 99999)")
    if not 1 <= args.samples <= 4096:
        raise T.TemplateError("--samples must be between 1 and 4096")
    if args.still is not None and not 0 <= args.still < args.duration:
        raise T.TemplateError("--still must be at least zero and less than --duration")
    suffix = ".mp4" if args.still is None else ".png"
    return destination(args.output or Path("out/trailer" + suffix), suffix), round(total)


def destination(path, suffix):
    output = path.absolute()
    if output.suffix.lower() != suffix:
        raise T.TemplateError(f"choose a {suffix} output file")
    if output.exists() or output.is_symlink():
        raise T.TemplateError(f"output already exists: {output}. Choose a new --output path.")
    return output


def tools(video):
    blender = shutil.which("blender")
    app = "/Applications/Blender.app/Contents/MacOS/Blender"
    if not blender and os.access(app, os.X_OK):
        blender = app
    if not blender:
        raise T.TemplateError("install Blender 5 with Cycles and put blender on PATH")
    version = subprocess.check_output([blender, "--version"], text=True)
    major = re.search(r"^Blender (\d+)\.", version, re.MULTILINE)
    if not major or int(major[1]) < 5:
        raise T.TemplateError(f"Blender 5 or later is required for compositing. Check {blender}")
    if video:
        check_encoder()
    return blender


def check_encoder(audio=False):
    if not shutil.which("ffmpeg"):
        raise T.TemplateError("install FFmpeg with libx264 and put ffmpeg on PATH")
    encoders = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    for codec in (("libx264", "aac") if audio else ("libx264",)):
        if f" {codec} " not in encoders:
            raise T.TemplateError(f"the ffmpeg on PATH needs the {codec} encoder")


def validate(project):
    _, problems = T.check_project(**project)
    if not problems:
        problems = T.check_render(**project)
    if problems:
        raise T.TemplateError("\n".join(f"{p['code']}: {p['path']}: {p['hint']}" for p in problems))
    return T.load(**project)


def prepare(spec):
    if spec.get("photo_layer"):
        from ..photos import prepare as prepare_photos
        os.environ.setdefault("HF_HUB_OFFLINE", "1")
        prepare_photos(spec["_meta"]["project"])
    scene = build(spec)
    if scene.photos and not scene.photos.meta:
        raise T.TemplateError(f"{spec['_meta']['name']}: could not load prepared photos")
    return scene


def capture(scene, args, path, count):
    from .screen import Screen
    tiles = director.panels(scene)
    width, height = map(int, args.size.split("x"))
    screen = Screen(scene, (16, 30) if width <= 960 else (32, 60))
    frames = []
    timeline = (n / count for n in range(count)) if args.still is None else [args.still / args.duration]
    for number, u in enumerate(timeline, 1):
        image, canvas = screen.render(scene.duration() * u)
        pose = director.frame(scene, canvas, tiles, u, width / height)
        if not frames or frames[-1]["shot"] != pose["shot"]:
            print(f"[{number}] {pose['shot']} at {u*args.duration:.3f}s (source {u*scene.duration():.3f}s)", flush=True)
        image.save(path / f"term{number:05d}.png", compress_level=1)
        frames.append(pose)
    spec = dict(tiles=tiles, nameplate=director.nameplate(scene),
                width=scene.cols * director.DX, height=scene.rows * director.DY,
                lens=director.LENS, frames=frames, fps=args.fps, device=args.device,
                resolution=(width, height), samples=args.samples)
    (path / "scene.json").write_text(json.dumps(spec, allow_nan=False))


def finish(path, args, count):
    from PIL import Image
    from .grade import terminal_black

    size = tuple(map(int, args.size.split("x")))

    def frame(n):
        with Image.open(path / f"plate{n:05d}.png") as plate:
            if plate.mode != "RGB" or plate.size != size:
                raise T.TemplateError(f"unexpected Blender frame format at frame {n}")
            return terminal_black(plate)

    if args.still is not None:
        from PIL.PngImagePlugin import PngInfo

        result = path / "trailer.png"
        # Retag the new PNG with Blender's sRGB rendering intent.
        still = frame(1)
        metadata = PngInfo()
        metadata.add(b"sRGB", bytes([still.info.get("srgb", 0)]))
        still.save(result, pnginfo=metadata)
        return result

    frames = (frame(n) for n in range(1, count + 1))
    return encode(path, frames, args.size, args.fps)


def encode(path, frames, size, fps, audio=None, cuts=()):
    """Stream RGB frames to one encoder. Retain the sRGB tags and square pixels."""
    # Raw RGB has no PNG headers. Declare sRGB on input and keep it through
    # the conversion to limited-range YUV with a BT.709 matrix and square pixels.
    result = path / "trailer.mp4"
    command = ["ffmpeg", "-nostdin", "-hide_banner", "-loglevel", "error", "-xerror",
               "-filter_threads", "1", "-f", "rawvideo", "-pixel_format", "rgb24", "-video_size", size,
               "-framerate", str(fps), "-color_trc", "iec61966-2-1", "-color_primaries", "bt709",
               "-i", "pipe:0"]
    if audio is not None:
        command += ["-i", str(audio), "-map", "0:v:0", "-map", "1:a:0", "-c:a", "aac", "-b:a", "320k"]
    else:
        command += ["-an"]
    matrix = "scale=in_range=full:out_color_matrix=bt709:out_range=tv"
    if cuts:
        # A second encode of an existing 4:2:0 master needs extra chroma precision.
        matrix += ":flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic"
        command += ["-force_key_frames", "expr:" + "+".join(f"eq(n,{n})" for n in cuts),
                    "-threads:v", "2", "-x264-params", "rc-lookahead=16:lookahead-threads=1"]
    command += ["-vf", matrix + ",setsar=1", "-colorspace", "bt709", "-color_trc", "iec61966-2-1",
                "-color_primaries", "bt709", "-pix_fmt", "yuv420p", "-c:v", "libx264",
                "-preset", "slow", "-crf", "12" if cuts else "16", "-movflags", "+faststart", str(result)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for frame in frames:
            encoder.stdin.write(frame.tobytes())
    if encoder.returncode:
        raise subprocess.CalledProcessError(encoder.returncode, command)
    return result


def publish(result, output):
    """Link a finished file atomically, or copy exclusively on a linkless volume."""
    try:
        os.link(result, output)
        return
    except OSError as exc:
        if exc.errno not in (errno.ENOTSUP, errno.EOPNOTSUPP, errno.EPERM, errno.EXDEV, errno.ENOSYS, errno.EMLINK):
            raise

    # 'xb' reserves the name even if another export finished after validation.
    # Readers can see this copy in progress. On failure never remove a replacement.
    with result.open("rb") as source:
        created = None
        try:
            with output.open("xb") as dest:
                created = os.fstat(dest.fileno())
                shutil.copyfileobj(source, dest)
        except BaseException:
            if created is not None:
                try:
                    if os.path.samestat(created, output.lstat()):
                        output.unlink()
                except OSError:
                    pass  # Keep the copy error if cleanup is also unavailable.
            raise


def export(args, project):
    output, count = settings(args)
    video = args.still is None
    spec = validate(project)
    blender = tools(video)
    output.parent.mkdir(parents=True, exist_ok=True)
    scene = prepare(spec)
    print(f"cinetty: {scene.spec['_meta']['template']} ({scene.duration():g}s) -> "
          f"{args.size}, {count if video else 1} frames, {args.fps} fps, {args.samples} samples", flush=True)
    with tempfile.TemporaryDirectory(prefix=".cinetty-", dir=output.parent) as tmp:
        path = Path(tmp)
        capture(scene, args, path, count)
        script = Path(__file__).with_name("studio.py")
        subprocess.run([blender, "--background", "--factory-startup", "-noaudio", "--python-exit-code", "1",
                        "--python", str(script), "--", str(path)], check=True)
        if not all((path / f"plate{n:05d}.png").is_file() for n in range(1, (count if video else 1) + 1)):
            raise T.TemplateError("Blender did not render all frames")
        result = finish(path, args, count)
        publish(result, output)
    print(f"Saved {output} ({output.stat().st_size:,} bytes)")


def command(args):
    from ..cli import _project_args
    try:
        export(args, _project_args(args.input))
    except subprocess.CalledProcessError as exc:
        raise T.TemplateError(f"{exc.cmd[0]} failed (exit {exc.returncode}), see log above") from exc
    except OSError as exc:
        raise T.TemplateError(f"trailer export failed: {exc}") from exc
    except KeyboardInterrupt:
        return 130
    return 0
