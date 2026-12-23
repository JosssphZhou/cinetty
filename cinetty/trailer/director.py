"""Turn a template's layout and time into a six-shot edit. Distances in metres."""
from __future__ import annotations

from bisect import bisect_right
import math

from ..canvas import smooth, tw

# 32 x 60 pixels per cell, the same aspect as the photo compositor.
DX, DY = 0.0032, 0.006
LENS = 52
CUTS = (0, 2.7, 6.5, 9.6, 12.65, 15.8, 20)
SHOTS = ("ignition", "orbit", "rack", "assembly", "response", "overview")


def mix(a, b, t):
    return a + (b - a) * t


def point(scene, x, y):
    return ((x - scene.cols / 2) * DX, (scene.rows / 2 - y) * DY)


def layout(scene):
    """Rectangles include their borders. Leave enclosing frames on the backplane."""
    if scene.spec.get("board") == "phone":
        from ..phone import LAYOUT
        return [LAYOUT[k] for k in ("mgr", "adv", "jev", "vf", "ret", "log")] + LAYOUT["cards"]
    if scene.spec.get("board") == "workflow":
        return scene.render_frame(0).panels
    rects = [b["rect"] for b in scene.spec["boxes"] if b.get("style") != "frame"]
    if "log" in scene.spec:
        rects.append(scene.spec["log"]["rect"])
    return rects


def panels(scene):
    result = []
    for x0, y0, x1, y1 in layout(scene):
        w, h = x1 + 1 - x0, y1 + 1 - y0
        x, y = point(scene, x0 + w / 2, y0 + h / 2)
        # Recess the log and let the large chips stand higher than the small ones.
        height = 0.0028 if w > scene.cols * 0.85 else 0.005 + min(0.004, w * h * 0.000012)
        result.append(dict(rect=(x0, y0, x1, y1), center=(x, y), size=(w * DX, h * DY), top=height))
    return result


