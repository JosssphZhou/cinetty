"""The exporter consumes actual template frames. Blender is optional for this suite."""
import argparse
from contextlib import redirect_stderr, redirect_stdout
import errno
import io
import json
import math
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from PIL import Image

from helpers import ROOT, run, variant
from cinetty import template as T
from cinetty import trailer
from cinetty.canvas import CREDIT, Canvas
from cinetty.engine import build
from cinetty.trailer import director
from cinetty.trailer.screen import Screen, glyph


def options(*args):
    parser = argparse.ArgumentParser()
    trailer.arguments(parser)
    return parser.parse_args(["circuit-flow", *map(str, args)])


class Trailer(unittest.TestCase):
    def test_all_templates_follow_the_edit(self):
        for name, _ in T.list_templates():
            with self.subTest(template=name):
                scene = build(T.load(template=name))
                tiles = director.panels(scene)
                shots = [director.camera(scene, tiles, n / 1200, 16/9) for n in range(1200)]
                starts = [(i, p["shot"]) for i, p in enumerate(shots)
                          if not i or p["shot"] != shots[i-1]["shot"]]
                self.assertEqual(starts, list(zip([0, 162, 390, 576, 759, 948], director.SHOTS)))
                self.assertGreater(max(p["lift"] for p in shots), .02)
                self.assertEqual(shots[-1]["lift"], 0)
                for i, pose in enumerate(shots):
                    self.assertGreater(pose["focus"], director.LENS / 1000)
                    self.assertGreater(pose["eye"][2], pose["aim"][2])
                    if i and pose["shot"] == shots[i-1]["shot"]:
                        self.assertLess(math.dist(pose["eye"], shots[i-1]["eye"]), .015)
                # The final view fits the complete grid including the status and credit.
                span = math.dist(shots[-1]["eye"], shots[-1]["aim"]) * 36 / director.LENS
                self.assertGreater(span, max(scene.cols * director.DX, scene.rows * director.DY * 16/9))

    def test_workflow_uses_only_occupied_slots(self):
        from test_workers import SRC, with_workers
        for count in (1, 2, 3):
            path = variant(SRC, with_workers(count)) if count < 3 else SRC
            try:
                scene = build(T.load(project=path))
                cards = [rect for rect in director.layout(scene) if rect[1] == 23]
                self.assertEqual([x+10 for x, _, _, _ in cards], scene.slots)
            finally:
                if path != SRC:
                    path.unlink()

    def test_pulse_follows_wire_direction_and_event_window(self):
        spec = T.load(template="circuit-flow")
        event = dict(t=2, type="pulse", wire="a_d", dur=1, dir=-1)
        spec["_events"] = [event]
        scene = build(spec)
        self.assertEqual(director.packets(scene, 1.99), [])
        start, color, _ = director.packets(scene, 2)[0]
        self.assertEqual(start, director.point(scene, 40.5, 5.5))
        self.assertEqual(color, scene.palette["power"])
        midpoint, _, strength = director.packets(scene, 2.5)[0]
        self.assertLess(midpoint[0], start[0])
        self.assertEqual(strength, 1)
        self.assertEqual(director.packets(scene, 3), [])

    def test_terminal_texture_tracks_project_and_credit(self):
        spec = T.load(template="circuit-flow:zh")
        spec["boxes"][0]["name"] = "工作站"
        for enabled in (True, False):
            spec["credit"] = enabled
            scene = build(spec)
            screen = Screen(scene, (16, 30))
            image, frame = screen.render(4.1)
            self.assertIn("工作站", frame.text())
            self.assertEqual(CREDIT in frame.text(), enabled)
            self.assertEqual(image.size, (16 * scene.cols, 30 * scene.rows))
            self.assertNotEqual(screen.render(0)[0].tobytes(), image.tobytes())
            y = next(i for i, row in enumerate(frame.cells) if any(c[0] == "工" for c in row))
            x = next(i for i, cell in enumerate(frame.cells[y]) if cell[0] == "工")
            self.assertEqual(frame.cells[y][x+1][0], "")
            self.assertIsNotNone(image.crop(((x+1)*16, y*30, (x+2)*16, (y+1)*30)).getbbox())

    def test_photo_and_effect_are_below_cells(self):
        with tempfile.TemporaryDirectory() as tmp:
            # Use the actual layer's selection, timing and offsets, without running a model.
            scene = build(T.load(template="photo-loop"))
            scene.spec["credit"] = False
            layer = scene.photos
            layer.dir = Path(tmp)
            photo, variant_id = layer.current(0)
            layer.meta = {"photos": {photo: {}}, "fx": {photo: {"low": 2, "high": 2}}}
            files = layer.images()
            Image.new("RGB", (8, 4), "red").save(files["photo", photo, variant_id][1])
            effect = files[("fx", *layer.fx_frame(0))][1]
            effect.parent.mkdir(parents=True)
            Image.new("RGBA", (8, 4), (0, 255, 0, 128)).save(effect)
            x, y = layer.box.x0 + layer.at[0], layer.box.y0 + layer.at[1]
            cells = Canvas(scene.cols, scene.rows)
            cells.set_bg(x, y, (0, 0, 255))
            cells.shade(x + 1, y, 1)
            with patch.object(scene, "render_frame", return_value=cells):
                image, _ = Screen(scene, (16, 30)).render(0)
            self.assertEqual(image.getpixel((x*16, y*30)), (0, 0, 255))
            self.assertEqual(image.getpixel(((x+1)*16, y*30)), (0, 0, 0))
            self.assertEqual(image.getpixel(((x+2)*16, y*30)), (127, 128, 0))

    def test_wide_space_and_photo_icons_without_terminal_fonts(self):
        # The Chinese phone example has a full-width space before the confidence column.
        space = glyph("\u3000", True, 32, 60)
        self.assertEqual(space.size, (64, 60))
        self.assertIsNone(space.getbbox())
        icons = ""
        masks = [glyph(ch, False, 32, 60) for ch in icons]
        self.assertTrue(all(m.getbbox() for m in masks))
        self.assertEqual(len({m.tobytes() for m in masks}), len(icons))

    def test_photo_cache_name_survives_prepare_and_load(self):
        from cinetty import photolayer, photos
        template, data, path = T.read_project(template="photo-loop")
        for name in (None, "release.v2"):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                cached = root / "build" / "photos" / "prepared"
                cached.mkdir(parents=True)
                (cached / "photos.json").write_text('{"key": "prepared", "photos": {}}')
                data["name"] = name
                with (patch.object(photos, "ROOT", root), patch.object(photolayer, "ROOT", root),
                      patch.object(T, "read_project", return_value=(template, data, path)),
                      patch.object(photos.hashlib, "sha256") as digest):
                    digest.return_value.hexdigest.return_value = "prepared"
                    photos.prepare(path)
                    scene = build(T.load(project=path))
                    self.assertEqual(scene.photos.dir, cached)
                    self.assertEqual(scene.photos.meta["key"], "prepared")

    def test_preflight_checks_blender_and_only_mp4_needs_an_encoder(self):
        with (patch("shutil.which", side_effect=lambda name: "/bin/" + name),
              patch("subprocess.check_output") as info):
            info.return_value = "Blender 4.5.0"
            with self.assertRaisesRegex(T.TemplateError, "Blender 5"):
                trailer.tools(False)
            info.return_value = "Blender 5.2.2 LTS"
            self.assertEqual(trailer.tools(False), "/bin/blender")
            with self.assertRaisesRegex(T.TemplateError, "libx264"):
                trailer.tools(True)
            info.side_effect = ["Blender 5.2.2 LTS", " V....D libx264 H.264"]
            self.assertEqual(trailer.tools(True), "/bin/blender")

    def test_still_seeks_the_export_timeline(self):
        scene = build(T.load(template="circuit-flow"))
        args = options("--still", 12.65, "--size", "960x540")
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            trailer.capture(scene, args, Path(tmp), 1200)
            spec = json.loads((Path(tmp) / "scene.json").read_text())
            self.assertEqual([p["shot"] for p in spec["frames"]], ["response"])
            expected, _ = Screen(scene, (16, 30)).render(44 * (759 / 1200))
            with Image.open(Path(tmp) / "term00001.png") as image:
                self.assertEqual(image.tobytes(), expected.tobytes())

    def test_still_keeps_text_light_and_contacts_on_black(self):
        # Sample the lacquer, blue fill, contacts and signal colors seen in circuit-flow.
        def render(command, **kwargs):
            plate = Image.new("RGB", (960, 540), (6, 18, 32))
            plate.paste((22, 36, 55), (0, 100, 960, 200))
            plate.paste((130, 82, 28), (0, 200, 960, 300))
            plate.paste((84, 188, 255), (0, 300, 960, 400))
            plate.paste((228, 238, 250), (0, 400, 960, 500))
            plate.paste((37, 22, 8), (0, 500, 960, 540))
            plate.paste((76, 92, 107), (400, 25, 402, 76))
            plate.save(Path(command[-1]) / "plate00001.png")

        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            target = Path(tmp) / "still.png"
            args = options("--still", 10, "--size", "960x540", "-o", target)
            with (patch.object(trailer, "tools", return_value="blender"),
                  patch("subprocess.run", side_effect=render) as invoke):
                trailer.export(args, {"template": "circuit-flow"})
            self.assertEqual(invoke.call_count, 1)  # No encoder needed for PNG.
            with Image.open(target) as still:
                self.assertEqual(still.size, (960, 540))
                self.assertEqual(still.info.get("srgb"), 0)
                self.assertLessEqual(max(still.getpixel((10, 50))), 2)
                self.assertLessEqual(max(still.getpixel((10, 150))), 8)
                self.assertEqual(still.getpixel((10, 250)), (130, 82, 28))
                self.assertEqual(still.getpixel((10, 350)), (84, 188, 255))
                self.assertEqual(still.getpixel((10, 450)), (228, 238, 250))
                self.assertEqual(still.getpixel((10, 520)), (37, 22, 8))
                self.assertGreater(still.getpixel((400, 50))[1], 82)

    def test_video_streams_the_same_grade_in_frame_order(self):
        args = options("--size", "960x540")
        with tempfile.TemporaryDirectory() as tmp, patch("subprocess.Popen") as start:
            path = Path(tmp)
            Image.new("RGB", (960, 540), (6, 18, 32)).save(path / "plate00001.png")
            Image.new("RGB", (960, 540), (130, 82, 28)).save(path / "plate00002.png")
            with Image.open(trailer.finish(path, options("--still", 0, "--size", args.size), 1)) as still:
                expected = still.tobytes()
            encoder = start.return_value.__enter__.return_value
            encoder.returncode = 0
            encoder.stdin = io.BytesIO()
            trailer.finish(path, args, 2)
            self.assertEqual(encoder.stdin.getvalue(), expected + bytes((130, 82, 28)) * (960 * 540))
            encoder.returncode = 1
            with self.assertRaises(subprocess.CalledProcessError):
                trailer.finish(path, args, 2)

    def test_bad_options_and_input_stop_before_render(self):
        for flags in (("--still", 20), ("--still", "nan"), ("--duration", "inf"),
                      ("--duration", 0.01), ("--samples", 0), ("-o", "oops.png")):
            with self.subTest(flags=flags), self.assertRaises(T.TemplateError):
                trailer.settings(options(*flags))
        path = variant(ROOT / "examples/circuit-flow/project.en.yaml", lambda d: d["fields"].pop("title"))
        try:
            with tempfile.TemporaryDirectory() as tmp:
                target = Path(tmp) / "output.mp4"
                result = run("trailer", path, "-o", target)
                self.assertEqual(result.returncode, 2)
                self.assertIn("fields.title", result.stderr)
                self.assertFalse(target.exists())
        finally:
            path.unlink()

    def test_incomplete_render_never_replaces_output(self):
        with tempfile.TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
            target = Path(tmp) / "移动 disk.mp4"
            args = options("--duration", 0.1, "-o", target)
            with patch.object(trailer, "tools", return_value="blender"), patch("subprocess.run") as invoke:
                with self.assertRaisesRegex(T.TemplateError, "all frames"):
                    trailer.export(args, {"template": args.input})
                self.assertEqual(invoke.call_count, 1)
                self.assertEqual(list(target.parent.iterdir()), [])
            target.write_bytes(b"original")
            with self.assertRaisesRegex(T.TemplateError, "already exists"):
                trailer.export(args, {"template": args.input})
            self.assertEqual(target.read_bytes(), b"original")

    def test_publish_without_hard_links_preserves_existing_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = Path(tmp) / "render.mp4"
            source.write_bytes(b"complete")
            for error in (errno.ENOTSUP, errno.EPERM, errno.EXDEV):
                with self.subTest(error=error), patch("os.link", side_effect=OSError(error, "unsupported")):
                    target = Path(tmp) / f"film {error}.mp4"
                    trailer.publish(source, target)
                    self.assertEqual(target.read_bytes(), b"complete")
                    target.write_bytes(b"concurrent export")
                    with self.assertRaises(FileExistsError):
                        trailer.publish(source, target)
                    self.assertEqual(target.read_bytes(), b"concurrent export")
            with patch("os.link", side_effect=OSError(errno.EIO, "device error")):
                with self.assertRaisesRegex(OSError, "device error"):
                    trailer.publish(source, Path(tmp) / "another.mp4")

    def test_failed_copy_cleans_only_its_own_partial_file(self):
        with tempfile.TemporaryDirectory() as tmp, patch("os.link", side_effect=PermissionError(errno.EPERM, "link")):
            source, target = Path(tmp) / "render.png", Path(tmp) / "new.png"
            source.write_bytes(b"complete")
            for replaced in (False, True):
                def fail(src, out):
                    out.write(src.read(2))
                    if replaced:
                        target.unlink()
                        target.write_bytes(b"other writer")
                    raise OSError(errno.ENOSPC, "disk full")
                with self.subTest(replaced=replaced), patch("shutil.copyfileobj", side_effect=fail):
                    with self.assertRaisesRegex(OSError, "disk full"):
                        trailer.publish(source, target)
                    if replaced:
                        self.assertEqual(target.read_bytes(), b"other writer")
                    else:
                        self.assertFalse(target.exists())
                    self.assertEqual(source.read_bytes(), b"complete")
