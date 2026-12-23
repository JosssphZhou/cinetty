"""Rasterize the same normalized cells and prepared photo planes as terminal playback."""
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from ..canvas import cw, stamp_credit, steady_credit_spot
from ..photos import BOLD_FONTS, WIDE_FONTS, has_glyphs
from ..template import TemplateError


# Draw rules up to the cell boundaries. Font metrics leave gaps on many systems.
_LINKS = {
    "─": "lr", "━": "lr", "│": "tb", "┌": "rb", "┐": "lb", "└": "rt", "┘": "lt",
    "├": "trb", "┤": "tlb", "┬": "lrb", "┴": "lrt", "┼": "lrtb",
    "╭": "rb", "╮": "lb", "╰": "rt", "╯": "lt",
    "═": "lr", "║": "tb", "╔": "rb", "╗": "lb", "╚": "rt", "╝": "lt",
}

# Original line drawings for the private-use slots in photo-loop. Draw at 4x
# and resample once per cached glyph, so a terminal icon font isn't required.
_ICONS = {
    "\uf06e": [(1,12, 6,6, 12,4, 18,6, 23,12, 18,18, 12,20, 6,18, 1,12),
               (8,12, 12,8, 16,12, 12,16, 8,12)],  # eye
    "\uf2db": [(5,5, 19,5, 19,19, 5,19, 5,5), (9,9, 15,9, 15,15, 9,15, 9,9),
               *(pin for n in (8, 12, 16) for pin in
                 ((1,n,5,n), (19,n,23,n), (n,1,n,5), (n,19,n,23)))],  # chip
    "\uf023": [(7,10, 7,6, 10,3, 14,3, 17,6, 17,10), (4,10, 20,10, 20,21, 4,21, 4,10),
               (12,13, 12,18)],  # lock
    "\uf1d8": [(2,10, 22,2, 15,22, 10,14, 2,10), (10,14, 22,2)],  # plane
    "\uf00e": [(2,10, 4,5, 9,2, 14,4, 17,9, 15,14, 10,17, 5,15, 2,10),
               (15,15, 22,22), (6,10, 13,10), (10,6, 10,13)],  # search
    "\uf1da": [(2,4, 2,10, 8,10), (2,10, 6,4, 13,2, 19,5, 22,12, 19,19, 12,22, 5,19, 3,15),
               (12,6, 12,12, 16,15)],  # history
    "\uf0eb": [(9,18, 9,15, 5,10, 6,5, 10,2, 14,2, 18,5, 19,10, 15,15, 15,18, 9,18),
               (10,22, 14,22)],  # light bulb
    "\uf0c3": [(7,3, 17,3), (9,3, 9,10, 2,21, 22,21, 15,10, 15,3), (6,15, 18,15)],  # flask
    "\uf2dc": [(12,1, 12,23), (2,6, 22,18), (2,18, 22,6), (8,3, 12,7, 16,3),
               (8,21, 12,17, 16,21)],  # snowflake
    "\uf1c0": [(3,6, 7,3, 17,3, 21,6, 17,9, 7,9, 3,6, 3,18, 7,21, 17,21, 21,18, 21,6),
               (3,12, 7,15, 17,15, 21,12)],  # database
    "\uf126": [(6,2, 6,22), (6,15, 13,15, 18,10, 18,3), (3,3, 9,3), (3,21, 9,21),
               (15,3, 21,3)],  # branch
    "\uf075": [(2,4, 22,4, 22,17, 11,17, 5,22, 5,17, 2,17, 2,4), (6,10, 18,10)],  # prompt
    "\uf02d": [(5,4, 12,6, 19,4, 22,4, 22,19, 18,19, 12,21, 6,19, 2,19, 2,4, 5,4),
               (12,6, 12,21)],  # book
    "\uf0ad": [(2,19, 11,10, 11,6, 14,3, 18,2, 15,6, 18,9, 22,6, 21,10, 18,13,
               14,13, 5,22, 2,19)],  # wrench
}


