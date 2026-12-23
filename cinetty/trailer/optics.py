"""Contrast and tracked light for an already terminal-black cinetty master."""
from functools import lru_cache
import math

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from ..canvas import smooth
from . import director
from .edit import BEAT, CUT_FRAMES, SOURCE


def _ramp(x, lo, hi):
    return smooth((x - lo) / (hi - lo))


def _tone(r, g, b, *, ink):
    # Work in display levels. Keep the original black point and roll off near white.
    r, g, b = r * 255, g * 255, b * 255
    y = .2126*r + .7152*g + .0722*b
    warm = _ramp((r-b) / max(25, r), .12, .62)
    gain = (1.94 - .98 * y / 255) if ink else (.37 + .62 * _ramp(y, 75, 209))
    gain += (1 - gain) * warm * (.48 if ink else .92)
    chroma = 1.21 + .18 * (1 - warm)
    if not ink:
        chroma *= .55 + .45 * max(warm, _ramp(y, 42, 158))
    # Move mint emission toward ice blue without shifting the copper or violet.
    mint = max(0, g - max(r, b))
    return tuple(max(0, min(255, y * gain + chroma * (c-y))) / 255
                 for c in (r, g - .64 * mint, b + 1.06 * mint))


@lru_cache(maxsize=1)
def _tables():
    body, ink = (ImageFilter.Color3DLUT.generate(33, lambda *rgb: _tone(*rgb, ink=detail))
                 for detail in (False, True))
    contrast = [round(255 * _ramp(v, 3, 40)) for v in range(256)]
    highlight = [round(255 * _ramp(v, 128, 210)) for v in range(256)]
    return body, ink, contrast, highlight


def clarity(plate):
    """Separate bright strokes from broad glass reflections before optical highlights."""
    body, ink, contrast, highlight = _tables()
    y = plate.convert("L")
    average = y.filter(ImageFilter.BoxBlur(plate.width / 180))
    strokes = ImageChops.subtract(y, average).point(contrast)
    clean = Image.composite(plate.filter(ink), plate.filter(body), strokes)
    sharp = clean.filter(ImageFilter.UnsharpMask(radius=plate.width / 1920, percent=39, threshold=4))
    clean = Image.composite(clean, sharp, y.point(highlight))
    # Tight emission around high-contrast strokes only. No frame-wide haze.
    hot = ImageChops.multiply(strokes, y).filter(ImageFilter.BoxBlur(plate.width / 600))
    return ImageChops.screen(clean, Image.merge("RGB", [hot.point(lambda x: x * k) for k in (.04, .06, .11)]))


def projection(pose, size):
    """Match studio.py's horizontal 36 mm gate and Blender's -Z track, Y up."""
    eye = pose["eye"]
    length = math.dist(eye, pose["aim"])
    a, b, c = ((v - u) / length for u, v in zip(eye, pose["aim"]))
    horizontal = math.hypot(a, b)
    w, h = size
    lens = w * director.LENS / 36

    def project(x, y, z):
        x, y, z = x - eye[0], y - eye[1], z - eye[2]
        scale = lens / max(.001, a*x + b*y + c*z)
        right = (b*x - a*y) / horizontal
        up = horizontal*z - c*(a*x + b*y) / horizontal
        return w/2 + scale * right, h/2 - scale * up

    return project


ICE = (.16, .60, 1.)
VIOLET = (.54, .26, 1.)


def _light(image, bounds, tint, strength, field):
    """Screen a luminous core and a colored falloff inside a small sensor region."""
    x0, y0, x1, y1 = bounds
    x0, y0 = max(0, math.floor(x0)), max(0, math.floor(y0))
    x1, y1 = min(image.width, math.ceil(x1)), min(image.height, math.ceil(y1))
    if x0 >= x1 or y0 >= y1 or strength < .01:
        return
    x = np.arange(x0, x1, dtype=np.float32) + .5
    y = np.arange(y0, y1, dtype=np.float32)[:, None] + .5
    white, halo = field(x, y)
    rgb = np.stack([white + k * halo for k in tint], axis=-1)
    effect = Image.fromarray(np.clip(rgb * (255 * strength), 0, 255).astype(np.uint8))
    crop = image.crop((x0, y0, x1, y1))
    image.paste(ImageChops.screen(crop, effect), (x0, y0))


def _glint(image, center, radius, tint, strength):
    cx, cy = center

    def field(x, y):
        u, v = (x-cx)/radius, (y-cy)/radius
        r2 = u*u + v*v
        core = np.exp(-r2 * 84)
        streak = np.exp(-np.abs(u) * 1.32 - np.abs(v) * 21)
        halo = 1.1 * np.exp(-r2 * 12) + .28 * np.exp(-r2 * 1.55) + .82 * streak
        return core, halo

    w, h = 3.8*radius, 1.8*radius
    _light(image, (cx-w, cy-h, cx+w, cy+h), tint, strength, field)


