"""One clock for the 60 fps cut and its original 48 kHz score."""
from bisect import bisect_left

from .director import CUTS


FPS, RATE, BPM = 60, 48000, 144
BEAT = FPS * 60 // BPM  # 25 frames, exactly 20,000 samples
BEATS = (0, 4, 10, 16, 22, 28, 36)
CUT_FRAMES = tuple(b * BEAT for b in BEATS)
SOURCE = tuple(round(t * FPS) for t in CUTS)


def _rush(i, run):
    """Extra source frames consumed by a 2x push easing down to 1x."""
    radius = min(8, run)
    if i <= run - radius:
        return i
    if i >= run + radius:
        return run
    return run - (run + radius - i)**2 / (4 * radius)


def timeline():
    """Read each shot forward, keeping the hero detail between two speed ramps."""
    # Spend more of the speed-up on entry to the lift and the final pullback.
    # Leave the last view at native speed. Never blend letters or straddle a cut.
    for shot, entry in enumerate((42, 29, 20, 26, 15, 52)):
        length = CUT_FRAMES[shot + 1] - CUT_FRAMES[shot]
        excess = SOURCE[shot + 1] - SOURCE[shot] - length
        exit_run = excess - entry
        for i in range(length):
            offset = _rush(i, entry) + exit_run - _rush(length - 1 - i, exit_run)
            yield SOURCE[shot] + i + round(offset)


def signals(scene, frames):
    """Place one transient on the first retained frame of each wire launch."""
    times = [scene.duration() * (n / SOURCE[-1]) for n in frames]
    if hasattr(scene, "wires"):
        events = ((start, start + duration) for _, start, duration, *_ in scene.pulses)
    elif hasattr(scene, "W"):
        events = {(start, end) for t in times for _, start, end in scene.pulses(t) if start <= t < end}
    else:
        return []
    launches = set()
    for start, end in events:
        first = bisect_left(times, start)
        if first < len(times) and times[first] < end:
            launches.add(first)
    return sorted(launches)
