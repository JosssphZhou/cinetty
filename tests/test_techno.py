"""The second cut runs on an existing master. No DCC, audio assets or network."""
import io
from pathlib import Path
import runpy
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
import wave

import numpy as np
from PIL import Image

from helpers import ROOT, run
from cinetty import template as T
from cinetty.engine import build
from cinetty.trailer import director, edit, optics, remix, score


def master():
    return dict(streams=[dict(codec_type="video", width=1920, height=1080, sample_aspect_ratio="1:1", time_base="1/15360",
                              color_space="bt709", color_range="tv", color_primaries="bt709",
                              color_transfer="iec61966-2-1")],
                frames=[dict(pts=i*256, duration=256) for i in range(1200)])


class Techno(unittest.TestCase):
    def test_retime_preserves_both_sides_of_every_cut(self):
        take = list(edit.timeline())
        self.assertEqual((len(take), take[0], take[-1]), (900, 0, 1199))
        self.assertEqual(edit.CUT_FRAMES, (0, 100, 250, 400, 550, 700, 900))
        self.assertEqual({j-i for i, j in zip(take, take[1:])}, {1, 2})
        for cut, src in zip(edit.CUT_FRAMES[1:-1], (162, 390, 576, 759, 948)):
            self.assertEqual(take[cut-1:cut+1], [src-1, src])
            self.assertEqual(cut * score.RATE // edit.FPS % score.QUARTER, 0)
        self.assertEqual(take[-60:], list(range(1140, 1200)))

    def test_simultaneous_launches_share_a_hit_and_skipped_ones_are_silent(self):
        pulses = [("a", 1, 3, 1, None), ("b", 1, 3, -1, None), ("c", 3, .5, 1, None)]
        scene = SimpleNamespace(wires={}, pulses=pulses, duration=lambda: 1200)
        self.assertEqual(edit.signals(scene, [0, 2, 4]), [1])
        scene = build(T.load(template="circuit-flow"))
        cues = edit.signals(scene, list(edit.timeline()))
        self.assertEqual(len(cues), 23)
        self.assertEqual([n for n in cues if 400 <= n < 490], [428, 450, 475])

    def test_score_is_stereo_with_headroom_and_on_grid(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = str(Path(tmp) / "score.wav")
            score.write(name, [51, 123])
            with wave.open(name) as wav:
                self.assertEqual(wav.getparams()[:4], (2, 2, 48000, 720000))
                pcm = np.frombuffer(wav.readframes(720000), "<i2").reshape(-1, 2) / 32768
        self.assertLess(np.abs(pcm).max(), .8)
        self.assertGreater(np.std(pcm[:, 0] - pcm[:, 1]), .02)
        self.assertTrue((pcm[-1] == 0).all())
        for cut in edit.CUT_FRAMES[:-1]:
            at = cut * 800
            self.assertGreater(np.std(pcm[at:at+2400]), .2)

    def test_strokes_get_brighter_while_diffuse_light_recedes(self):
        plate = Image.new("RGB", (960, 540), (33, 44, 57))
        plate.paste((83, 103, 119), (258, 100, 260, 200))
        plate.paste((96, 65, 36), (0, 220, 960, 280))
        plate.paste((79, 209, 139), (10, 355, 12, 465))
        plate.paste((238, 242, 244), (41, 355, 43, 465))
        clean = optics.clarity(plate)
        self.assertLess(clean.getpixel((40, 50))[1], 24)
        self.assertGreater(clean.getpixel((258, 142))[1], 145)
        r, g, b = clean.getpixel((40, 250))
        self.assertTrue(r > g > b and r > 90)
        r, g, b = clean.getpixel((10, 360))
        self.assertGreater(b, g)
        self.assertLess(max(clean.getpixel((41, 360))), 255)

    def test_projected_glints_follow_the_lift_and_settle(self):
        scene = build(T.load(template="circuit-flow"))
        tiles = director.panels(scene)
        pose = director.camera(scene, tiles, 655/1200, 16/9)
        project = optics.projection(pose, (1920, 1080))
        x, y = project(*pose["aim"])
        self.assertAlmostEqual(x, 960)
        self.assertAlmostEqual(y, 540)
        tile = tiles[pose["hero"]]
        x, y = tile["center"]
        self.assertLess(project(x, y, tile["top"]+pose["lift"])[1], project(x, y, tile["top"])[1])
        dark = Image.new("RGB", (480, 270))
        self.assertIsNotNone(optics.expose(dark, scene, tiles, 655, 453).getbbox())
        self.assertIsNone(optics.expose(dark, scene, tiles, 1199, 899).getbbox())

    def test_postproduction_covers_every_template_without_rendering_photos(self):
        take = list(edit.timeline())
        for template, _ in T.list_templates():
            with self.subTest(template=template):
                scene = build(T.load(template=template))
                tiles = director.panels(scene)
                launches = edit.signals(scene, take)
                self.assertTrue(all(0 <= x < 900 for x in launches))
                for n in (123, 453, 766):
                    plate = Image.new("RGB", (320, 180))
                    image = optics.expose(plate, scene, tiles, take[n], n)
                    self.assertEqual(image.size, plate.size)

    def test_master_must_match_the_edit_clock_and_transfer_curve(self):
        self.assertEqual(remix.master_size(master()), (1920, 1080))
        for change in (lambda m: m["streams"].append({"codec_type": "audio"}),
                       lambda m: m["streams"][0].update(height=720),
                       lambda m: m["streams"][0].update(color_transfer="bt709"),
                       lambda m: m["frames"].pop(), lambda m: m["frames"][425].update(pts=0)):
            data = master()
            change(data)
            with self.assertRaises(T.TemplateError):
                remix.master_size(data)

    def test_master_must_preserve_the_camera_grid(self):
        for change in (dict(side_data_list=[{"rotation": 90}]), dict(sample_aspect_ratio="4:3")):
            data = master()
            data["streams"][0].update(change)
            with self.subTest(change=change), self.assertRaisesRegex(T.TemplateError, "square pixels"):
                remix.master_size(data)

    def test_short_decode_and_existing_target_are_rejected(self):
        scene = build(T.load(template="circuit-flow"))
        with self.assertRaisesRegex(T.TemplateError, "incomplete master"):
            next(remix.composite(io.BytesIO(), (1920, 1080), scene, list(edit.timeline())))
        with tempfile.TemporaryDirectory() as tmp:
            src = Path(tmp) / "old master.mp4"
            src.write_bytes(b"master")
            result = run("trailer-techno", "circuit-flow", "--master", src, "-o", src)
            self.assertEqual(result.returncode, 2)
            self.assertIn("already exists", result.stderr)
            self.assertEqual(src.read_bytes(), b"master")

    def cycles_setup(self, devices):
        # Load the script with stand-ins for the Blender API. Do not start a renderer.
        prefs = SimpleNamespace(get_devices_for_type=lambda kind: devices)
        addons = {"cycles": SimpleNamespace(preferences=prefs)}
        bpy = SimpleNamespace(context=SimpleNamespace(preferences=SimpleNamespace(addons=addons)))
        modules = {"bpy": bpy, "bmesh": object(), "mathutils": SimpleNamespace(Vector=object)}
        with patch.dict(sys.modules, modules):
            return runpy.run_path(str(ROOT / "cinetty/trailer/studio.py"))["setup"]

    def test_required_gpu_stops_before_cpu_render(self):
        setup = self.cycles_setup([])
        scene = SimpleNamespace(render=SimpleNamespace(), cycles=SimpleNamespace())
        with self.assertRaisesRegex(RuntimeError, "No Cycles GPU"):
            setup(scene, None, {"device": "gpu"})

    def test_required_gpu_enables_only_the_accelerator(self):
        cpu = SimpleNamespace(type="CPU", name="Host", use=True)
        gpu = SimpleNamespace(type="CUDA", name="Accelerator", use=False)
        setup = self.cycles_setup([cpu, gpu])
        scene = SimpleNamespace(render=SimpleNamespace(image_settings=SimpleNamespace()),
                                cycles=SimpleNamespace(), view_settings=SimpleNamespace())
        with patch("builtins.print"):
            setup(scene, Path("out"), dict(device="gpu", samples=8, resolution=(960, 540), fps=60, frames=[{}]))
        self.assertEqual(scene.cycles.device, "GPU")
        self.assertTrue(gpu.use)
        self.assertFalse(cpu.use)