def _runner(image, a, b, phase, tint, strength):
    """A head with a broken, tapered train. Clip the train to this physical edge."""
    size = image.width / 1920
    length = math.dist(a, b)
    if length < 35*size:
        return
    dx, dy = ((j-i)/length for i, j in zip(a, b))
    travel = phase * length
    strength *= smooth(phase * 9) * smooth((1-phase) * 8)
    cx, cy = a[0] + dx*travel, a[1] + dy*travel
    trail = min(length * .36, size * 430)
    end = min(travel, trail)
    pad = 23 * size

    def field(x, y):
        s = (cx-x)*dx + (cy-y)*dy
        d = np.abs((cx-x)*dy - (cy-y)*dx) / size
        t = s / trail
        fade = np.clip(1-t, 0, 1)**1.35 * (s >= 0) * (s <= travel)
        dashes = np.where(t < .23, 1., .15 + .85 * ((t*15) % 1 < .60))
        filament = np.exp(-d*d*.68) * fade * dashes
        halo = np.exp(-d*.22) * fade * .64
        return .5*filament, 1.55*filament + halo

    x, y = cx - end*dx, cy - end*dy
    _light(image, (min(x,cx)-pad, min(y,cy)-pad, max(x,cx)+pad, max(y,cy)+pad), tint, strength, field)
    _glint(image, (cx, cy), min(64*size, length*.075), tint, strength)


def _signals(image, scene, t, project, tiles, pose):
    """Reproject short tails along the actual wire, behind the chip silhouettes."""
    paths = list(director.active_wires(scene, t))
    if not paths:
        return
    scale = image.width / 1920
    layer = Image.new("RGB", image.size)
    draw = ImageDraw.Draw(layer)
    for cells, color, progress, direction, power in paths:
        if not cells:
            continue
        strength = smooth(progress * 12) * smooth((1 - progress) * 8)
        tint = VIOLET if color[0] > color[1] else ICE
        for i in range(13, -1, -1):
            p = progress - i * .018
            if p < 0 or i in (5, 8, 11):
                continue
            xy = director.wire_point(scene, cells, p, direction, power)
            center = project(*xy, .0002)
            if i:
                draw.circle(center, scale * (2.7 - i*.13), tuple(round(230*k*strength*(1-i/15)) for k in tint))
            else:
                _glint(layer, center, 44*scale, tint, strength)
    for i, tile in enumerate(tiles):
        x, y = tile["center"]
        w, h = tile["size"]
        lift = pose["lift"] if i == pose["hero"] else 0
        corners = [(x+u*w/2, y+v*h/2) for u, v in ((-1, 1), (1, 1), (1, -1), (-1, -1))]
        draw.polygon([project(*q, tile["top"]+lift) for q in corners], "black")
        # Also hide the bus behind the pin carrier, which rises less than the glass.
        low = [project(*q, .00066) for q in corners]
        high = [project(*q, tile["top"] + .44*lift - .0013) for q in corners]
        draw.polygon(high, "black")
        for j in range(4):
            draw.polygon([low[j-1], low[j], high[j], high[j-1]], "black")
    image.paste(ImageChops.screen(image, layer))


def _contacts(image, project, tile, lift, beat):
    """Transfer light down the exposed front pins into the matching fixed pads."""
    if lift < .002:
        return
    x, y = tile["center"]
    w, h = tile["size"]
    count = int((w-.005)/.003)
    scale = image.width / 1920
    for i in range(count):
        # Phase progression along the physical 3 mm pitch. Only a few pins conduct.
        phase = (beat - i/13) % 1
        level = smooth(lift/.014) * smooth(phase*14) * smooth((.47-phase)*4)
        if level < .03:
            continue
        a, b = x+(i-(count-1)/2)*.003, y-h/2+.00072
        p = project(a, b, .00084 + lift*.44)
        q = project(a, b, .00086)
        tint = VIOLET if i%3 == 0 else ICE
        _runner(image, p, q, min(1, phase*3.5), tint, .93*level)
        _glint(image, q, 19*scale, tint, .85*level*smooth((phase-.17)*11))


def _rails(image, scene, pose, project, beat, amount):
    # Let short packets travel along the machined channels outside the board.
    w, h = scene.cols*director.DX, scene.rows*director.DY
    for i, slot in enumerate((1, 3, 4, 8, 15, 17, 24, 31)):
        d = .015 + .0028*slot
        phase = (.25*beat + i*.38197) % 1
        tint = ICE if i%3 else VIOLET
        if pose["shot"] in ("orbit", "overview"):
            side = 1 if i%2 else -1
            a = project(side*(w/2+d), h/2, -.0095)
            b = project(side*(w/2+d), -h/2, -.0095)
        else:
            x = pose["aim"][0]
            a = project(x-.17, h/2+d, -.0095)
            b = project(x+.17, h/2+d, -.0095)
        _runner(image, a, b, phase, tint, amount * (.40 if i%4 == 0 else .22))


def expose(plate, scene, tiles, source, frame):
    image = clarity(plate)
    u = source / SOURCE[-1]
    pose = director.camera(scene, tiles, u, image.width / image.height)
    project = projection(pose, image.size)
    _signals(image, scene, scene.duration()*u, project, tiles, pose)
    # Front and back bevels follow the lifting display. Leave the last beat clear.
    beat = frame / BEAT
    amount = (.72 + .48 * math.exp(-7 * (beat % 1))) * smooth((CUT_FRAMES[-1]-frame-BEAT) / BEAT)
    tile = tiles[pose["hero"]]
    _contacts(image, project, tile, pose["lift"], beat)
    _rails(image, scene, pose, project, beat, amount)
    x, y = tile["center"]
    w, h = tile["size"]
    z = tile["top"] + pose["lift"]
    for side, offset, tint, level in ((-1, .14, ICE, 1), (1, .61, VIOLET, .63)):
        a = project(x+side*w/2, y+side*h/2, z)
        b = project(x-side*w/2, y+side*h/2, z)
        _runner(image, a, b, (beat/2 + offset) % 1, tint, level * amount)
    return image
