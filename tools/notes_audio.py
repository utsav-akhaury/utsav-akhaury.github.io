#!/usr/bin/env python3
"""Generate the "Hear this" clips for Notes topics.

Everything is synthesised in plain Python (standard library only), then encoded
to AAC (.m4a) with macOS's built-in `afconvert`; the speech clip uses `say`.
Output: assets/audio/notes/<slug>/<name>.m4a, referenced from each topic's
`sounds:` front matter. Run from the repo root:

    python3 tools/notes_audio.py            # all clips
    python3 tools/notes_audio.py beats      # only clips whose name contains "beats"
"""

import math
import os
import random
import struct
import subprocess
import sys
import tempfile
import wave

SR = 44100
OUT = os.path.join("assets", "audio", "notes")
TAU = 2 * math.pi


# ---------------------------------------------------------------- building blocks

def silence(sec):
    return [0.0] * int(SR * sec)


def fade(x, ms=15):
    n = min(int(SR * ms / 1000), len(x) // 2)
    for i in range(n):
        g = i / n
        x[i] *= g
        x[-1 - i] *= g
    return x


def mix(*tracks):
    n = max(len(t) for t in tracks)
    out = [0.0] * n
    for t in tracks:
        for i, v in enumerate(t):
            out[i] += v
    return out


def gain(x, g):
    return [v * g for v in x]


def rms(x):
    return math.sqrt(sum(v * v for v in x) / max(1, len(x)))


def level(x, target=0.2):
    """Scale a segment to a target RMS so compared sounds play at the same loudness."""
    r = rms(x)
    return gain(x, target / r) if r > 0 else x


def concat(*parts, gap=0.4):
    out = []
    for i, p in enumerate(parts):
        if i:
            out += silence(gap)
        out += p
    return out


def sine(freq, sec, amp=1.0, phase=0.0):
    w = TAU * freq / SR
    return [amp * math.sin(phase + w * i) for i in range(int(SR * sec))]


def tone(freq, sec, partials=(1.0,), amp=1.0):
    """A steady tone built from harmonics (partials[k] is the level of harmonic k+1)."""
    n = int(SR * sec)
    out = [0.0] * n
    for k, a in enumerate(partials, start=1):
        if freq * k >= SR / 2:
            break
        w = TAU * freq * k / SR
        for i in range(n):
            out[i] += amp * a * math.sin(w * i)
    return out


def _blep(t, dt):
    if t < dt:
        t /= dt
        return t + t - t * t - 1.0
    if t > 1.0 - dt:
        t = (t - 1.0) / dt
        return t * t + t + t + 1.0
    return 0.0


def saw(freq, sec, phase=0.0):
    """Band-limited sawtooth (PolyBLEP). `freq` may be a number or a function of the sample index."""
    n = int(SR * sec)
    out = [0.0] * n
    ph = phase
    for i in range(n):
        dt = (freq(i) if callable(freq) else freq) / SR
        out[i] = 2.0 * ph - 1.0 - _blep(ph, dt)
        ph += dt
        if ph >= 1.0:
            ph -= 1.0
    return out


def square(freq, sec):
    n = int(SR * sec)
    out = [0.0] * n
    ph = 0.0
    dt = freq / SR
    for i in range(n):
        v = 1.0 if ph < 0.5 else -1.0
        v += _blep(ph, dt)
        v -= _blep((ph + 0.5) % 1.0, dt)
        out[i] = v
        ph += dt
        if ph >= 1.0:
            ph -= 1.0
    return out


def lowpass(x, cutoff):
    """Gentle one-pole low-pass."""
    a = math.exp(-TAU * cutoff / SR)
    y = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        y = (1 - a) * v + a * y
        out[i] = y
    return out


def resonant_lowpass(x, cutoff, q):
    """State-variable low-pass (TPT form). `cutoff` may be a function of the sample index."""
    ic1 = ic2 = 0.0
    k = 1.0 / q
    out = [0.0] * len(x)
    for i, v0 in enumerate(x):
        fc = cutoff(i) if callable(cutoff) else cutoff
        g = math.tan(math.pi * min(fc, SR * 0.45) / SR)
        a1 = 1.0 / (1.0 + g * (g + k))
        a2 = g * a1
        a3 = g * a2
        v3 = v0 - ic2
        v1 = a1 * ic1 + a2 * v3
        v2 = ic2 + a2 * ic1 + a3 * v3
        ic1 = 2 * v1 - ic1
        ic2 = 2 * v2 - ic2
        out[i] = v2
    return out


def reverb(x, wet=0.35, room=0.84, damp=0.3, tail=1.6):
    """Small Schroeder reverb: four damped combs in parallel, two all-passes in series."""
    x = x + silence(tail)
    combs = [1557, 1617, 1491, 1422]
    acc = [0.0] * len(x)
    for d in combs:
        buf = [0.0] * d
        filt = 0.0
        j = 0
        for i, v in enumerate(x):
            y = buf[j]
            filt = y * (1 - damp) + filt * damp
            buf[j] = v + filt * room
            acc[i] += y
            j = (j + 1) % d
    for d in (225, 556):
        buf = [0.0] * d
        j = 0
        for i, v in enumerate(acc):
            b = buf[j]
            y = -v + b
            buf[j] = v + b * 0.5
            acc[i] = y
            j = (j + 1) % d
    return [(1 - wet) * v + wet * 0.25 * a for v, a in zip(x, acc)]


def envelope(x, attack=0.01, release=0.15):
    n = len(x)
    na, nr = int(SR * attack), int(SR * release)
    for i in range(min(na, n)):
        x[i] *= i / na
    for i in range(min(nr, n)):
        x[n - 1 - i] *= i / nr
    return x


def pluck_env(sec, decay=4.0):
    return [math.exp(-decay * i / SR) for i in range(int(SR * sec))]


def finish(x, rms_db=-18.0, peak_db=-1.0):
    """Normalise a whole clip: aim for a common loudness without clipping."""
    r = rms(x)
    p = max(abs(v) for v in x) or 1.0
    g = min(10 ** (rms_db / 20) / r if r else 1.0, 10 ** (peak_db / 20) / p)
    return fade(gain(x, g), 10)


def read_wav(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1 and w.getframerate() == SR, path
        raw = w.readframes(w.getnframes())
    return [v / 32768.0 for v in struct.unpack(f"<{len(raw) // 2}h", raw)]


def write_m4a(x, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "clip.wav")
        with wave.open(wav, "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(SR)
            w.writeframes(b"".join(struct.pack("<h", max(-32767, min(32767, int(v * 32767)))) for v in x))
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", "160000", wav, path], check=True)


# ------------------------------------------------- Your favourite EDM is full of beats

def supersaw(freq, sec, voices=7, spread=21, seed=7):
    rnd = random.Random(seed)
    cents = [spread * (2 * k / (voices - 1) - 1) for k in range(voices)]
    stack = mix(*[saw(freq * 2 ** (c / 1200), sec, rnd.random()) for c in cents])
    return envelope(lowpass(stack, 5000), 0.03, 0.25)


def edm_beats():
    a = fade(sine(440, 1.6, 0.5))
    b = fade(sine(444, 1.6, 0.5))
    both = fade(mix(sine(440, 5, 0.5), sine(444, 5, 0.5)))
    return concat(level(a), level(b), level(both))


def edm_supersaw():
    one = envelope(lowpass(saw(220, 2.2), 5000), 0.03, 0.25)
    return concat(level(one), level(supersaw(220, 3.6)))


def edm_detune_octaves():
    parts = []
    # Longer segments for the slow low notes, so each one has a few audible pulses.
    for f, sec in ((110, 4.8), (220, 3.4), (440, 2.6), (880, 2.2)):
        g = f * 2 ** (10 / 1200)
        parts.append(level(fade(mix(sine(f, sec, 0.5), sine(g, sec, 0.5)))))
    return concat(*parts, gap=0.35)


def kick(sec=0.5):
    n = int(SR * sec)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        t = i / SR
        f = 55 + 95 * math.exp(-t / 0.035)
        ph += TAU * f / SR
        out[i] = math.sin(ph) * math.exp(-t / 0.18)
    return out


def edm_kick_bass():
    def section(bass_f, sec=4.0):
        n = int(SR * sec)
        drums = [0.0] * n
        k = kick()
        for start in range(0, n, int(SR * 0.5)):
            for j, v in enumerate(k):
                if start + j < n:
                    drums[start + j] += v
        bass = tone(bass_f, sec, (1.0, 0.35, 0.15), 0.45)
        # A little saturation adds harmonics, so small speakers can hear the low end beat.
        return fade([math.tanh(1.6 * v) for v in mix(drums, bass)])

    return concat(level(section(52)), level(section(55)))


def edm_piano_fifth():
    organ = (1.0, 0.5, 0.35, 0.25, 0.18, 0.12)
    c = 261.63
    tempered = fade(mix(tone(c, 7, organ, 0.3), tone(392.00, 7, organ, 0.3)))
    pure = fade(mix(tone(c, 4, organ, 0.3), tone(c * 1.5, 4, organ, 0.3)))
    return concat(level(tempered), level(pure))


# ------------------------------------------------------------ Sample rate is resolution

def sweep_through_8k(filtered):
    """A tone sweeping 300 → 7700 Hz, captured at 8 kHz (Nyquist limit: 4 kHz)."""
    sec, f0, f1 = 6.0, 300.0, 7700.0
    n = int(SR * sec)
    out = [0.0] * n
    ph = 0.0
    for i in range(n):
        f = f0 + (f1 - f0) * i / n
        if filtered:
            amp = 1.0 if f < 3400 else max(0.0, math.cos((f - 3400) / 600 * math.pi / 2)) if f < 4000 else 0.0
            heard = f
        else:
            amp = 1.0
            heard = abs(((f + 4000) % 8000) - 4000)  # what an unfiltered 8 kHz recording plays back
        ph += TAU * heard / SR
        out[i] = 0.5 * amp * math.sin(ph)
    return fade(out, 30)


def sr_aliasing():
    return sweep_through_8k(filtered=False)


def sr_filtered():
    return sweep_through_8k(filtered=True)


def sr_bit_depth():
    phrase = []
    for f in (523.25, 659.25, 783.99, 1046.5, 783.99, 659.25):
        note = tone(f, 0.55, (1.0, 0.3, 0.1), 0.8)
        phrase += [v * e for v, e in zip(note, pluck_env(0.55, 5.0))]
    phrase = fade(phrase)
    steps = [(math.floor(v * 4) + 0.5) / 4 for v in phrase]  # 8 levels between -1 and 1
    steps = [max(-0.875, min(0.875, v)) for v in steps]
    dc = sum(steps) / len(steps)
    steps = fade([v - dc for v in steps])
    return concat(level(steps), level(phrase), gap=0.6)


def sr_speech():
    text = "Sample rate is resolution for sound."
    with tempfile.TemporaryDirectory() as tmp:
        aiff = os.path.join(tmp, "voice.aiff")
        full = os.path.join(tmp, "full.wav")
        low = os.path.join(tmp, "low.wav")
        back = os.path.join(tmp, "back.wav")
        subprocess.run(["say", "-o", aiff, text], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", aiff, full], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", full, low], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", low, back], check=True)
        a, b = read_wav(full), read_wav(back)
    return concat(level(fade(a)), level(fade(b)), gap=0.7)


# ------------------------------------------------------ Your audio plugins copied physics

def phys_waveforms():
    return concat(level(fade(sine(220, 1.6))), level(fade(square(220, 1.6))), level(fade(saw(220, 1.6))))


def phys_distance():
    melody = []
    for f in (440, 523.25, 659.25, 880, 659.25, 523.25, 440, 329.63):
        n = lowpass(saw(f, 0.3), 3500)
        melody += [v * e for v, e in zip(n, pluck_env(0.3, 7.0))]
    near = fade(melody)
    far = fade(reverb(lowpass(lowpass(melody, 900), 900), wet=0.5))
    return concat(level(near, 0.2), level(far, 0.09), gap=0.5)


def phys_resonance():
    rnd = random.Random(3)
    noise = [rnd.uniform(-1, 1) for _ in range(int(SR * 3.2))]
    sweep = lambda i: 150 * (3000 / 150) ** (i / len(noise))
    low_q = fade(resonant_lowpass(noise, sweep, 0.7))
    high_q = fade(resonant_lowpass(noise, sweep, 14))
    return concat(level(low_q), level(high_q))


def phys_detune():
    two = fade(mix(sine(440, 3.5, 0.5), sine(443, 3.5, 0.5)))
    return concat(level(two), level(supersaw(220, 3.0)))


def phys_doppler():
    # A siren on a car passing at 30 m/s, 8 m from the listener.
    sec, f0, c, v, d = 6.0, 650.0, 343.0, 30.0, 8.0
    n = int(SR * sec)
    siren = [0.0] * n
    ph = 0.0
    for i in range(n):
        x = v * (i / SR - sec / 2)
        r = math.hypot(x, d)
        f = f0 * c / (c + v * x / r)  # receding (x > 0) lowers the pitch
        ph += TAU * f / SR
        s = math.sin(ph) + 0.35 * math.sin(2 * ph) + 0.15 * math.sin(3 * ph)
        siren[i] = s * (d / r)
    # A Leslie horn: the same idea, spinning about 6.5 times a second.
    organ = (1.0, 0.6, 0.4, 0.25)
    m = int(SR * 4.0)
    leslie = [0.0] * m
    phases = [0.0, 0.0, 0.0]
    for i in range(m):
        t = i / SR
        wob = math.sin(TAU * 6.5 * t)
        s = 0.0
        for k, base in enumerate((261.63, 329.63, 392.0)):
            phases[k] += TAU * base * (1 + 0.003 * wob) / SR
            s += sum(a * math.sin((h + 1) * phases[k]) for h, a in enumerate(organ))
        leslie[i] = s * (1 + 0.35 * math.cos(TAU * 6.5 * t))
    return concat(level(fade(siren, 40)), level(fade(leslie)), gap=0.6)


def phys_karplus():
    rnd = random.Random(11)
    out = []
    for f in (220, 261.63, 329.63, 440, 329.63, 261.63):
        size = int(round(SR / f))
        buf = [rnd.uniform(-1, 1) for _ in range(size)]
        note = [0.0] * int(SR * 0.9)
        for i in range(len(note)):
            j = i % size
            note[i] = buf[j]
            buf[j] = 0.996 * 0.5 * (buf[j] + buf[(j + 1) % size])
        out += note
    return fade(out)


def phys_drift():
    chord = (220, 261.63, 329.63)
    steady = fade(lowpass(mix(*[saw(f, 3.0) for f in chord]), 2500))
    rnd = random.Random(5)
    voices = []
    for f in chord:
        n = int(SR * 4.0)
        walk, x = [], 0.0
        for _ in range(n):
            x = 0.9995 * x + rnd.gauss(0, 0.06)  # slow random walk, in cents
            walk.append(x)
        smooth = lowpass(walk, 3)
        voices.append(saw(lambda i, f=f, s=smooth: f * 2 ** (max(-15, min(15, s[i])) / 1200), 4.0))
    drifting = fade(lowpass(mix(*voices), 2500))
    return concat(level(steady), level(drifting))


def phys_chaos_lfo():
    pad = mix(*[saw(f, 10.0, k / 3) for k, f in enumerate((110, 165, 220))])
    regular_part = pad[: int(SR * 4)]
    chaotic_part = pad[int(SR * 4):]
    regular = resonant_lowpass(regular_part, lambda i: 450 * 2 ** (1.6 * math.sin(TAU * 0.5 * i / SR)), 3)
    # Lorenz system, slowed down to a musical rate; its x drives the filter.
    x, y, z = 1.0, 1.0, 1.0
    dt = 0.6 / SR
    lfo = []
    for _ in range(len(chaotic_part)):
        for _ in range(4):
            h = dt
            x, y, z = x + h * 10 * (y - x), y + h * (x * (28 - z) - y), z + h * (x * y - 8 / 3 * z)
        lfo.append(max(-1.0, min(1.0, x / 18)))
    chaotic = resonant_lowpass(chaotic_part, lambda i: 450 * 2 ** (1.6 * lfo[i]), 3)
    return concat(level(fade(regular)), level(fade(chaotic)))


# ------------------------------------------------------------------------- the clips

CLIPS = {
    "your-favourite-edm-is-full-of-beats": {
        "beats-440-444": edm_beats,
        "supersaw": edm_supersaw,
        "detune-octaves": edm_detune_octaves,
        "kick-and-bass": edm_kick_bass,
        "tempered-fifth": edm_piano_fifth,
    },
    "sample-rate-is-resolution": {
        "aliasing-sweep": sr_aliasing,
        "filtered-sweep": sr_filtered,
        "bit-depth": sr_bit_depth,
        "speech-16k": sr_speech,
    },
    "physics-did-it-first": {
        "waveforms": phys_waveforms,
        "near-and-far": phys_distance,
        "resonance-q": phys_resonance,
        "detune": phys_detune,
        "doppler-and-leslie": phys_doppler,
        "plucked-string": phys_karplus,
        "drift": phys_drift,
        "chaos-lfo": phys_chaos_lfo,
    },
}


def main(argv):
    only = argv[1] if len(argv) > 1 else ""
    for slug, clips in CLIPS.items():
        for name, make in clips.items():
            if only and only not in name:
                continue
            path = os.path.join(OUT, slug, f"{name}.m4a")
            samples = finish(make())
            write_m4a(samples, path)
            print(f"{path}  {len(samples) / SR:4.1f}s  {os.path.getsize(path) // 1024} KB")


if __name__ == "__main__":
    main(sys.argv)
