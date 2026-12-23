"""An original stereo techno cue. Oscillators and seeded noise only, no audio assets."""
import math
import wave

import numpy as np

from .edit import BEATS, BPM, FPS, RATE


QUARTER = RATE * 60 // BPM
ROOT = 440 * 2**(-39/12)  # F#1
TAU = math.tau


def _time(seconds):
    return np.arange(round(seconds * RATE)) / RATE


def _band(rng, t, low, high):
    """A short band of noise with soft shoulders and unit RMS."""
    f = np.fft.rfftfreq(len(t), 1/RATE)
    spectrum = np.fft.rfft(rng.standard_normal(len(t)))
    spectrum /= np.sqrt((1 + (low/np.maximum(f, 1))**6) * (1 + (f/high)**8))
    x = np.fft.irfft(spectrum, n=len(t))
    return x / x.std()


def _kick(rng):
    t = _time(.41)
    phase = TAU * (ROOT*t + 2.4*(1-np.exp(-t/.022)) + .96*(1-np.exp(-t/.003)))
    shell = np.sin(phase) + .21*np.sin(2*phase + .3)*np.exp(-t/.075)
    body = np.tanh(1.85*shell) * (.78*np.exp(-t/.175) + .34*np.exp(-t/.031))
    click = .16 * _band(rng, t, 1300, 6500) * np.exp(-t/.003)
    return (body + click) * np.minimum(1, t/.0004) * np.minimum(1, (.41-t)/.033)


def _hat(rng, decay):
    t = _time(decay * 6)
    wire = sum(np.sin(TAU*f*t + rng.uniform(0, TAU)) for f in (5383, 6681, 7877, 9743, 11087))
    noise = _band(rng, t, 5600, 12600)
    return (.72*noise + .16*wire) * np.exp(-t/decay) * np.minimum(1, t/.0005)


def _steel(t, freq, decay):
    # Inharmonic attack, then a low, pitched ring.
    ring = sum(np.sin(TAU*freq*ratio*t + .7*np.sin(TAU*freq*2.83*t)) *
               np.exp(-t * ratio**.53 / decay) / ratio**.58 for ratio in (1, 1.48, 2.71, 4.39, 6.72))
    return np.tanh(ring) * np.minimum(1, t/.0007)


def _chord(offset):
    """A detuned minor voicing with a closing low-pass envelope."""
    t = _time(.68)
    audio = np.zeros_like(t)
    for interval, drift in ((0, -.54), (7, .83), (15, -.23), (22, 1.18)):
        f = ROOT * 4 * 2**((interval+offset)/12) + drift
        for k in range(1, 10):
            audio += np.sin(TAU*k*f*t) * np.exp(-t*(8 + .0035*k*f)) / k
    return np.tanh(.64*audio) * np.minimum(1, t/.004)


def _motor(detune, intensity):
    """Short, resonant synth with a drifting filter and a muted attack."""
    t = _time(.19)
    a = TAU*(2*ROOT + detune)*t
    drive = (1.8 + intensity*2.6)*np.exp(-t/.045)
    fm = np.sin(a + drive*np.sin(1.5*a)) + .6*np.sin(2*a + drive*np.sin(3*a))
    return np.tanh(fm*1.3) * np.minimum(t/.004, 1) * np.exp(-t/.052)


def _space(room, rng):
    """Diffuse the metallic sends through two independent, damped impulse responses."""
    t = _time(1.2)
    n = 1 << (len(room) + len(t) - 1).bit_length()
    for side in (0, 1):
        ir = _band(rng, t, 310, 5400) * (1-np.exp(-t/.024)) * np.exp(-t/.245)
        ir *= .46 / np.linalg.norm(ir)
        reflection = np.fft.rfft(room[:, side], n) * np.fft.rfft(ir, n)
        yield np.fft.irfft(reflection, n)[:len(room)]


