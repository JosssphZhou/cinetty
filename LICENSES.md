# Third-party material

cinetty's own code and templates are under the MIT license (see `LICENSE`). This file lists everything else the repository ships, downloads or uses at run time.

## Shipped in this repository

| File | What it is | Source | Author | License |
|---|---|---|---|---|
| `assets/photos/taxi-mexico.jpg` | Street photo used by `photo-loop` | [Wikimedia Commons: Taxi à Mexico](https://commons.wikimedia.org/wiki/File:Taxi_%C3%A0_Mexico.jpg), taken 2015-07-15 | Benoît Prieur | CC0 1.0 |
| `assets/photos/soho-crossing.jpg` | Street photo used by `photo-loop` | [Wikimedia Commons: People crossing street (Unsplash)](https://commons.wikimedia.org/wiki/File:People_crossing_street_(Unsplash).jpg), taken 2015-07-27 | Mike Petrucci (published on Unsplash, moved to Commons) | CC0 1.0 |
| `templates/*/preview/*`, `docs/hero.png`, `docs/hero.mp4`, `docs/hero.gif` | Example animation previews and stills | Produced from the example projects by the cinetty authors | cinetty contributors | MIT, like the code; frames that show the photos also fall under the photos' CC0 |
| `docs/trailer.webp` | Excerpt of the 3D keyboard demo | Rendered from `examples/circuit-flow/project.en.yaml` | cinetty contributors | MIT |

Both photos are full-resolution copies (3264 × 2448) with their metadata (EXIF) removed losslessly. Number plates are blurred at render time, not in the files: the blur regions are part of each example's `project.yaml`.

## Downloaded by `make setup-photo`

`make setup-photo` downloads both models into `models/` (never into the shared Hugging Face cache). They are not part of the repository.

| Model | Used for | Source | License |
|---|---|---|---|
| RT-DETR (`PekingU/rtdetr_r50vd`) | Object detection in photo templates | [Hugging Face](https://huggingface.co/PekingU/rtdetr_r50vd) | Apache-2.0 |
| SAM 2.1 tiny (`facebook/sam2.1-hiera-tiny`) | Outlines of the detected objects | [Hugging Face](https://huggingface.co/facebook/sam2.1-hiera-tiny) | Apache-2.0 |

## Python packages (installed by `make setup` and `make setup-photo`)

| Package | Used in | License |
|---|---|---|
| numpy | `cinetty/photos.py` and the light effects and music synthesis in `cinetty/trailer/` | BSD-3-Clause; bundled notices also apply |
| pillow | `cinetty/photos.py` and the screen textures and color grade in `cinetty/trailer/` | MIT-CMU (HPND) and bundled notices |
| opencv-python-headless | `cv2` in `cinetty/photos.py` | OpenCV: Apache-2.0; Python packaging: MIT; bundled libraries include GPL and LGPL components (below) |
| torch, torchvision | model inference in `cinetty/photos.py` and their Transformers image processors | BSD-3-Clause; bundled third-party notices also apply |
| transformers, huggingface-hub | model loading in `cinetty/photos.py`; `scripts/download_models.py` | Apache-2.0 |
| pyyaml | `cinetty/template.py` | MIT |

## OpenCV wheel and bundled media libraries

The table above gives the projects' main licenses, not a single license for the whole installed environment. OpenCV's Python packaging has an [MIT license](https://github.com/opencv/opencv-python/blob/master/LICENSE.txt); its [third-party notices](https://github.com/opencv/opencv-python/blob/master/LICENSE-3RD-PARTY.txt) cover additional libraries.

On macOS Apple silicon, the installed `opencv-python-headless==5.0.0.93` wheel was checked on 2026-10-21. Its FFmpeg libraries `libavcodec`, `libavformat` and `libavutil` report `GPL version 3 or later` through their runtime license functions. The wheel also contains libx264 and libx265, identified as GPL-3.0-or-later in the dependency audit. Other bundled components include LGPL-2.1 libraries and macOS libraries libgmp, libidn2 and libunistring listed under LGPL-3.0. This describes the inspected wheel; other platform builds may differ. Keep its `cv2/LICENSE.txt`, `cv2/LICENSE-3RD-PARTY.txt` and distribution notices when distributing that wheel.

The optional MP4 exporter invokes an external `ffmpeg` executable. The FFmpeg libraries inside the OpenCV wheel remain covered by the notices above.

Redistributing an environment or binary bundle requires checking the exact included libraries and satisfying their licenses, including notices, license copies, applicable corresponding-source requirements, and LGPL replacement or relinking requirements. See the [FFmpeg legal guidance](https://ffmpeg.org/legal.html) and the applicable [GPL](https://www.gnu.org/licenses/gpl-3.0.html) and [LGPL](https://www.gnu.org/licenses/lgpl-3.0.html) texts. The repository's own code and templates remain MIT; that does not describe every bundled dependency.

## Fonts (used, not shipped)

| Font | Where it comes from | License |
|---|---|---|
| Sarasa Term SC (optional) | Installed by the user, for example `brew install --cask font-sarasa-gothic`. Used for Chinese text when present; otherwise the terminal uses its configured CJK fallback | SIL Open Font License 1.1 |
| Menlo, Hiragino Sans GB, STHeiti | macOS fonts used for photo labels and trailer cells | System fonts used locally |
| DejaVu Sans Mono | Linux font for photo labels and trailer cells | DejaVu / Bitstream Vera font licenses |
| Noto Sans CJK | Linux fallback for wide characters | SIL Open Font License 1.1 |

## Optional 3D rendering tools

- [Blender](https://www.blender.org/about/license/) runs as a separate process (GPL-3.0-or-later). Its [Cycles renderer](https://www.cycles-renderer.org/) is Apache-2.0. The scene uses Blender’s bundled `studiolights/world/studio.exr` when present. The accompanying Blender `license.txt` credits Greg Zaal of [Poly Haven](https://polyhaven.com/) under CC0. The repository ships neither Blender nor the environment map.
- [FFmpeg](https://ffmpeg.org/legal.html) is provided by the user. The exporter requires a build with [libx264](https://www.videolan.org/developers/x264.html), which enables GPL licensing. The optional scored cut also uses ffprobe and FFmpeg’s AAC encoder. No encoder executable is distributed here.
- The original score in `cinetty/trailer/score.py` uses oscillators and seeded noise. It uses no third-party sound recordings, loops or sample packs.

## Flowith notice

The bevel, camera and Cycles setup in `cinetty/trailer/studio.py` adapt techniques from [Flowith’s hall.py](https://github.com/flowith-ai/product-launch-film/blob/main/examples/tonnari/blender/hall.py) under the [MIT license](https://github.com/flowith-ai/product-launch-film/blob/main/LICENSE). The terminal stage, its models and the camera choreography were created for cinetty.

```text
MIT License

Copyright (c) 2026 Flowith

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

```
