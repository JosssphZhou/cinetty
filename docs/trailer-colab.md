# Render a cinetty master on a Colab GPU

Use this route for new 3D frames when the editing machine must stay free of Blender work. If a matching 20-second black master already exists, skip Colab and [finish the cut locally](trailer-techno.md).

Use an authorized account and an interactive hosted GPU runtime. Stop at a CAPTCHA, sign-in prompt or second-factor challenge and notify the operator. Do not switch accounts, bypass checks, purchase capacity or use a local runtime to work around a limit. GPU availability and VM lifetime vary. Save the finished files before disconnecting. See the [Colab FAQ](https://research.google.com/colaboratory/faq.html).

## 1. Package only the approved project

Run these commands locally from a **committed checkout** containing the renderer and `DEVICE=gpu`. This example includes the English keyboard project. Check the file list before any upload. A Git archive contains the selected revision, so working tree edits and untracked assets are excluded.

```sh
make check INPUT=examples/circuit-flow/project.en.yaml FORMAT=json
mkdir -p out
( set -C
  git archive --format=zip --prefix=cinetty/ HEAD -- .python-version Makefile LICENSE LICENSES.md requirements.txt scripts cinetty 'templates/*/*.yaml' examples/circuit-flow/project.en.yaml > out/cinetty-colab.zip
)
unzip -Z1 out/cinetty-colab.zip
unzip -p out/cinetty-colab.zip cinetty/cinetty/trailer/__init__.py | grep 'choices=.*"gpu"'
```

If the device check prints no match, package a revision that supports GPU-only rendering before uploading.

For a different film include its exact YAML, referenced event files and approved assets at the same relative paths. Change `project` below. A new photo render also needs `requirements-photo.txt`, the referenced photos and `make setup-photo` on the GPU host. A blur rectangle in YAML does not redact the uploaded original. Use pre-redacted source files when originals must stay private. Keep credentials, unrelated repositories, caches, local settings and old films out of the archive.

## 2. Check the runtime and load the archive

In a new [Colab notebook](https://colab.research.google.com/) choose **Runtime → Change runtime type → GPU**. Check the GPU before uploading. Run each code block in its own notebook cell. Stop if a cell fails.

```python
import os, platform, subprocess, tempfile, zipfile
from pathlib import Path
from google.colab import files

assert platform.system() == "Linux" and platform.machine() == "x86_64"
subprocess.run(["nvidia-smi", "--query-gpu=name,memory.free,driver_version", "--format=csv"], check=True)
work = Path(tempfile.mkdtemp(dir="/content"))
os.chdir(work)
```

Upload only the trusted ZIP you just inspected. Work on the VM disk so temporary frame sequences stay off Drive.

```python
archive, = files.upload()
with zipfile.ZipFile(archive) as bundle:
    bundle.extractall(work)
os.chdir(work / "cinetty")
project = "examples/circuit-flow/project.en.yaml"
```

## 3. Install and check the tools in the VM

This example pins the Linux x64 build in the [Blender 5.2 release archive](https://download.blender.org/release/Blender5.2/). Check its digest before extraction. If downloads are unavailable, stop and report the missing dependency. No desktop session or Drive mount is needed.

```bash
%%bash
set -euo pipefail
apt-get update -qq
apt-get install -y -qq make curl xz-utils ffmpeg fonts-dejavu-core fonts-noto-cjk libgl1 libegl1 libxrender1 libxi6 libxkbcommon0 libxxf86vm1 libxfixes3 libxrandr2 libsm6
command -v uv >/dev/null || python -m pip install -q uv
make setup
version=5.2.3
base=https://download.blender.org/release/Blender5.2
file=blender-$version-linux-x64.tar.xz
curl -fsSLO "$base/$file"
curl -fsSLO "$base/blender-$version.sha256"
grep -F "$file" "blender-$version.sha256" | sha256sum -c -
tar -xf "$file"
```

```python
os.environ["PATH"] = str(Path.cwd() / "blender-5.2.3-linux-x64") + os.pathsep + os.environ["PATH"]
subprocess.run(["blender", "--version"], check=True)
subprocess.run(["df", "-h", "."], check=True)
subprocess.run(["make", "check", f"INPUT={project}", "FORMAT=json"], check=True)
```

## 4. Inspect a still before rendering the full film

Allow several GB for the temporary terminal textures and rendered PNGs. Use GPU-only mode for both jobs. An attached GPU alone does not establish that Cycles can render with it. Look for `Cycles: OPTIX` or `Cycles: CUDA` with the GPU name in the render log. The GPU-only setting stops if Cycles cannot select a GPU. See [Cycles GPU rendering](https://docs.blender.org/manual/en/5.0/render/cycles/gpu_rendering.html).

```python
from IPython.display import Image, display

def render(target, *options):
    subprocess.run(["make", target, f"INPUT={project}", "DEVICE=gpu", *options], check=True)

render("trailer-still", "AT=10.9", "SIZE=960x540", "SAMPLES=8", "OUTPUT=out/detail.png")
display(Image(filename="out/detail.png"))
```

Check that the lifted glass, pin carrier and socket stay separate and that every label uses the intended font. On Linux, DejaVu Sans Mono and Noto Sans CJK may differ from the fonts on a Mac. Resolve missing glyphs before continuing. This preview already uses the smallest supported size. If VRAM runs out, stop and use an authorized GPU with enough memory. Do not silently change the delivery resolution or fall back to the editing host.

```python
render("trailer", "SAMPLES=48", "SIZE=1920x1080", "FPS=60", "DURATION=20", "OUTPUT=out/master.mp4")
subprocess.run(["ffprobe", "-v", "error", "-count_frames", "-show_entries",
                "stream=width,height,avg_frame_rate,nb_read_frames,duration,color_transfer",
                "-of", "json", "out/master.mp4"], check=True)
```

Confirm 1920 × 1080, 60/1, 1,200 frames, 20 seconds and sRGB (`iec61966-2-1`). The renderer cleans temporary frames when the job exits. An interrupted full render needs a fresh run. Choose unused output names for retries.

```python
files.download("out/master.mp4")
```

Check that the download completed, then release the hosted runtime. Keep this silent master and the matching project together. For a scored version, return to [local postproduction](trailer-techno.md). Audio, optical effects and edit revisions need no further 3D work.
