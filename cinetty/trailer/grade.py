"""Finish a display-referred sRGB plate without changing the shot or its timing."""
from functools import lru_cache

from PIL import Image, ImageChops, ImageFilter

from ..canvas import smooth


def _ramp(value, low, high):
    return smooth((value - low) / (high - low))


def _response(red, green, blue):
    # Work in 8-bit sRGB levels measured on the rendered glass and PCB.
    r, g, b = red * 255, green * 255, blue * 255
    y = .2126 * r + .7152 * g + .0722 * b
    gain = .11 * _ramp(y, 6, 38) + .89 * _ramp(y, 30, 168)
    saturation = .32 + .68 * _ramp(y, 18, 130)

    # Keep the warm contacts and saturated signal lights out of the black toe.
    peak = max(r, g, b)
    gold = _ramp((r - b) / max(r, 20), .08, .57)
    light = _ramp(peak - min(r, g, b), 36, 102) * _ramp(peak, 28, 100)
    preserve = max(gold, light)
    return tuple((preserve * c + (1 - preserve) * gain * (y + saturation * (c - y))) / 255
                 for c in (r, g, b))


@lru_cache(maxsize=1)
def _tables():
    colors = ImageFilter.Color3DLUT.generate(33, _response)
    detail = [round(240 * _ramp(delta, 1, 40)) for delta in range(256)]
    return colors, detail


def terminal_black(plate):
    """Darken broad reflections while retaining thin strokes and etched lines."""
    colors, detail = _tables()
    luma = plate.convert("L")
    fill = luma.filter(ImageFilter.BoxBlur(plate.width / 240))
    # Protect only positive local contrast. Dark pixels next to letters stay black.
    strokes = ImageChops.subtract(luma, fill).point(detail)
    return Image.composite(plate, plate.filter(colors), strokes)