def compose(launches):
    """Render exactly the edit length. All onsets use absolute sample offsets."""
    rng = np.random.default_rng(52)
    size = BEATS[-1] * QUARTER
    main = np.zeros((size, 2), np.float32)
    room = np.zeros_like(main)

    def hit(at, sound, gain, pan=0, send=0):
        end = min(size, at + len(sound))
        theta = (pan + 1) * math.pi / 4
        signal = sound[:end-at, None] * (gain * np.array([math.cos(theta), math.sin(theta)]))
        main[at:end] += signal
        if send:
            room[at:end] += send * signal

    kick = _kick(rng)
    chords = {i: _chord(i) for i in (0, 1, -5)}
    t = np.arange(size) / RATE
    phase = (np.arange(size) % QUARTER) / QUARTER
    # Sub and rumble stay centered. Leave a hole for each kick transient.
    duck = (1 - np.exp(-12 * phase**2)) * np.minimum(1, (1-phase)*17)
    rumble = _band(rng, t, 40, 99)
    low = .55*np.sin(TAU*ROOT*t + .7*np.sin(TAU*1.2*t)) + .30*rumble
    main += (.225 * np.tanh(1.6*low) * duck)[:, None]

    for b in range(BEATS[-1]):
        at = b * QUARTER
        accent = b in BEATS
        last = b == BEATS[-1] - 1
        hit(at, kick, 1.15 if accent or last else (.42 if b == 15 else .94))
        if accent or last:
            hit(at, _steel(_time(.8), ROOT*3, .14), .32, send=.58)
            hit(at, _hat(rng, .108), .15, .48, .78)
        if last:
            break
        # Offbeat bass and a syncopated answer, with very short pitch sweeps.
        for step, interval, gain in ((2, 0, .46), (3, (0, 12, 0, 7)[b%4], .29)):
            x = _time(.104)
            a = TAU*(ROOT * 2**(interval/12) * x + .19*(1-np.exp(-x/.008)))
            osc = np.sin(a) + .29*np.sin(2*a) + .15*np.sin(3*a)
            bass = np.tanh(1.7 * osc) * np.exp(-x/.098) * np.sin(math.pi*x/.104)**.34
            hit(at + step*QUARTER//4, bass, gain * (.38 if b < 4 or b == 15 else 1))
        if b % 2 and b not in (1, 15):
            x = _time(.32)
            env = sum(np.exp(-np.maximum(0, x-d)/k)*(x >= d) for d, k in
                      ((0, .005), (.009, .005), (.017, .008), (.025, .065)))
            hit(at, _band(rng, x, 900, 3600)*env, .136, -.12, .74)
        # Keep downbeats exact. Swing only the quieter sixteenths.
        if b not in (3, 15, 27):
            hit(at + QUARTER//2, _hat(rng, .028 if b < 4 else .058), .16, -.43, .42)
            if b >= 4:
                hit(at + QUARTER//4 + 196, _hat(rng, .012), .081, .62)
                hit(at + QUARTER*3//4 + 246, _hat(rng, .019), .096, .31)
        if 4 <= b < 14 or 16 <= b < 35:
            steps = ((1, 3), (2,), (1, 2), (3,))[b%4]
            for j in steps:
                drive = .5 + .5*math.sin((b+j/4)*1.23)
                for pan in (-.8, .8):
                    hit(at + j*QUARTER//4 + (137 if pan > 0 else 0),
                        _motor(pan*1.3, drive), .14 if b < 22 else .17, pan, .39)
        if b >= 22 and b != 27:
            hit(at, _hat(rng, .12), .071, .67, .54)
        if b+1 in BEATS[1:-1]:
            x = _time(.35)
            hit(at + QUARTER - len(x), _band(rng, x, 650, 6900) * (x/.35)**4, .105, .18)
            if b in (3, 15, 27):
                for k in range(3):
                    hit(at + (5+k)*QUARTER//8, _steel(_time(.1), 245+89*k, .017), .125, .4-k*.4, .55)
            else:
                ring = _steel(_time(.25), ROOT*4, .052)
                hit(at + QUARTER - len(ring), ring[::-1], .21, -.63, .36)

    # Mechanical resonance enters on each cut. Leave the pre-lift break clear.
    for b in BEATS[:-1]:
        length = QUARTER * (4 if b in (0, 10) else 6)
        x = np.arange(length) / RATE
        shape = np.sin(math.pi * np.arange(length) / length)**.7 * duck[:length]
        for pan in (-.86, .86):
            carrier = TAU * (ROOT * (3 if b in (10, 22) else 2) + pan*.51) * x
            drift = .4 + .6 * np.sin(TAU*.38*x + pan)**2
            rotor = np.sin(carrier + 3*drift*np.sin(2.5*carrier))
            scrape = _band(rng, x, 350, 2000) * np.sin(carrier*4)
            hit(b*QUARTER, shape*(rotor + .25*scrape), .089, pan, .49)
    # Stabs answer the different moves. Their echoes cross the stereo field.
    for eighth, note in ((0, 0), (7, 1), (8, 0), (13, 0), (17, -5), (20, 0), (23, 1),
                         (29, 0), (32, -5), (35, -5), (39, 0), (44, 1), (49, 0),
                         (53, 1), (56, 0), (59, 0), (63, -5), (66, 1), (70, 0)):
        hit(eighth*QUARTER//2, chords[note], .32, .38 if eighth%2 else -.38, .89)
    for i, frame in enumerate(launches):
        # The optical wire and its tick start on the same retained source frame.
        hit(frame * RATE//FPS, _steel(_time(.14), (964, 1450, 722)[i%3], .022),
            .16, (.66 if i%2 else -.66), .74)

    for delay, gain in ((3/4, .36), (1.5, .21), (2.25, .115), (3, .055)):
        n = round(delay * QUARTER)
        main[n:] += gain * room[:-n, ::-1]
    for channel, tail in enumerate(_space(room, rng)):
        main[:, channel] += tail
    # Pull down the short pre-lift break and hit the assembly cut at full level.
    level = np.interp(t * BPM/60, (0, 3.98, 4, 10, 13.5, 15.7, 16, 22, 27.8, 28, 35, 36),
                      (.62, .69, .94, .96, .88, .49, 1, .94, .81, 1, 1, .24))
    main -= main.mean(axis=0)
    main = np.tanh(main * 1.24) * level[:, None]
    main[-4800:] *= np.linspace(1, 0, 4800)[:, None]
    return main * (.745 / np.abs(main).max())


def write(path, launches):
    with wave.open(str(path), "wb") as out:
        out.setparams((2, 2, RATE, 0, "NONE", "not compressed"))
        out.writeframes(np.rint(compose(launches) * 32767).astype("<i2").tobytes())