def nameplate(scene):
    """Keep the circuit's single-line title clear of the top row at grazing angles."""
    if scene.spec["_meta"]["template"] == "circuit-flow":
        n = tw(scene.title_text())
        w = min(scene.cols, n + 6)
        row = scene.spec["title"]["row"]
        return dict(center=point(scene, (scene.cols - w) // 2 + w/2, row + .5), size=(w*DX, DY))


def active_wires(scene, t):
    if hasattr(scene, "wires"):
        for k, start, dur, direction, _ in scene.pulses:
            if start <= t < start + dur:
                yield scene.wires[k]["cells"], scene.wires[k]["col"], (t - start) / dur, direction, 2
    elif hasattr(scene, "W"):
        for k, start, end in scene.pulses(t):
            if start <= t < end:
                yield scene.W[k]["cells"], scene.W[k]["color"], (t - start) / (end - start), 1, 3


def wire_point(scene, cells, progress, direction, power):
    """Interpolate a signal on its actual path, including bends and reverse travel."""
    p = (1 - (1 - progress) ** power) * (len(cells) - 1)
    if direction < 0:
        p = len(cells) - 1 - p
    i = int(p)
    a, b = cells[i], cells[min(len(cells)-1, i+1)]
    return point(scene, *(mix(u, v, p - i) + 0.5 for u, v in zip(a, b)))


def packets(scene, t):
    """Interpolate the board's cell steps so an active signal can cast a moving light."""
    result = []
    for cells, color, progress, direction, power in active_wires(scene, t):
        if not cells:
            continue
        xy = wire_point(scene, cells, progress, direction, power)
        strength = smooth(progress * 12) * smooth((1 - progress) * 8)
        result.append((xy, color, strength))
    return result


# Aim in fractions of the full character grid. Snap to the nearest real panel,
# so reducing the workflow to one or two workers never targets an empty slot.
_TARGETS = {
    "circuit-flow": ((.12, .14), (.88, .14), (.5, .42), (.5, .69)),
    "loop-landscape": ((.20, .35), (.79, .35), (.50, .56), (.56, .80)),
    "loop-portrait": ((.49, .20), (.74, .57), (.49, .20), (.25, .82)),
    "photo-loop": ((.50, .24), (.35, .50), (.50, .24), (.78, .80)),
    "pipeline": ((.62, .12), (.13, .40), (.64, .30), (.64, .58)),
    "screen-flow": ((.50, .13), (.12, .34), (.50, .34), (.75, .58)),
}


def camera(scene, tiles, u, aspect):
    """u is the fraction of the film elapsed, independent of wall time and sample rate."""
    # At a hard cut e.g. 759 / 1200 * 20 can be one ulp below 12.65.
    t = round(CUTS[-1] * u, 10)
    i = bisect_right(CUTS[1:-1], t)
    p = (t - CUTS[i]) / (CUTS[i+1] - CUTS[i])
    # Glide through each cut, settle on the final overview.
    v = 1 - (1 - p)**2.4 if i == 5 else .80*p + .20*smooth(p)
    width, height = scene.cols * DX, scene.rows * DY
    full = max(width + .026, (height + .026) * aspect)
    targets = _TARGETS[scene.spec["_meta"]["template"]]
    ax, ay = targets[(0, 2, 1, 2, 3, 2)[i]]
    target = point(scene, ax * scene.cols, ay * scene.rows)
    tile = min(tiles, key=lambda item: math.dist(item["center"], target))
    w, h = tile["size"]
    x, y = tile["center"]
    z = tile["top"]
    lift = 0.0
    focus = 0.0
    span = max(w, h * aspect * .75)
    if i == 0:
        x += w * mix(-.075, .055, v)
        y += .10 * h
        span *= mix(1.02, 1.35, v)
        tilt, az, stop = mix(60, 36, v), mix(-20, -6, v), 9
    elif i == 1:
        x, y = mix(-.10, .03, v) * width, .04 * height
        span = full * mix(.64, .88, v)
        tilt, az, stop = mix(48, 29, v), mix(25, 8, v), 6
    elif i == 2:
        x -= w * mix(.22, .04, v)
        span *= mix(1.62, 1.18, v)
        tilt, az, stop = mix(38, 52, v), mix(12, 25, v), 6
        foreground = 1 - smooth((p - .08) / .47)
        if scene.spec["_meta"]["template"] == "circuit-flow":
            # Follow the printed bus before pulling focus onto the signal converter.
            x -= .20 * w * (1-v)
            y -= .74 * h * (1-v)
            z *= 1 - foreground
        else:
            focus = -.015 * foreground
    elif i == 3:
        lift = .024 * smooth(p / .37) * (1 - smooth((p - .56) / .44))
        z += lift * .78
        focus = -lift * .13
        y -= .17*h
        span *= mix(1.50, 1.08, v)
        tilt, az, stop = mix(73, 37, v), mix(-23, 10, v), 8
    elif i == 4:
        x += w * mix(-.13, .055, v)
        span *= mix(.64, 1.12, v)
        tilt, az, stop = mix(28, 50, v), mix(-7, -24, v), 8
    else:
        x, y, z = .09 * width * (1 - v), 0, .005
        span = full * mix(.67, 1.035, v)
        tilt, az, stop = mix(48, 2, v), mix(24, 0, v), 10
    distance = span * LENS / 36
    a, b = math.radians(tilt), math.radians(az)
    eye = (x + distance * math.sin(b) * math.sin(a),
           y - distance * math.cos(b) * math.sin(a), z + distance * math.cos(a))
    return dict(shot=SHOTS[i], eye=eye, aim=(x, y, z), stop=stop, focus=distance+focus,
                lift=lift, hero=tiles.index(tile), sweep=v)


def frame(scene, canvas, tiles, u, aspect):
    pose = camera(scene, tiles, u, aspect)
    colors = []
    for tile in tiles:
        x0, y0, x1, y1 = tile["rect"]
        # Use the median border color to ignore the bright chase on an active box.
        strip = [cell[1] for cell in canvas.cells[y1][x0:x1+1]]
        colors.append(sorted(strip, key=max)[len(strip)//2])
    return dict(**pose, colors=colors, packets=packets(scene, scene.duration()*u))
