"""Blender background entry point. Only structured data and frame textures cross processes.

The bevel, camera and Cycles setup adapt Flowith's MIT-licensed hall.py (see LICENSES.md).
Geometry, lighting, animation, and the projection of cinetty cells are specific to this stage.
"""
import json
import random
import sys
from pathlib import Path

import bmesh
import bpy
from mathutils import Vector


def link(name, data, parent=None):
    obj = bpy.data.objects.new(name, data)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent = parent
    return obj


def finish(name, mesh, material, bevel, parent):
    data = bpy.data.meshes.new(name)
    mesh.to_mesh(data)
    mesh.free()
    data.materials.append(material)
    obj = link(name, data, parent)
    if bevel:
        edge = obj.modifiers.new("Edge", "BEVEL")
        edge.width, edge.segments, edge.harden_normals = bevel, 4, True
        obj.modifiers.new("Normals", "WEIGHTED_NORMAL").keep_sharp = True
    return obj


def boxes(name, blocks, material, bevel=0, parent=None):
    """Batch similarly finished details into one mesh, without a scene update per part."""
    mesh = bmesh.new()
    for x, y, z, w, h, d in blocks:
        verts = bmesh.ops.create_cube(mesh, size=1)["verts"]
        bmesh.ops.scale(mesh, vec=(w, h, d), verts=verts)
        bmesh.ops.translate(mesh, vec=(x, y, z), verts=verts)
    return finish(name, mesh, material, bevel, parent)


def material(name, color, metal=0, rough=.3):
    mat = bpy.data.materials.new(name)
    if not mat.node_tree:
        mat.use_nodes = True
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Base Color"].default_value = (*color, 1)
    shader.inputs["Metallic"].default_value = metal
    shader.inputs["Roughness"].default_value = rough
    return mat


def emitter(mat, power):
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Emission Strength"].default_value = power
    # Many tiny emissive details. Sample them on hit instead of as direct light sources.
    mat.cycles.emission_sampling = "NONE"
    return shader.inputs["Emission Color"]


def display(path, count):
    mat = material("Smoked glass", (.004, .009, .018), .05, .32)
    shader = mat.node_tree.nodes["Principled BSDF"]
    shader.inputs["Specular IOR Level"].default_value = .018
    color = emitter(mat, 2.3)
    source = mat.node_tree.nodes.new("ShaderNodeTexImage")
    source.image = bpy.data.images.load(str(path / "term00001.png"))
    if count > 1:
        source.image.source = "SEQUENCE"
        source.image_user.frame_duration = count
        source.image_user.frame_start = 1
        source.image_user.use_auto_refresh = True
    source.extension = "CLIP"
    mat.node_tree.links.new(source.outputs["Color"], color)
    return mat


def screen(name, x, y, z, w, h, stage, parent=None):
    """Planar UVs cut from one shared image sequence, even on the moving modules."""
    data = bpy.data.meshes.new(name)
    data.from_pydata([(x+i*w/2, y+j*h/2, z) for i, j in ((-1, -1), (1, -1), (1, 1), (-1, 1))],
                     [], [(0, 1, 2, 3)])
    uv = data.uv_layers.new()
    for i, vertex in enumerate(data.vertices):
        uv.data[i].uv = (vertex.co.x / stage.width + .5, vertex.co.y / stage.height + .5)
    data.materials.append(stage.display if parent else stage.legend)
    return link(name, data, parent)