def rule(draw, ch, w, h, stroke):
    x, y = w // 2, h // 2
    if ch in _LINKS:
        for delta in ((-stroke, stroke) if ch in "═║╔╗╚╝" else (0,)):
            for end in _LINKS[ch]:
                xy = {"l": (0, y + delta), "r": (w, y + delta),
                      "t": (x + delta, 0), "b": (x + delta, h)}[end]
                draw.line((x + delta, y + delta, *xy), 255, stroke * (2 if ch == "━" else 1))
    elif ch in "┄┈╌┆":
        n = 4 if ch == "┈" else 3 if ch in "┄┆" else 2
        for i in range(n):
            a, b = (i + 0.18) / n, (i + 0.73) / n
            draw.line((x, a*h, x, b*h) if ch == "┆" else (a*w, y, b*w, y), 255, stroke)
    elif ch in "█▉▊▋▌▍▎▏":
        draw.rectangle((0, 0, round(w * (ord("▐") - ord(ch)) / 8) - 1, h), 255)
    elif ch in "▂▆":
        draw.rectangle((0, h * (0.75 if ch == "▂" else 0.25), w, h), 255)
    elif 0x2800 <= ord(ch[0]) <= 0x28ff:
        for bit, pos in enumerate((0, 1, 2, 4, 5, 6, 3, 7)):
            if ord(ch[0]) & (1 << bit):
                draw.circle(((pos // 4 + 0.5) * x, (pos % 4 + 0.5) * y / 2), w / 9, 255)
    else:
        return False
    return True


def fonts(w, bold):
    for path, index in BOLD_FONTS:
        if not bold:
            path = path.replace("-Bold.ttf", ".ttf")
            index = 0
        if Path(path).is_file():
            yield ImageFont.truetype(path, round(w * 1.54), index=index)
    for path, index in WIDE_FONTS:
        if Path(path).is_file():
            yield ImageFont.truetype(path, round(w * 1.52), index=index)
    yield ImageFont.load_default(size=round(w * 1.5))


@lru_cache(maxsize=4096)
def glyph(ch, bold, w, h):
    width = w * cw(ch[0])
    mask = Image.new("L", (width, h))
    if ch.isspace():
        return mask
    if ch in _ICONS:
        icon = Image.new("L", (96, 96))
        draw = ImageDraw.Draw(icon)
        for line in _ICONS[ch]:
            draw.line([4 * n for n in line], 255, 9, joint="curve")
        mask.paste(icon.resize((w, w), Image.Resampling.LANCZOS), (0, (h-w)//2))
        return mask
    draw = ImageDraw.Draw(mask)
    if rule(draw, ch, width, h, max(1, round(w * 0.085))):
        return mask
    font = next((f for f in fonts(w, bold) if has_glyphs(f, ch)), None)
    if font is None:
        raise TemplateError(f"missing glyph {ch!r} (U+{ord(ch[0]):04X}) in trailer fonts. "
                            "Install DejaVu Sans Mono and Noto Sans CJK or use a supported character.")
    draw.text((width / 2, h / 2), ch, 255, font=font, anchor="mm")
    return mask


class Screen:
    def __init__(self, scene, cell=(32, 60)):
        self.scene = scene
        self.cell = cell
        self.credit = (steady_credit_spot(scene.render_frame, scene.duration())
                       if scene.spec["credit"] else None)
        self.images = scene.photos.images() if scene.photos else {}

    def photo(self, image, t):
        layer = self.scene.photos
        with Image.open(self.images[("photo", *layer.current(t))][1]) as source:
            frame = source.convert("RGBA")
        effect = layer.fx_frame(t)
        if effect:
            with Image.open(self.images[("fx", *effect)][1]) as overlay:
                frame.alpha_composite(overlay)
        w, h = self.cell
        x = (layer.box.x0 + layer.at[0]) * w
        y = (layer.box.y0 + layer.at[1]) * h
        size = (layer.size[0] * w, layer.size[1] * h)
        image.paste(frame.resize(size, Image.Resampling.LANCZOS), (x, y))

    def render(self, t):
        canvas = self.scene.render_frame(t)
        stamp_credit(canvas, self.credit)
        w, h = self.cell
        image = Image.new("RGB", (canvas.cols * w, canvas.rows * h))
        if self.images:
            self.photo(image, t)
        for y, row in enumerate(canvas.cells):
            shaded, painted = canvas.bg.get(y, ()), canvas.paint.get(y, {})
            for x, (ch, color, bold) in enumerate(row):
                if not ch:
                    continue
                if x in painted or x in shaded:
                    image.paste(painted.get(x, (0, 0, 0)), (x*w, y*h, (x + cw(ch[0]))*w, (y+1)*h))
                if ch != " ":
                    image.paste(tuple(color), (x*w, y*h), glyph(ch, bool(bold), w, h))
        return image, canvas
