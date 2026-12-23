"""Cut a silent cinetty master to the beat without starting a 3D renderer."""
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

from .. import template as T
from ..engine import build
from . import check_encoder, destination, director, edit, encode, publish, validate


def arguments(parser):
    parser.add_argument("input", help="same project.yaml or template id used for the master")
    parser.add_argument("--master", type=Path, required=True, help="silent 20-second 60 fps cinetty master")
    parser.add_argument("-o", "--output", type=Path, default=Path("out/techno.mp4"), help="new MP4 file")
    parser.set_defaults(fn=command)


def master_size(metadata):
    streams = metadata.get("streams", [])
    if len(streams) != 1 or streams[0].get("codec_type") != "video":
        raise T.TemplateError("use the original silent cinetty master with one video stream")
    video = streams[0]
    w, h = video["width"], video["height"]
    if (w, h) not in ((960, 540), (1280, 720), (1920, 1080), (3840, 2160)):
        raise T.TemplateError("use a 16:9 master at one of the cinetty trailer sizes")
    # Automatic rotation can swap the decoded row and column counts without
    # changing the number of bytes in a frame. The camera needs the original grid.
    if video.get("sample_aspect_ratio") != "1:1" or any(d.get("rotation") for d in video.get("side_data_list", [])):
        raise T.TemplateError("use the unrotated master with square pixels")
    tags = ("color_space", "color_range", "color_primaries", "color_transfer")
    if tuple(video.get(k) for k in tags) != ("bt709", "tv", "bt709", "iec61966-2-1"):
        raise T.TemplateError("expected a terminal-black master with limited-range BT.709 and sRGB transfer")
    frames = metadata.get("frames", [])
    unit = Fraction(video["time_base"]) * edit.FPS
    if len(frames) != edit.SOURCE[-1] or any(
        f.get("pts", -1) * unit != i or f.get("duration", f.get("pkt_duration", 0)) * unit != 1
        for i, f in enumerate(frames)
    ):
        raise T.TemplateError("expected the default 20-second master with 1,200 consecutive frames at 60 fps")
    return w, h


def inspect(master):
    if not master.is_file():
        raise T.TemplateError(f"cannot find master: {master}")
    if not shutil.which("ffprobe"):
        raise T.TemplateError("install FFmpeg and put ffprobe on PATH")
    fields = ("stream=codec_type,width,height,time_base,sample_aspect_ratio,color_range,color_space,"
              "color_transfer,color_primaries:stream_side_data=rotation")
    command = ["ffprobe", "-v", "error", "-threads", "1", "-read_intervals", f"%+#{edit.SOURCE[-1]+1}",
               "-show_entries", fields + ":frame=pts,duration,pkt_duration", "-of", "json", str(master.absolute())]
    return master_size(json.loads(subprocess.check_output(command)))


def composite(pipe, size, scene, frames):
    from PIL import Image
    from .optics import expose

    tiles = director.panels(scene)
    length = size[0] * size[1] * 3
    out = 0
    for source in range(edit.SOURCE[-1]):
        data = pipe.read(length)
        if len(data) != length:
            raise T.TemplateError(f"incomplete master at frame {source}")
        if source != frames[out]:
            continue
        if out in edit.CUT_FRAMES or out % edit.FPS == 0:
            print(f"[{out}/{len(frames)}] master {source}, beat {out/edit.BEAT:g}", flush=True)
        with Image.frombytes("RGB", size, data) as plate:
            yield expose(plate, scene, tiles, source, out)
        out += 1
    if out != len(frames) or pipe.read(1):
        raise T.TemplateError("master frame count changed during export")


def export(args, project):
    from . import score

    output = destination(args.output, ".mp4")
    check_encoder(audio=True)
    scene = build(validate(project))
    size = inspect(args.master)
    frames = list(edit.timeline())
    launches = edit.signals(scene, frames)
    print(f"cinetty: {len(frames)} frames, {edit.BPM} BPM, cuts {edit.CUT_FRAMES[1:-1]}, "
          f"{len(launches)} wire cues", flush=True)
    read = ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-threads", "1", "-filter_threads", "1",
            "-i", str(args.master.absolute()), "-map", "0:v:0", "-an", "-vf",
            "scale=in_color_matrix=bt709:in_range=tv:out_range=full:flags=accurate_rnd+full_chroma_int+full_chroma_inp+bicubic",
            "-fps_mode", "passthrough", "-pix_fmt", "rgb24", "-f", "rawvideo", "pipe:1"]
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".cinetty-", dir=output.parent) as tmp:
        path = Path(tmp)
        audio = path / "score.wav"
        score.write(audio, launches)
        with subprocess.Popen(read, stdout=subprocess.PIPE) as decoder:
            result = encode(path, composite(decoder.stdout, size, scene, frames), "%dx%d" % size,
                            edit.FPS, audio, edit.CUT_FRAMES[1:-1])
        if decoder.returncode:
            raise subprocess.CalledProcessError(decoder.returncode, read)
        publish(result, output)
    print(f"Saved {output} ({output.stat().st_size:,} bytes)")


def command(args):
    from ..cli import _project_args
    try:
        export(args, _project_args(args.input))
    except subprocess.CalledProcessError as exc:
        raise T.TemplateError(f"{exc.cmd[0]} failed (exit {exc.returncode}), see log above") from exc
    except OSError as exc:
        raise T.TemplateError(f"techno export failed: {exc}") from exc
    except KeyboardInterrupt:
        return 130
    return 0