class Stage:
    def __init__(self, path, spec):
        self.width, self.height = spec["width"], spec["height"]
        self.display = display(path, len(spec["frames"]))
        # Print the main grid just above the foil. No trace can occlude a letter.
        self.legend = self.display.copy()
        tree = self.legend.node_tree
        glass = tree.nodes["Principled BSDF"]
        clear = tree.nodes.new("ShaderNodeBsdfTransparent")
        light = tree.nodes.new("ShaderNodeEmission")
        tree.links.new(glass.inputs["Emission Color"].links[0].from_socket, light.inputs["Color"])
        light.inputs["Strength"].default_value = 2.6
        add = tree.nodes.new("ShaderNodeAddShader")
        tree.links.new(clear.outputs[0], add.inputs[0])
        tree.links.new(light.outputs[0], add.inputs[1])
        tree.links.new(add.outputs[0], tree.nodes["Material Output"].inputs[0])
        self.alloy = material("Titanium", (.29, .34, .41), .94, .23)
        self.gold = material("Bond pads", (.78, .40, .13), .97, .21)
        self.black = material("Graphite", (.031, .043, .062), .78, .28)
        self.socket = material("Ceramic", (.009, .013, .019), .22, .36)
        self.base()
        self.traces(spec["tiles"])
        if spec["nameplate"]:
            x, y = spec["nameplate"]["center"]
            w, h = spec["nameplate"]["size"]
            plate = boxes("Nameplate", [(x, y, .004, w+.001, h+.002, .008)], self.black, .0007)
            screen("Title", x, y, .00801, w, h, self, plate)
        lifted = {fr["hero"] for fr in spec["frames"] if fr["lift"]}
        self.modules = [self.chip(tile, i in lifted) for i, tile in enumerate(spec["tiles"])]

    def base(self):
        w, h = self.width, self.height

        def layer(name, extra, z, depth, mat, bevel):
            boxes(name, [(0, 0, z-depth/2, w+extra, h+extra, depth)], mat, bevel)

        layer("Back", .021, -.0032, .009, self.black, .0028)
        layer("Seam", .0195, -.0029, .00045, self.alloy, .00015)
        layer("Chassis", .021, -.0008, .0022, self.black, .0008)
        layer("Chamfer", .011, -.0004, .0008, self.alloy, .00026)
        pcb = material("Solder mask", (.004, .009, .016), .14, .37)
        pcb.node_tree.nodes["Principled BSDF"].inputs["Specular IOR Level"].default_value = .08
        layer("Inlay", .010, -.00003, .0005, pcb, .0002)
        screen("Bus", 0, 0, .0002, w, h, self)
        bolts = bmesh.new()
        slots = []
        for i in (-1, 1):
            for j in (-1, 1):
                x, y = i*(w/2+.0067), j*(h/2+.0067)
                verts = bmesh.ops.create_cone(bolts, cap_ends=True, cap_tris=False, segments=40,
                                              radius1=.0021, radius2=.0021, depth=.0012)["verts"]
                bmesh.ops.translate(bolts, vec=(x, y, -.001), verts=verts)
                slots.append((x, y, -.0004, .0028, .00048, .0001))
        finish("Countersunk screws", bolts, self.alloy, .00023, None)
        boxes("Slots", slots, self.socket, .00003)
        vents = []
        for i in (-1, 1):
            for n in range(-14, 15):
                vents.append((i*(w/2+.0074), n*.003, -.0008, .0031, .0014, .00014))
        boxes("Vents", vents, self.socket, .00006)
        floor = material("Satin floor", (.004, .008, .015), .17, .47)
        boxes("Ground", [(0, 0, -.02, 5, 5, .015)], floor)
        # Precisely milled ribs in the dark plinth under the terminal.
        fins = []
        for side in (-1, 1):
            for n in range(100):
                a = .015 + .0028 * n
                fins.append((side*(w/2+a), 0, -.011, .0022, h+.026, .003))
                fins.append((0, side*(h/2+a), -.011, 1.2, .0022, .003))
        boxes("Fins", fins, material("Plinth", (.011, .015, .024), .45, .39), .00036)

    def traces(self, tiles):
        """Etched fan-outs around the sockets. Keep all screen text in front of the metal."""
        rng = random.Random(0)
        paths = bpy.data.curves.new("Conductors", "CURVE")
        paths.dimensions = "3D"
        paths.bevel_depth = .000097
        paths.bevel_resolution = 1
        paths.materials.append(material("Dark nickel", (.04, .055, .075), .76, .45))
        vias = bmesh.new()
        for tile in tiles:
            x, y = tile["center"]
            w, h = tile["size"]
            for vertical, size, reach in ((True, w, h), (False, h, w)):
                for side in (-1, 1):
                    for j in range(int(size / .012)):
                        offset = -.5*size + .005 + j*.012
                        end = reach/2 + rng.uniform(.003, .013)
                        bend = rng.choice((-1, 1)) * .0024
                        for k in range(5):
                            o = offset + k*.001
                            d = reach/2 + .001 + k * .00038
                            line = [(o, reach/2), (o, d), (o+bend, d+abs(bend)),
                                    (o+bend, max(d+abs(bend), end + k*.00046))]
                            coords = [(x+a, y+side*b) if vertical else (x+side*b, y+a) for a,b in line]
                            if any(abs(a) > self.width/2 or abs(b) > self.height/2-.015 for a,b in coords):
                                continue
                            spline = paths.splines.new("POLY")
                            spline.points.add(len(coords)-1)
                            for pt, (a, b) in zip(spline.points, coords):
                                pt.co = (a, b, .00002, 1)
                            a, b = coords[-1]
                            verts = bmesh.ops.create_cone(vias, cap_ends=True, cap_tris=False, segments=12,
                                                          radius1=.00032, radius2=.00032, depth=.00019)["verts"]
                            bmesh.ops.translate(vias, vec=(a, b, .00003), verts=verts)
        link("Conductors", paths)
        finish("Vias", vias, self.black, .000055, None)

    def chip(self, tile, exploded):
        x, y = tile["center"]
        w, h = tile["size"]
        z = tile["top"]
        group = link("Module", None)
        body = link("Pins", None)

        def layer(name, extra, bottom, top, mat, bevel, fixed=False):
            geom = [(x, y, (bottom+top)/2, w+extra, h+extra, top-bottom)]
            boxes(name, geom, mat, bevel, None if fixed else group)

        # A fixed mask covers the underlying duplicate pixels even in the exploded view.
        layer("Socket", .0001, .00001, .00066, self.socket, .00016, True)
        layer("Interposer", -.007, .0006, .00082, self.socket, .00007, True)
        boxes("Substrate", [(x, y, (z-.001)/2, w-.003, h-.003, z-.00254)], self.black, .0002, body)
        layer("Shield", .0012, z-.00132, z-.0001, self.alloy, .00042)
        layer("Lens", 0, z-.00058, z-.00001, self.socket, .00024)
        screen("Panel", x, y, z, w, h, self, group)
        light = material("Light guide", (.02, .016, .03), .12, .18)
        led = emitter(light, 6.0)
        layer("Edge", .0004, z-.00185, z-.00125, light, .00015)
        pins, pads, die = [], [], []
        for vertical, length in ((False, w), (True, h)):
            count = int((length-.005) / .003)
            for i in range(count):
                pos = (i - (count-1)/2)*.003
                for side in (-1, 1):
                    if vertical:
                        a, b, dx, dy = x+side*(w/2-.00072), y+pos, .00135, .00103
                    else:
                        a, b, dx, dy = x+pos, y+side*(h/2-.00072), .00103, .00135
                    pins.append((a, b, (z-.00096)/2, dx, dy, z-.00265))
                    pads.append((a, b, .00075, dx*1.12, dy*1.12, .00022))
        boxes("Contacts", pins, self.gold, .00014, body)
        if exploded:
            nx, ny = int((w-.010)/.006), int((h-.010)/.006)
            for i in range(-nx, nx+1):
                for j in range(-ny, ny+1):
                    die.append((x+.003*i, y+.003*j, .00084, .0014, .0014, .0001))
            boxes("BGA", die, self.gold, .00004)
            # A second, metallic contact array rides on the intermediate layer.
            pads_top = [(a, b, z-.00173, dx, dy, d) for a,b,_,dx,dy,d in die]
            boxes("Lands", pads_top, self.alloy, .00004, body)
        boxes("Footprints", pads, self.alloy, .00006)
        return group, body, led


def lighting(scene):
    world = bpy.data.worlds.new("Studio")
    scene.world = world
    if not world.node_tree:
        world.use_nodes = True
    nodes = world.node_tree.nodes
    sky = nodes["Background"]
    sky.inputs["Strength"].default_value = .23
    studio = Path(bpy.utils.system_resource("DATAFILES")) / "studiolights/world/studio.exr"
    if studio.is_file():
        tex = nodes.new("ShaderNodeTexEnvironment")
        tex.image = bpy.data.images.load(str(studio))
        world.node_tree.links.new(tex.outputs["Color"], sky.inputs["Color"])
    else:
        print("No studio.exr in this Blender build, using soft boxes alone.")

    def strip(xyz, width, depth, watts, color):
        light = bpy.data.lights.new("Strip", "AREA")
        light.shape = "RECTANGLE"
        light.size, light.size_y = width, depth
        light.energy, light.color = watts, color
        obj = link("Strip", light)
        obj.location = xyz
        obj.rotation_euler = (-Vector(xyz)).to_track_quat("-Z", "Y").to_euler()
        return obj

    strip((-.31, .23, .28), .38, .19, 3.6, (.72, .87, 1))
    strip((.29, .12, .075), .33, .024, 2.0, (1, .47, .22))
    strip((-.27, -.28, .11), .42, .04, 1.25, (.23, .49, 1))
    strip((.07, -.35, .018), .51, .023, 5, (.69, .81, 1))
    return strip((.16, .33, .19), .16, .026, 1.4, (.62, .9, 1))


def bloom(scene):
    graph = bpy.data.node_groups.new("Diffusion", "CompositorNodeTree")
    graph.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    source = graph.nodes.new("CompositorNodeRLayers")
    glow = graph.nodes.new("CompositorNodeGlare")
    if "Type" in glow.inputs:
        glow.inputs["Type"].default_value = "Fog Glow"
    else:
        glow.glare_type = "FOG_GLOW"
    glow.inputs["Threshold"].default_value = .9
    glow.inputs["Size"].default_value = .37
    glow.inputs["Strength"].default_value = .67
    out = graph.nodes.new("NodeGroupOutput")
    graph.links.new(source.outputs["Image"], glow.inputs["Image"])
    graph.links.new(glow.outputs["Image"], out.inputs["Image"])
    scene.compositing_node_group = graph


def setup(scene, path, spec):
    scene.render.engine = "CYCLES"
    prefs = bpy.context.preferences.addons["cycles"].preferences
    engine = scene.cycles
    engine.device = "CPU"
    if spec["device"] != "cpu":
        for kind in ("METAL", "OPTIX", "CUDA", "HIP", "ONEAPI"):
            try:
                prefs.compute_device_type = kind
            except TypeError:
                continue
            devices = prefs.get_devices_for_type(kind)
            if any(d.type == kind for d in devices):
                for d in devices:
                    d.use = d.type == kind
                engine.device = "GPU"
                print("Cycles:", kind, [d.name for d in devices if d.use], flush=True)
                break
    if engine.device == "CPU":
        if spec["device"] == "gpu":
            raise RuntimeError("No Cycles GPU available. DEVICE=gpu forbids CPU fallback.")
        scene.render.compositor_device = "CPU"
        print("Cycles: CPU", flush=True)
    engine.samples = spec["samples"]
    engine.use_adaptive_sampling = False
    engine.use_denoising = True
    engine.max_bounces = 3
    engine.diffuse_bounces = 1
    engine.glossy_bounces = 2
    engine.sample_clamp_indirect = 4.0
    scene.render.use_persistent_data = True
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.render.resolution_percentage = 100
    scene.render.resolution_x, scene.render.resolution_y = spec["resolution"]
    scene.render.fps = spec["fps"]
    scene.frame_start, scene.frame_end = 1, len(spec["frames"])
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 12
    scene.render.filepath = str(path / "plate#####")


def linear(rgb):
    return tuple((c / 255)**2.2 for c in rgb)


def render(path):
    spec = json.loads((path / "scene.json").read_text())
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    setup(scene, path, spec)
    bloom(scene)
    stage = Stage(path, spec)
    rim = lighting(scene)
    fill = link("Underglow", bpy.data.lights.new("Underglow", "AREA"))
    fill.data.shape = "RECTANGLE"
    fill.data.size, fill.data.size_y = .090, .036
    heads = []
    for _ in range(max(len(frame["packets"]) for frame in spec["frames"])):
        light = bpy.data.lights.new("Pulse", "POINT")
        light.shadow_soft_size = .0016
        heads.append(link("Pulse", light))
    lens = bpy.data.cameras.new("Macro")
    lens.sensor_width, lens.sensor_fit, lens.lens = 36, "HORIZONTAL", spec["lens"]
    lens.clip_start, lens.clip_end = .001, 10
    lens.dof.use_dof = True
    lens.dof.aperture_blades = 9
    cam = scene.camera = link("Camera", lens)
    cam.rotation_mode = "QUATERNION"
    animated = set()

    def animate(scene, _depsgraph):
        fr = spec["frames"][scene.frame_current-1]
        cam.location = fr["eye"]
        cam.rotation_quaternion = (Vector(fr["aim"]) - cam.location).to_track_quat("-Z", "Y")
        lens.dof.focus_distance = fr["focus"]
        lens.dof.aperture_fstop = fr["stop"]
        rim.location.x = -.25 + .50 * fr["sweep"]
        rim.rotation_euler = (-rim.location).to_track_quat("-Z", "Y").to_euler()
        for i, (group, body, led) in enumerate(stage.modules):
            group.location.z = fr["lift"] if i == fr["hero"] else 0
            body.location.z = group.location.z * .44
            led.default_value = (*linear(fr["colors"][i]), 1)
        hero = fr["hero"]
        fill.location = (*spec["tiles"][hero]["center"], spec["tiles"][hero]["top"] + .65*fr["lift"])
        fill.data.energy = fr["lift"] * 2.7
        fill.data.color = linear(fr["colors"][hero])
        for obj in heads:
            obj.data.energy = 0
        for obj, (xy, color, power) in zip(heads, fr["packets"]):
            obj.location = (*xy, .0035)
            obj.data.color = linear(color)
            obj.data.energy = power * .065
        animated.add(scene.frame_current)

    bpy.app.handlers.frame_change_pre.append(animate)
    try:
        result = bpy.ops.render.render(animation=True)
    finally:
        bpy.app.handlers.frame_change_pre.remove(animate)
    # Blender logs handler exceptions without propagating them to the Python entry point.
    if "FINISHED" not in result or len(animated) != len(spec["frames"]):
        raise RuntimeError("incomplete render or animation callback failure")


if __name__ == "__main__":
    render(Path(sys.argv[sys.argv.index("--") + 1]))
