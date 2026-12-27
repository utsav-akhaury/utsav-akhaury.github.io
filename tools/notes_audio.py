#!/usr/bin/env python3
"""Generate the "Hear this" clips for Notes topics.

Nearly everything is synthesised in plain Python (standard library only), then encoded
to AAC (.m4a) with macOS's built-in `afconvert`. The acoustic guitar (pluck) and the
singer (sing) are real: they are played from the recordings that GarageBand and Logic
install on a Mac (see "real instruments"). Speech comes from `say` (the US English
voice in VOICE); the MP3 demos round-trip through ffmpeg (LAME).
Output: assets/audio/notes/<slug>/<name>.m4a for a clip that plays as one sound.
A clip with part labels is published only as its parts, <name>.1.m4a, <name>.2.m4a …
(one button each, under a lead line: its label), never as one long file. Keep a
clip whole when its idea is the flow (a progression resolving, a call and its
answer); split it when each part stands on its own (overtones, modes, dry vs wet).
The CLIPS table at the bottom is the single list of clips: slide, name, label and
part labels. Levels: each clip gets one gain (its parts share it) for -14 LUFS on a
plain meter (-11 as heard on two speakers; see TARGET_LUFS), true peak under -1.1 dBTP
in the encoded file, with up to 3 dB of limiting except on the dynamics and transient
demos (NO_LIMITER). A clip marked from_film was made for its topic's narrated video: its
finished files are kept as they are. Run from the repo root:

    python3 tools/notes_audio.py                    # all clips, in parallel
    python3 tools/notes_audio.py negative-harmony   # one topic (or any clip-name match); several allowed
    python3 tools/notes_audio.py --front-matter     # rewrite each topic's `sounds:` list
"""

import functools
import glob
import math
import operator
import os
import random
import re
import struct
import subprocess
import sys
import tempfile
import wave
from array import array
from collections import deque
from concurrent.futures import ProcessPoolExecutor

SR = 44100
OUT = os.path.join("assets", "audio", "notes")
TAU = 2 * math.pi
VOICE = "Samantha"  # standard American English, installed on every Mac


# ---------------------------------------------------------------- building blocks

class Seq(list):
    """Samples that remember the pieces they were joined from (`parts`), so each piece can
    also be written on its own, for the chips under a clip's button. concat() and chords()
    make these; gain(), level(), fade() and pad_to() keep them; anything that reshapes the
    sound (mix, filters, effects) returns a plain list, which has no parts."""
    parts = ()


def _keep(src, out, scale=None):
    """`out` is `src` with every sample scaled (or padded): carry the parts over."""
    ps = getattr(src, "parts", ())
    if not ps:
        return out
    out = Seq(out)
    out.parts = tuple(gain(p, scale) for p in ps) if scale is not None else ps
    return out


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
    return _keep(x, [v * g for v in x], g)


def rms(x):
    return math.sqrt(sum(v * v for v in x) / max(1, len(x)))


def level(x, target=0.2):
    """Scale a segment to a target RMS so compared sounds play at the same loudness."""
    r = rms(x)
    return gain(x, target / r) if r > 0 else x


def concat(*parts, gap=0.4):
    out = Seq()
    for i, p in enumerate(parts):
        if i:
            out += silence(gap)
        out += p
    out.parts = parts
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


# Loudness. Every clip is set to TARGET_LUFS as heard: the page plays a mono file on both
# speakers, which BS.1770 counts as 3 dB louder than the one channel a meter reads by
# default, so a mono clip reads -14 LUFS on a plain meter and a stereo one reads -11.
# The published file's true peak stays under CEILING_DBTP (checked after AAC encoding,
# which adds its own overshoot). Reaching the target may take up to LIMIT_DB of peak
# limiting; past that the clip stays quieter. The demos whose peaks are the point get none.
TARGET_LUFS = -11.0
CEILING_DBTP = -1.1
LIMIT_DB = 3.0
NO_LIMITER = {"dither", "ear-delay"}


def meter(paths):
    """(Integrated loudness as heard in LUFS, true peak in dBTP) of audio files played one
    after another, by ffmpeg's EBU R128 meter (a mono file counts as dual mono)."""
    ins = [a for p in paths for a in ("-i", p)]
    chain = "ebur128=peak=true:dualmono=true"
    if len(paths) > 1:
        flt = ["-filter_complex", "".join(f"[{k}:a]" for k in range(len(paths)))
               + f"concat=n={len(paths)}:v=0:a=1,{chain}"]
    else:
        flt = ["-af", chain]
    err = subprocess.run(["ffmpeg", "-nostats", "-hide_banner", *ins, *flt, "-f", "null", "-"],
                         capture_output=True, text=True, check=True).stderr
    summary = err[err.rindex("Summary:"):]
    i = re.search(r"I:\s+(-?[\d.]+|-inf) LUFS", summary).group(1)
    tp = re.search(r"Peak:\s+(-?[\d.]+|-inf) dBFS", summary).group(1)
    return float(i), float(tp)


def _chans(x):
    return list(x) if isinstance(x, tuple) else [x]


def meter_samples(clips):
    """meter() for samples: they're written at a safe level, measured, and scaled back."""
    peak = max(abs(v) for x in clips for c in _chans(x) for v in c) or 1.0
    s = 0.5 / peak
    with tempfile.TemporaryDirectory() as tmp:
        paths = []
        for k, x in enumerate(clips):
            paths.append(os.path.join(tmp, f"{k}.wav"))
            write_wav(tuple(gain(c, s) for c in x) if isinstance(x, tuple) else gain(x, s), paths[-1])
        i, tp = meter(paths)
    d = 20 * math.log10(s)
    return i - d, tp - d


def _sliding_min(x, r):
    """min(x[i - r : i + r + 1]) for every i."""
    out, q, n = [0.0] * len(x), deque(), len(x)
    for j in range(n + r):
        if j < n:
            while q and x[q[-1]] >= x[j]:
                q.pop()
            q.append(j)
        i = j - r
        if i >= 0:
            while q[0] < i - r:
                q.popleft()
            out[i] = x[q[0]]
    return out


_ISP_TAPS = 8  # half-width of the interpolator that finds peaks between samples
_ISP = [[(math.sin(math.pi * t) / (math.pi * t) if t else 1.0) * 0.5 * (1 + math.cos(math.pi * t / (_ISP_TAPS + 0.5)))
         for t in (f - j for j in range(-_ISP_TAPS + 1, _ISP_TAPS + 1))] for f in (0.25, 0.5, 0.75)]


def limit(x, ceiling, lookahead_ms=1.5, release_ms=60):
    """True-peak limiter: the gain eases down just before the waveform would pass `ceiling`
    (linear), including the peaks a bright sound makes between samples (found at 4x), and
    recovers over `release_ms`. Stereo pairs share one gain."""
    chans = _chans(x)
    n = max(len(c) for c in chans)
    need = [1.0] * n
    reach = max(sum(map(abs, h)) for h in _ISP)  # the most an in-between value can be, per unit of its taps
    for c in chans:
        m = len(c)
        # Loudest sample within the interpolator's reach: where that can't make it past the
        # ceiling, nothing between samples can either.
        wmax = [-v for v in _sliding_min([-abs(v) for v in c], _ISP_TAPS)]
        for i, v in enumerate(c):
            if abs(v) > ceiling:
                need[i] = min(need[i], ceiling / abs(v))
            if i + 1 < m and wmax[i] * reach > ceiling:
                lo = i - _ISP_TAPS + 1
                for h in _ISP:
                    s = sum(c[lo + k] * w for k, w in enumerate(h) if 0 <= lo + k < m)
                    if abs(s) > ceiling:
                        g = ceiling / abs(s)
                        need[i], need[i + 1] = min(need[i], g), min(need[i + 1], g)
    r = max(1, int(SR * lookahead_ms / 1000))
    # Each sample's window minimum, averaged over the same window: it ramps instead of
    # stepping, and is never above what any sample in reach needs.
    m = _sliding_min(need, r)
    avg, acc = [0.0] * n, 0.0
    for i in range(n + r):
        if i < n:
            acc += m[i]
        if i - 2 * r - 1 >= 0:
            acc -= m[i - 2 * r - 1]
        k = i - r
        if k >= 0:
            lo, hi = max(0, k - r), min(n - 1, k + r)
            avg[k] = acc / (hi - lo + 1)
    a, g, out = 1 - math.exp(-1 / (SR * release_ms / 1000)), 1.0, [0.0] * n
    for i in range(n):
        g = min(avg[i], g + a * (1 - g))
        out[i] = g
    chans = [[v * out[i] for i, v in enumerate(c)] for c in chans]
    return tuple(chans) if isinstance(x, tuple) else chans[0]


def finish(x, g):
    """A whole clip at gain `g`, its two ends softened."""
    if isinstance(x, tuple):
        n = max(len(x[0]), len(x[1]))
        return tuple(fade([v * g for v in c] + [0.0] * (n - len(c)), 10) for c in x)
    return fade([v * g for v in x], 10)


def finish_part(x, g, floor_db=-70.0):
    """One chip's clip at the clip's shared gain `g`: a breath of silence first, trailing
    silence trimmed, a short fade at the end."""
    chans = _chans(x)
    n = max(len(c) for c in chans)
    chans = [silence(0.02) + [v * g for v in c] + [0.0] * (n - len(c)) for c in chans]
    floor, m = 10 ** (floor_db / 20), len(chans[0])
    last = next((i for i in range(m - 1, -1, -1) if any(abs(c[i]) > floor for c in chans)), m - 1)
    end = min(m, last + int(SR * 0.15))
    chans = [fade_out(c[:end], 10) for c in chans]
    return tuple(chans) if isinstance(x, tuple) else chans[0]


def fade_out(x, ms=10):
    k = min(int(SR * ms / 1000), len(x) // 2)
    for i in range(k):
        x[-1 - i] *= i / k
    return x


def read_wav(path):
    with wave.open(path) as w:
        assert w.getsampwidth() == 2 and w.getnchannels() == 1 and w.getframerate() == SR, path
        raw = w.readframes(w.getnframes())
    return [v / 32768.0 for v in struct.unpack(f"<{len(raw) // 2}h", raw)]


def _s16(v):
    return max(-32767, min(32767, int(v * 32767)))


def write_wav(x, path):
    """16-bit WAV at SR; `x` is a list (mono) or an (L, R) pair (stereo)."""
    with wave.open(path, "wb") as w:
        w.setsampwidth(2)
        w.setframerate(SR)
        if isinstance(x, tuple):
            w.setnchannels(2)
            w.writeframes(b"".join(struct.pack("<hh", _s16(a), _s16(b)) for a, b in zip(*x)))
        else:
            w.setnchannels(1)
            w.writeframes(b"".join(struct.pack("<h", _s16(v)) for v in x))


def write_m4a(x, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        wav = os.path.join(tmp, "clip.wav")
        write_wav(x, wav)
        rate = "192000" if isinstance(x, tuple) else "160000"
        subprocess.run(["afconvert", "-f", "m4af", "-d", "aac", "-b", rate, wav, path], check=True)


# ------------------------------------------------------------ more building blocks
# Added for the rest of the topics.

def white(sec, seed=1, amp=1.0):
    rnd = random.Random(seed)
    return [amp * rnd.uniform(-1, 1) for _ in range(int(SR * sec))]


def place(track, clip, t, g=1.0):
    """Mix `clip` into `track` from `t` seconds on; the track grows as needed."""
    start = int(round(t * SR))
    end = start + len(clip)
    if end > len(track):
        track.extend([0.0] * (end - len(track)))
    for j, v in enumerate(clip):
        track[start + j] += g * v
    return track


def pad_to(x, sec):
    n = int(round(SR * sec))
    out = x[:n] + [0.0] * max(0, n - len(x))
    return _keep(x, out) if n >= len(x) else out  # cutting it short would cut the last part


def trim(x, floor=0.003):
    idx = [i for i, v in enumerate(x) if abs(v) > floor]
    return x[idx[0]: idx[-1] + 1] if idx else x


def _coefs(kind, f, q=0.7071, gain_db=0.0):
    """RBJ cookbook biquad coefficients, normalised: (b0, b1, b2, a1, a2)."""
    w0 = TAU * min(max(f, 1.0), SR * 0.49) / SR
    cw, sw = math.cos(w0), math.sin(w0)
    alpha = sw / (2 * q)
    A = 10 ** (gain_db / 40)
    if kind == "lp":
        b, a = ((1 - cw) / 2, 1 - cw, (1 - cw) / 2), (1 + alpha, -2 * cw, 1 - alpha)
    elif kind == "hp":
        b, a = ((1 + cw) / 2, -(1 + cw), (1 + cw) / 2), (1 + alpha, -2 * cw, 1 - alpha)
    elif kind == "bp":  # 0 dB at the centre
        b, a = (alpha, 0.0, -alpha), (1 + alpha, -2 * cw, 1 - alpha)
    elif kind == "peak":
        b, a = (1 + alpha * A, -2 * cw, 1 - alpha * A), (1 + alpha / A, -2 * cw, 1 - alpha / A)
    elif kind in ("lowshelf", "highshelf"):
        s = math.sqrt(2 * A) * sw  # shelf slope 1
        if kind == "lowshelf":
            b = (A * ((A + 1) - (A - 1) * cw + s), 2 * A * ((A - 1) - (A + 1) * cw), A * ((A + 1) - (A - 1) * cw - s))
            a = ((A + 1) + (A - 1) * cw + s, -2 * ((A - 1) + (A + 1) * cw), (A + 1) + (A - 1) * cw - s)
        else:
            b = (A * ((A + 1) + (A - 1) * cw + s), -2 * A * ((A - 1) + (A + 1) * cw), A * ((A + 1) + (A - 1) * cw - s))
            a = ((A + 1) - (A - 1) * cw + s, 2 * ((A - 1) - (A + 1) * cw), (A + 1) - (A - 1) * cw - s)
    else:
        raise ValueError(kind)
    return b[0] / a[0], b[1] / a[0], b[2] / a[0], a[1] / a[0], a[2] / a[0]


def biquad(x, kind, f, q=0.7071, gain_db=0.0):
    b0, b1, b2, a1, a2 = _coefs(kind, f, q, gain_db)
    z1 = z2 = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        y = b0 * v + z1
        z1 = b1 * v - a1 * y + z2
        z2 = b2 * v - a2 * y
        out[i] = y
    return out


def lp(x, f, q=0.7071):
    return biquad(x, "lp", f, q)


def hp(x, f, q=0.7071):
    return biquad(x, "hp", f, q)


def bp(x, f, q=1.0):
    return biquad(x, "bp", f, q)


def lp4(x, f):
    """24 dB/octave low-pass: a steep 'blur'."""
    return lp(lp(x, f, 0.54), f, 1.31)


def hp4(x, f):
    return hp(hp(x, f, 0.54), f, 1.31)


def sweep_filter(x, kind, freq, q, block=32):
    """A biquad whose frequency freq(i) and q(i) move over time (new coefficients every block)."""
    out = [0.0] * len(x)
    z1 = z2 = 0.0
    for s in range(0, len(x), block):
        b0, b1, b2, a1, a2 = _coefs(kind, freq(s), q(s) if callable(q) else q)
        for i in range(s, min(s + block, len(x))):
            v = x[i]
            y = b0 * v + z1
            z1 = b1 * v - a1 * y + z2
            z2 = b2 * v - a2 * y
            out[i] = y
    return out


def follower(x, attack=0.005, release=0.1):
    """Envelope follower: how loud the signal is right now."""
    ga, gr = math.exp(-1 / (SR * attack)), math.exp(-1 / (SR * release))
    env = 0.0
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        a = abs(v)
        g = ga if a > env else gr
        env = g * env + (1 - g) * a
        out[i] = env
    return out


def duck_curve(n, hits, depth=0.85, attack=0.004, release=0.2):
    """A gain that dips to (1 - depth) at each hit time (seconds), then recovers."""
    g = [1.0] * n
    span = int(SR * (attack + release * 5))
    for t in hits:
        s = int(t * SR)
        for j in range(span):
            i = s + j
            if i >= n:
                break
            tt = j / SR
            d = depth * tt / attack if tt < attack else depth * math.exp(-(tt - attack) / release)
            g[i] = min(g[i], 1.0 - d)
    return g


def times(x, g):
    return [a * b for a, b in zip(x, g)]


def vary_speed(x, speed):
    """Play back like tape at speed(i) (1 = normal, 0.5 = half speed, an octave down)."""
    out = []
    pos, i, end = 0.0, 0, len(x) - 1
    while pos < end:
        k = int(pos)
        f = pos - k
        out.append(x[k] * (1 - f) + x[k + 1] * f)
        s = speed(i) if callable(speed) else speed
        if s <= 1e-4:
            break
        pos += s
        i += 1
    return out


def quantize(x, step, dither=False, seed=2):
    """Round every sample to a grid of `step`; dither adds a little noise first (TPDF)."""
    rnd = random.Random(seed)
    out = [0.0] * len(x)
    for i, v in enumerate(x):
        if dither:
            v += (rnd.random() - rnd.random()) * step
        out[i] = round(v / step) * step
    return out


def speak(text, rate=None):
    """Speech from macOS `say` in VOICE, trimmed of silence at both ends."""
    with tempfile.TemporaryDirectory() as tmp:
        aiff, wav = os.path.join(tmp, "v.aiff"), os.path.join(tmp, "v.wav")
        cmd = ["say", "-v", VOICE, "-o", aiff] + (["-r", str(rate)] if rate else [])
        subprocess.run(cmd + [text], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", aiff, wav], check=True)
        return trim(read_wav(wav))


def mp3_roundtrip(x, kbps):
    """Encode to MP3 at `kbps` with LAME (through ffmpeg) and decode again."""
    with tempfile.TemporaryDirectory() as tmp:
        src, mp3, dec = (os.path.join(tmp, f) for f in ("in.wav", "x.mp3", "out.wav"))
        write_wav(x, src)
        quiet = ["ffmpeg", "-loglevel", "error", "-y"]
        subprocess.run(quiet + ["-i", src, "-c:a", "libmp3lame", "-b:a", f"{kbps}k", mp3], check=True)
        subprocess.run(quiet + ["-i", mp3, "-ar", str(SR), "-ac", "1", "-c:a", "pcm_s16le", dec], check=True)
        return read_wav(dec)


# Stereo is an (L, R) pair of equal-length lists.

def pan(x, p):
    """Constant-power pan: p = -1 (left) … 0 (centre) … 1 (right)."""
    th = (p + 1) * math.pi / 4
    cl, cr = math.cos(th), math.sin(th)
    return ([v * cl for v in x], [v * cr for v in x])


def smix(*pairs):
    return (mix(*[p[0] for p in pairs]), mix(*[p[1] for p in pairs]))


def sconcat(*pairs, gap=0.4):
    return (concat(*[p[0] for p in pairs], gap=gap), concat(*[p[1] for p in pairs], gap=gap))


def slevel(pair, target=0.2):
    L, R = pair
    r = math.sqrt((sum(v * v for v in L) + sum(v * v for v in R)) / (2 * max(1, len(L))))
    return (gain(L, target / r), gain(R, target / r)) if r else pair


def sfade(pair, ms=15):
    return tuple(_keep(c, fade(list(c), ms)) for c in pair)


# ------------------------------------------------------------------- instruments

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def hz(name):
    """'C4' = middle C, 'Eb3', 'F#2', 'Cb4' (= B3)."""
    m = re.fullmatch(r"([A-G])(#{0,2}|b{0,2})(-?\d)", name)
    if not m:
        raise ValueError(f"bad note name {name!r}")
    letter, acc, octave = m.groups()
    midi = 12 * (int(octave) + 1) + NOTE[letter] + acc.count("#") - acc.count("b")
    return 440.0 * 2 ** ((midi - 69) / 12)


def _damped(out, a, w, r, n):
    """Adds a * r^i * sin(w i) to out[0:n] (a decaying partial, by recursion)."""
    c1, c2 = 2 * r * math.cos(w), r * r
    y2, y1 = 0.0, r * math.sin(w)
    for i in range(1, n):
        out[i] += a * y1
        y2, y1 = y1, c1 * y1 - c2 * y2


@functools.lru_cache(maxsize=2048)
def _keys(f, dur, vel, tail):
    n_hold = int(SR * dur)
    n = n_hold + int(SR * tail)
    out = [0.0] * n
    norm = (f / 261.63) ** 0.3
    for k in range(1, 9):
        fk = f * k * math.sqrt(1 + 0.0004 * k * k)  # a stiff string: upper partials slightly sharp
        if fk >= SR * 0.45:
            break
        decay = (0.7 + 0.65 * k) * norm  # higher partials and higher notes fade sooner
        _damped(out, vel * k ** -1.5 * (0.6 + 0.4 * vel) ** (k - 1), TAU * fk / SR, math.exp(-decay / SR), n)
    att = int(SR * 0.004)
    for i in range(min(att, n)):
        out[i] *= i / att
    rel, g = math.exp(-1 / (SR * 0.07)), 1.0
    for i in range(n_hold, n):
        g *= rel
        out[i] *= g
    return tuple(out)


def keys(f, dur, vel=0.6, tail=0.3):
    """A soft piano-like note held for `dur` seconds, then let go."""
    return list(_keys(round(f, 3), round(dur, 4), round(vel, 3), round(tail, 3)))


@functools.lru_cache(maxsize=2048)
def _doubling(f, dur, vel, tail):
    """keys()'s note one and two octaves up, softly, as the films play it (`played` in the
    animating-carousels skill). A phone speaker has next to nothing below 500 Hz; without
    this a chord is a short ping there. What is high already needs no doubling."""
    n_hold = int(SR * dur)
    n = n_hold + int(SR * tail)
    out = [0.0] * n
    norm = (f / 261.63) ** 0.3
    for m, db in ((2, -7), (4, -11)):
        g = 10 ** (db / 20) * min(1.0, max(0.0, math.log2(2400 / (f * m))))
        if g <= 0:
            continue
        for k in (1, 2, 3):
            fk = f * m * k * math.sqrt(1 + 0.0004 * k * k)
            a = g * vel * k ** -1.5 * (0.6 + 0.4 * vel) ** (k - 1)
            _damped(out, a, TAU * fk / SR, math.exp(-(0.7 + 0.65 * k) * norm / SR), n)
    att = int(SR * 0.004)
    for i in range(min(att, n)):
        out[i] *= i / att
    for i in range(n_hold, n):
        out[i] *= math.exp(-(i - n_hold + 1) / (SR * 0.07))
    return tuple(out)


def piano(f, dur, vel=0.6, tail=0.3):
    """The site's piano note: keys() plus its soft octave doubling, so it carries on a phone.
    The films call keys() and add the same doubling themselves, so keys() stays bare."""
    args = (round(f, 3), round(dur, 4), round(vel, 3), round(tail, 3))
    return [a + b for a, b in zip(_keys(*args), _doubling(*args))]


def bass(f, dur, vel=0.8):
    """A round bass note: low harmonics, a quick pluck, a little grit so small speakers hear it."""
    x = tone(f, dur + 0.06, (1.0, 0.55, 0.3, 0.15, 0.08), vel)
    n = len(x)
    for i in range(n):
        t = i / SR
        e = min(1.0, t / 0.004) * (0.55 + 0.45 * math.exp(-t / 0.18))
        if t > dur:
            e *= math.exp(-(t - dur) / 0.02)
        x[i] = math.tanh(1.4 * x[i] * e)
    return x


# ---------------------------------------------------------------- real instruments
# An acoustic guitar and two singers on "aah", from the sound library that GarageBand and Logic
# download to a Mac (Sound Library > Download All). Its licence covers music we make with the
# recordings, not the recordings: a clip always plays a tune or an exercise of our own, and no
# sample goes into this repo. Notes are MIDI numbers (60 = middle C, which the library calls C3).
LIBRARY = "/Library/Application Support/Logic"
GUITAR = LIBRARY + "/EXS Factory Samples/07 Guitars/02 Acoustic Guitars/Acoustic Guitar_consolidated.caf"
GUITAR_AT = {  # at which sample of that one long recording each note is plucked
    40: 6403072, 43: 7410688, 45: 9254912, 47: 8279040, 48: 19558400, 50: 8782848, 52: 7873536,
    55: 10258432, 57: 12933120, 59: 14830592, 60: 15330304, 62: 13373440, 64: 17837056, 65: 18466816,
    67: 16222208, 69: 14123008, 71: 17416192, 74: 14492672, 76: 18042880, 79: 16997376, 83: 16695296,
}
SINGER = LIBRARY + "/Alchemy Samples/Vocals/Solo Vocals/Sustain/Amanda Sustain/Amanda Aa/Amanda Aa {}.wav"
SINGER_AT = {  # her steadiest take of each note, all of them held for many seconds
    53: "2 F2", 57: "2 A2", 60: "1 C3", 64: "3 E3", 67: "2 G3", 71: "2 B3", 74: "1 D4", 77: "2 F4", 79: "3 G4",
}
SHORT = LIBRARY + "/Alchemy Samples/Vocals/Solo Vocals/Staccato/Eleanor Staccato/Eleanor Stacc Aa/Eleanor Stacc Aa {}.wav"
SHORT_AT = {55: "1 G2", 58: "1 A#2", 61: "3 C#3", 64: "3 E3", 67: "3 G3", 70: "3 A#3", 73: "2 C#4", 76: "3 E4", 79: "1 G4"}


@functools.lru_cache(maxsize=None)
def tape(path, start=0, sec=6.0):
    """`sec` seconds of a recording from sample `start` on, in mono, with a little silence around it."""
    if not os.path.exists(path):
        raise FileNotFoundError(f"{path} is missing: in GarageBand, choose Sound Library > Download All")
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start / SR:.6f}", "-t", f"{sec:.6f}", "-i", path,
                          "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    edge = array("f", bytes(4 * EDGE))
    return edge + array("f", raw) + edge


EDGE = 8  # half the width of the interpolator in read(), and the silence tape() puts at both ends
_BETWEEN = [[(math.sin(math.pi * t) / (math.pi * t) if t else 1.0) * 0.5 * (1 + math.cos(math.pi * t / (EDGE + 0.5)))
             for t in (f / 512 - j for j in range(-EDGE + 1, EDGE + 1))] for f in range(512)]


def read(x, at):
    """A tape at the positions `at`, which may lie between samples: faster is higher, as with real tape."""
    out = []
    for p in at:
        i = int(p)
        out.append(sum(map(operator.mul, x[i + 1:i + 1 + 2 * EDGE], _BETWEEN[int((p - i) * 512)])))
    return out


def pitch_at(x, i, near, win=0.06, reach=1.06):
    """The pitch of a tape around sample i, known to be close to `near` Hz: where it repeats itself best."""
    n = int(SR * win)
    a = x[i:i + n]
    first = int(SR / near / reach) - 1
    score = []
    for lag in range(first, int(SR / near * reach) + 3):
        b = x[i + lag:i + lag + n]
        score.append(sum(map(operator.mul, a, b)) / math.sqrt(sum(map(operator.mul, b, b)) + 1e-12))
    k = max(range(1, len(score) - 1), key=score.__getitem__)
    lo, mid, hi = score[k - 1:k + 2]
    return SR / (first + k + (lo - hi) / (2 * (lo - 2 * mid + hi) or 1))


def nearest(table, f, last=None):
    """The recorded note closest to f; the last one again, if that is no further than a whole step."""
    step = lambda m: abs(m - 69 - 12 * math.log2(f / 440))
    return last if last is not None and step(last) <= 2.05 else min(table, key=step)


@functools.lru_cache(maxsize=None)
def _plucked(note):
    """A recorded guitar note: the tape, its exact pitch, and how loud it is. Some were picked much
    harder than the rest; `limit` evens out those first milliseconds."""
    near = 440 * 2 ** ((note - 69) / 12)
    x = tape(GUITAR, GUITAR_AT[note], 3.4)  # after that comes the next note
    x = array("f", limit(x, 4.5 * rms(x[: int(0.4 * SR)])))
    return x, pitch_at(x, int(0.2 * SR), near, win=max(0.1, 12 / near)), rms(x[: int(0.4 * SR)])


def pluck(f, dur, seed=1, note=None):
    """A note on the acoustic guitar: the nearest recorded one, or `note`, tuned to exactly `f`. `seed`
    makes one note a touch louder than the next, as fingers do."""
    x, pitch, loud = _plucked(note or nearest(GUITAR_AT, f))
    speed = f / pitch
    g = 0.15 / loud * 10 ** (random.Random(seed).uniform(-1, 1) / 20)
    n = min(int(SR * dur), int((len(x) - 4 * EDGE) / speed))
    return envelope([g * v for v in read(x, (i * speed for i in range(n)))], 0, min(0.06, dur / 5))


def synth(f, dur, cutoff=2500, attack=0.01, release=0.15):
    """A plain saw synth through a low-pass."""
    x = lowpass(lowpass(saw(f, dur + release), cutoff), cutoff)
    for i in range(len(x)):
        t = i / SR
        e = min(1.0, t / attack) if attack else 1.0
        if t > dur:
            e *= max(0.0, 1 - (t - dur) / release)
        x[i] *= e
    return x


def pad(freqs, dur, cutoff=1800, attack=0.4, release=0.8, detune=9, seed=3):
    """A soft pad: three slightly detuned saws per note, darkened."""
    rnd = random.Random(seed)
    voices = [saw(f * 2 ** (c / 1200), dur + release, rnd.random()) for f in freqs for c in (-detune, 0, detune)]
    return envelope(lowpass(lowpass(mix(*voices), cutoff), cutoff), attack, release)


def organ(f, dur, amp=0.3, attack=0.03, release=0.2):
    return envelope(tone(f, dur + release, (1.0, 0.45, 0.25, 0.12, 0.06), amp), attack, release)


def drone(root_hz, dur, amp=0.12):
    """A soft root-and-fifth drone that tells the ear where home is."""
    return mix(organ(root_hz, dur, amp, 0.25, 0.5), organ(root_hz * 1.5, dur, amp * 0.6, 0.25, 0.5))


def bell(f, dur=1.6, amp=0.5):
    out = [0.0] * int(SR * dur)
    for ratio, a, d in ((1.0, 1.0, 1.4), (2.76, 0.5, 2.8), (5.4, 0.25, 5.0), (8.9, 0.12, 8.0)):
        _damped(out, amp * a, TAU * f * ratio / SR, math.exp(-d / SR), len(out))
    return out


VOWELS = {  # (formant Hz, bandwidth Hz, level) for a generic voice
    "a": ((800, 80, 1.0), (1150, 90, 0.5), (2900, 120, 0.25), (3900, 130, 0.1)),
    "e": ((400, 70, 1.0), (1700, 90, 0.4), (2600, 120, 0.25), (3300, 130, 0.1)),
    "i": ((300, 60, 1.0), (2300, 100, 0.3), (3000, 120, 0.2), (3600, 130, 0.1)),
    "o": ((450, 70, 1.0), (800, 80, 0.45), (2830, 100, 0.1), (3500, 130, 0.05)),
    "u": ((325, 50, 1.0), (700, 60, 0.25), (2530, 170, 0.06), (3500, 180, 0.03)),
}


def pitch_curve(notes, glide=0.05, vibrato=0.3, rate=5.5):
    """Frequency per sample for [(Hz, seconds), …]: short glides between notes and a
    vibrato (in semitones) that fades in after each onset."""
    out = []
    prev = notes[0][0]
    g = max(1, int(SR * glide)) if glide else 0
    for f, d in notes:
        for j in range(int(SR * d)):
            base = prev * (f / prev) ** min(1.0, j / g) if g else f
            depth = vibrato * min(1.0, max(0.0, (j / SR - 0.12) / 0.3))
            out.append(base * 2 ** (depth * math.sin(TAU * rate * j / SR) / 12))
        prev = f
    return out


@functools.lru_cache(maxsize=None)
def _sung(note):
    """A held note of the singer: the tape, its pitch every 10 ms, and its level."""
    near = 440 * 2 ** ((note - 69) / 12)
    x = tape(SINGER.format(SINGER_AT[note]))
    track = [pitch_at(x, int(k * SR / 100), near, win=0.03, reach=1.04) for k in range(540)]
    for k in range(12):  # while the note starts, the pitch cannot be measured well
        track[k] = track[12]
    return x, [sum(track[max(0, k - 1):k + 2]) / len(track[max(0, k - 1):k + 2]) for k in range(540)], rms(x[SR // 3:3 * SR])


def _breaths(notes):
    """Which notes start with a new breath: the first, and later each leap up once two seconds are sung."""
    out, since = [True], notes[0][1]
    for (f0, _), (f, d) in zip(notes, notes[1:]):
        out.append(since >= 1.9 and f > 1.12 * f0)
        since = d if out[-1] else since + d
    return out


def human_curve(notes, vibrato=0.3, glide=0.06):
    """pitch_curve the way a person sings it (Hz for every sample): the glides are round and centred on
    the beat, a breath starts with a scoop, and the vibrato is never twice the same and grows in long notes."""
    rnd = random.Random(int(sum(f for f, _ in notes)))
    out, phase = [], 0.0
    new = _breaths(notes)
    for k, (f, d) in enumerate(notes):
        n, g = int(SR * d), max(1, int(SR * min(glide, d / 4)))
        before = notes[k - 1][0] if k and not new[k] else f
        after = notes[k + 1][0] if k + 1 < len(notes) and not new[k + 1] else f
        rate, deep = rnd.uniform(5.2, 5.9), vibrato * rnd.uniform(0.85, 1.2) * min(1.0, d / 0.7)
        for j in range(n):
            if j < g:
                u = 0.5 + 0.5 * j / g
                base = before * (f / before) ** (u * u * (3 - 2 * u))
            else:
                u = max(0.0, 0.5 - 0.5 * (n - j) / g)
                base = f * (after / f) ** (u * u * (3 - 2 * u))
            sec = j / SR
            phase += TAU * rate * (1 + 0.05 * math.sin(3.1 * sec + k)) / SR
            bend = deep * min(1.0, max(0.0, (sec - 0.14) / 0.35)) * math.sin(phase)
            out.append(base * 2 ** ((bend - (0.7 * math.exp(-sec / 0.04) if new[k] else 0.0)) / 12))
    return out


def sing(notes, vibrato=0.3, glide=0.06, curve=None):
    """A line sung on "aah" by a real singer. Every note is one of hers, played at the speed that gives
    the pitch wanted, and flows into the next one. `curve` (Hz for every sample) sets the pitch exactly;
    without it she sings human_curve and keeps the small wavers of her own voice."""
    fc = curve or human_curve(notes, vibrato, glide)
    new = _breaths(notes) if not curve else [k == 0 for k in range(len(notes))]
    parts, swell, t = [], [], 0  # (start, recorded note, new breath?); at which sample how loud, in dB
    for k, (f, d) in enumerate(notes):
        note = nearest(SINGER_AT, f, parts[-1][1] if parts and not new[k] else None)
        if new[k] or note != parts[-1][1]:
            parts.append((t, note, new[k]))
        n = int(SR * d)
        swell += [(t, -1.2), (t + int(0.4 * n), 0.0)]
        t += n
    out, tail, used = [0.0] * len(fc), [], {}
    join = int(0.06 * SR)  # so long the old and the new recording overlap, while the pitch glides
    for k, (t, note, breath) in enumerate(parts):
        x, track, loud = _sung(note)
        if not curve:  # only the flat start of a recorded note is put right; later its wavers stay
            mid = sorted(track[30:300])[135]
            track = [mid + (v - mid) * min(1.0, max(0.0, 2 - i / 30)) for i, v in enumerate(track)]
        own = lambda p: track[min(len(track) - 1, int(p * 100 / SR))]
        a = max(0, t - (int(0.05 * SR) if breath else join // 2))
        last = k + 1 == len(parts)
        b = len(fc) if last else parts[k + 1][0] + (-int(0.05 * SR) if parts[k + 1][2] else join // 2)
        p = 0.0 if breath else used.get(note, 0.45 * SR)
        if not breath:  # begin at the point of the swing where the last note is, or the two would cancel
            step, m = fc[a] / own(p), int(2 * SR / fc[a])
            tries = [p + j * SR / own(p) / 32 for j in range(32)]
            p = max(tries, key=lambda q: sum(map(operator.mul, tail, read(x, [q + i * step for i in range(m)]))))
        at = []
        for i in range(a, b):
            at.append(p)
            p += fc[i] / own(p)
        sound = [0.118 / loud * v for v in read(x, at)]
        for i in range(min(join, len(sound))):
            w = 0.5 - 0.5 * math.cos(math.pi * i / join)
            if not breath:
                sound[i] = sound[i] * w + tail[i] * (1 - w)
            elif i < join // 5:
                sound[i] *= i / (join // 5)
        tail = sound[-join:]
        fades = last or parts[k + 1][2]
        n = int(0.14 * SR) if last else join
        for i in range(min(n, len(sound)) if fades else 0):
            sound[-1 - i] *= 0.5 - 0.5 * math.cos(math.pi * i / n)
        out[a:b] = sound
        used[note] = p + 0.1 * SR if p < 3.5 * SR else 0.6 * SR
    if not curve:
        for (i0, g0), (i1, g1) in zip(swell, swell[1:] + [(len(out), -4.0)]):
            for i in range(i0, i1):
                out[i] *= 10 ** ((g0 + (g1 - g0) * (i - i0) / (i1 - i0)) / 20)
    return out


def aahs(notes, dur):
    """Short separate notes ('C5 B4 A4'), each sung on its own "ah"."""
    out = []
    for k, nm in enumerate(notes.split()):
        f = hz(nm)
        note = nearest(SHORT_AT, f)
        near = 440 * 2 ** ((note - 69) / 12)
        x = tape(SHORT.format(SHORT_AT[note]), 0, 0.7)
        top = max(map(abs, x))
        on = max(0, next(i for i, v in enumerate(x) if abs(v) > 0.25 * top) - EDGE - int(0.012 * SR))
        pitch = sorted(pitch_at(x, on + int((0.08 + j / 60) * SR), near, win=0.03) for j in range(13))[6]
        n = int(SR * (dur + 0.06))
        y = read(x, (on + i * f / pitch for i in range(min(n, int((len(x) - 4 * EDGE - on) * pitch / f)))))
        place(out, envelope(level(y), 0.004, 0.07), k * dur)
    return out


def violin(notes):
    fc = pitch_curve(notes, glide=0.03, vibrato=0.22, rate=6.0)
    src = saw(lambda i: fc[i], len(fc) / SR)
    body = mix(gain(bp(src, 290, 3), 0.7), gain(bp(src, 470, 3), 0.5), gain(bp(src, 1050, 2), 0.3),
               gain(bp(src, 2900, 2.2), 0.4), gain(src, 0.08))
    hiss = hp(white(len(body) / SR, 12, 0.015), 3000)
    return envelope(mix(body, hiss), 0.09, 0.15)


def snare(seed=4):
    rnd = random.Random(seed)
    n = int(SR * 0.28)
    body = [math.sin(TAU * 190 * i / SR) * math.exp(-i / (SR * 0.045)) for i in range(n)]
    rattle = hp([rnd.uniform(-1, 1) * math.exp(-i / (SR * 0.075)) for i in range(n)], 900)
    return [0.55 * a + 0.75 * b for a, b in zip(body, rattle)]


def hat(seed=5, decay=0.025):
    rnd = random.Random(seed)
    n = int(SR * min(0.6, decay * 8))
    return hp4([rnd.uniform(-1, 1) * math.exp(-i / (SR * decay)) for i in range(n)], 7000)


def clap(seed=6):
    rnd = random.Random(seed)
    n = int(SR * 0.35)
    out = [0.0] * n
    for k, start in enumerate((0.0, 0.011, 0.022, 0.031)):
        s = int(SR * start)
        dec = 0.11 if k == 3 else 0.006
        for j in range(n - s):
            out[s + j] += rnd.uniform(-1, 1) * math.exp(-j / (SR * dec))
    return bp(out, 1200, 0.9)


def block(f=1200, decay=0.035):
    """A woodblock or clave tick."""
    n = int(SR * decay * 7)
    return [math.sin(TAU * f * i / SR) * math.exp(-i / (SR * decay)) for i in range(n)]


def tom(f=130, decay=0.22):
    n = int(SR * decay * 4)
    out, ph = [0.0] * n, 0.0
    for i in range(n):
        t = i / SR
        ph += TAU * f * (1 + 0.5 * math.exp(-t / 0.03)) / SR
        out[i] = math.sin(ph) * math.exp(-t / decay)
    return out


def beat(bars=2, bpm=112, kick_pat="x.......x.x.....", snare_pat="....x.......x...",
         hat_pat="x.x.x.x.x.x.x.x.", vel=1.0):
    """A drum loop from 16-step patterns, one character per sixteenth note."""
    step = 60 / bpm / 4
    k, s, h = kick(0.45), snare(), hat()
    out = []
    for b in range(bars):
        for i in range(16):
            t = (b * 16 + i) * step
            if kick_pat[i] == "x":
                place(out, k, t, vel)
            if snare_pat[i] == "x":
                place(out, s, t, 0.7 * vel)
            if hat_pat[i] == "x":
                place(out, h, t, (0.35 if i % 4 else 0.45) * vel)
    return pad_to(out, bars * 16 * step)


SONGS = [  # chord per half bar (bass note, keys voicing) and an 'ah' melody (note, beats)
    {"chords": [("A2", "A3 C4 E4"), ("F2", "A3 C4 F4"), ("C3", "G3 C4 E4"), ("G2", "G3 B3 D4")],
     "melody": [("E4", 1), ("C4", 0.5), ("D4", 0.5), ("E4", 1), ("A4", 1), ("G4", 1.5), ("E4", 0.5), ("D4", 2)]},
    {"chords": [("C3", "G3 C4 E4"), ("G2", "G3 B3 D4"), ("A2", "A3 C4 E4"), ("F2", "A3 C4 F4")],
     "melody": [("G4", 1), ("E4", 1), ("D4", 1), ("B3", 1), ("C4", 1), ("E4", 1), ("A4", 1.5), ("G4", 0.5)]},
    {"chords": [("D3", "A3 D4 F4"), ("Bb2", "Bb3 D4 F4"), ("F2", "A3 C4 F4"), ("C3", "G3 C4 E4")],
     "melody": [("A4", 1.5), ("F4", 0.5), ("D4", 1), ("F4", 1), ("D4", 1), ("C4", 1), ("E4", 2)]},
]


@functools.lru_cache(maxsize=None)
def _song(variant, bpm):
    spec = SONGS[variant]
    beat_s = 60 / bpm
    total = 8 * beat_s  # two bars
    keys_t, bass_t = [], []
    for c, (root, voicing) in enumerate(spec["chords"]):
        t0 = c * 2 * beat_s
        place(keys_t, chord(voicing, 2 * beat_s - 0.05, 0.5), t0)
        for e in range(4):  # eighth notes: root, root, octave, root
            f = hz(root) * (2 if e == 2 else 1)
            place(bass_t, bass(f, beat_s / 2 - 0.03, 0.7), t0 + e * beat_s / 2)
    melody = [(hz(nm), b * beat_s) for nm, b in spec["melody"]]
    stems = {
        "drums": beat(2, bpm),
        "bass": pad_to(bass_t, total),
        "keys": pad_to(keys_t, total),
        "vocal": pad_to(sing(melody), total),
    }
    return {k: tuple(v) for k, v in stems.items()}


def song(variant=0, bpm=112):
    """Two bars of a little song as separate stems: drums, bass, keys, vocal."""
    return {k: list(v) for k, v in _song(variant, bpm).items()}


def mixdown(stems, **gains):
    g = {"drums": 0.9, "bass": 0.6, "keys": 0.55, "vocal": 0.5}
    g.update(gains)
    return mix(*[gain(stems[k], g[k]) for k in stems if g.get(k, 0)])


def chord(names, dur, vel=0.6, roll=0.012):
    """Notes like 'G2 F3 B3 D4', lowest first, rolled very slightly like a pianist."""
    out = []
    for k, nm in enumerate(names.split()):
        place(out, piano(hz(nm), max(0.05, dur - k * roll), vel), k * roll)
    return out


def chords(*steps, vel=0.6):
    """('G2 F3 B3 D4', 1.4), ('C3 E3 G3 C4', 2.2), … played back to back.
    A step may carry its own loudness: ('C3 E3 G3', 2.0, 0.8)."""
    out, t, pieces = Seq(), 0.0, []
    for step in steps:
        names, dur = step[0], step[1]
        pieces.append(chord(names, dur, step[2] if len(step) > 2 else vel))
        place(out, pieces[-1], t)
        t += dur
    out.parts = tuple(pieces)  # each chord with its natural ring-out
    return out


def line(notes, dur=0.3, vel=0.6, inst=None, legato=1.0):
    """Single notes one after another: names ('C4 - E4', '-' = rest) or frequencies."""
    inst = inst or piano
    seq = notes.split() if isinstance(notes, str) else list(notes)
    durs = list(dur) if isinstance(dur, (list, tuple)) else [dur] * len(seq)
    out, t = [], 0.0
    for nm, d in zip(seq, durs):
        if nm != "-":
            place(out, inst(hz(nm) if isinstance(nm, str) else nm, d * legato, vel), t)
        t += d
    return pad_to(out, max(len(out) / SR, t))


def run(root, steps, dur=0.2, with_drone=True):
    """A scale on `root` (semitone steps above it), up to the octave, over a drone on the root."""
    base = hz(root)
    freqs = [base * 2 ** (s / 12) for s in steps] + [base * 2]
    mel = line(freqs, [dur] * (len(freqs) - 1) + [dur * 3])
    return mix(mel, drone(base / 4, len(mel) / SR)) if with_drone else mel


def hits(times_s, sound, length, g=1.0):
    out = [0.0] * int(SR * length)
    for t in times_s:
        place(out, sound, t, g)
    return out[: int(SR * length)] if len(out) > SR * length else out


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


def edm_piano_fifth():
    organ = (1.0, 0.5, 0.35, 0.25, 0.18, 0.12)
    c = 261.63
    tempered = fade(mix(tone(c, 7, organ, 0.3), tone(392.00, 7, organ, 0.3)))
    pure = fade(mix(tone(c, 4, organ, 0.3), tone(c * 1.5, 4, organ, 0.3)))
    return concat(level(tempered), level(pure))


# ------------------------------------------------------------ Sample rate is resolution

def sr_speech():
    text = "Sample rate is resolution for sound."
    with tempfile.TemporaryDirectory() as tmp:
        aiff = os.path.join(tmp, "voice.aiff")
        full = os.path.join(tmp, "full.wav")
        low = os.path.join(tmp, "low.wav")
        back = os.path.join(tmp, "back.wav")
        subprocess.run(["say", "-v", VOICE, "-o", aiff, text], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", aiff, full], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@16000", "-c", "1", full, low], check=True)
        subprocess.run(["afconvert", "-f", "WAVE", "-d", f"LEI16@{SR}", "-c", "1", low, back], check=True)
        a, b = read_wav(full), read_wav(back)
    return concat(level(fade(a)), level(fade(b)), gap=0.7)


# ------------------------------------------------------ Your audio plugins copied physics

def phys_waveforms():
    return concat(level(fade(sine(220, 1.6))), level(fade(square(220, 1.6))), level(fade(saw(220, 1.6))))


def phys_detune():
    two = fade(mix(sine(440, 3.5, 0.5), sine(443, 3.5, 0.5)))
    return concat(level(two), level(supersaw(220, 3.0)))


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


# ------------------------------------------------------------------- small helpers

def click(seed=9, ms=1.5):
    rnd = random.Random(seed)
    return [rnd.uniform(-1, 1) * math.exp(-i / (SR * ms / 1000)) for i in range(int(SR * ms * 12 / 1000))]


def comb_resonator(x, f, g=0.997):
    """A resonator: a tuned feedback delay (with a gentle low-pass) that rings at `f`."""
    d = max(2, int(round(SR / f - 0.5)))
    y = [0.0] * len(x)
    for i, v in enumerate(x):
        y[i] = v + (g * 0.5 * (y[i - d] + y[i - d - 1]) if i > d else 0.0)
    return y


# ------------------------------------------------------------ How sound taught me pixels

def px_waveforms():
    f, d = 220.0, 1.3
    tri = tone(f, d, tuple(((-1) ** ((k - 1) // 2)) / k ** 2 if k % 2 else 0.0 for k in range(1, 40)))
    return concat(level(fade(sine(f, d))), level(fade(tri)), level(fade(square(f, d))), level(fade(saw(f, d))))


# ------------------------------------------------- If astrophysicists built guitar pedals

def ped_de_reverb():
    c = clap()
    return concat(mix(c, reverb(c, wet=1.0, room=0.92, damp=0.2, tail=2.8)), pad_to(c, 0.9), gap=0.5)


# --------------------------------------------- Your AI audio tools have image twins

def ai_noise_to_tone():
    nz = white(5.0, 61)
    n = len(nz)
    q = lambda i: 0.6 * (400 / 0.6) ** (i / n)
    out = sweep_filter(nz, "bp", lambda i: 440.0, q)
    return fade([v * math.sqrt(q(i) / 0.6) for i, v in enumerate(out)], 30)  # keep the loudness steady


def ai_stretch():
    notes = "E4 G4 A4 C5 B4 G4"
    phrase = line(notes, 0.28)
    return concat(fade(list(phrase)), fade(vary_speed(phrase, 0.5)), fade(line(notes, 0.56)), gap=0.5)


def ai_timbre():
    mel = [(hz(n), d) for n, d in (("D4", 0.5), ("F4", 0.5), ("A4", 0.75), ("G4", 0.25), ("F4", 0.5), ("E4", 0.5), ("D4", 1.0))]
    return concat(level(fade(sing(mel))), level(fade(violin(mel))), gap=0.6)


# --------------------------------------------------- Diffusion models are filter sweeps

def df_seeds():
    out = []
    for seed in (101, 202, 303):
        rnd = random.Random(seed)
        burst = pad_to(envelope(white(0.03, seed), 0.001, 0.02), 0.9)
        body = mix(*[comb_resonator(burst, rnd.uniform(140, 420), rnd.uniform(0.990, 0.996)) for _ in range(3)])
        out.append(level(fade(lowpass(body, rnd.uniform(2500, 6000)))))
    return concat(*out, gap=0.45)


# --------------------------------------------------------- Music, through computer vision

TWINKLE = ("C4 C4 G4 G4 A4 A4 G4 F4 F4 E4 E4 D4 D4 C4", (1, 1, 1, 1, 1, 1, 2, 1, 1, 1, 1, 1, 1, 2))


def twinkle(shift=0, b=0.36):
    names, beats = TWINKLE
    return line([hz(n) * 2 ** (shift / 12) for n in names.split()], [x * b for x in beats])


def cv_twinkle():
    return fade(twinkle())


def cv_classes():
    piano_note = piano(hz("C4"), 1.4, 0.7)
    voice = sing([(hz("E4"), 0.24), (hz("A4"), 0.24), (hz("G4"), 0.92)], vibrato=0.55)
    return concat(level(fade(piano_note)), level(fade(voice)), level(pad_to(snare(), 0.6)), gap=0.4)


def cv_piano_bass():
    b = 0.36
    low = line("C3 E3 F3 E3 D3 C3 G2 C3", [2 * b] * 8, inst=lambda f, d, v: bass(f, d, 0.8))
    return fade(mix(twinkle(b=b), gain(low, 0.7)))


def cv_masks():
    s = song(2, 112)
    half = len(s["drums"]) // 2
    parts = [mixdown(s)] + [s[k][:half] for k in ("vocal", "drums", "bass")]
    return concat(*[level(fade(list(p))) for p in parts], gap=0.4)


def cv_cross():
    up, down = "C4 D4 E4 F4 G4 A4 B4 C5", "C5 B4 A4 G4 F4 E4 D4 C4"
    same = mix(line(up, 0.32), line(down, 0.32))
    plucked = line(up, 0.32, inst=lambda f, d, v: pluck(f, d + 0.2, seed=int(f)))
    return concat(level(fade(same)), level(fade(mix(level(plucked), level(aahs(down, 0.32))))), gap=0.7)


def cv_transpose():
    names, beats = "C4 C4 G4 G4 A4 A4 G4", [0.36] * 6 + [0.72]
    return concat(fade(line(names, beats)), fade(line([hz(n) * 2 ** (4 / 12) for n in names.split()], beats)), gap=0.6)


# ------------------------------------------------------------ Attention is all your bass needs

def at_overlap():
    beat_s = 60 / 124
    total = 4 * beat_s
    kicks = hits([k * beat_s for k in range(4)], kick(0.45), total)
    low = pad_to(line("A1 A1 A2 A1 G1 G1 G2 G1", beat_s / 2, inst=lambda f, d, v: bass(f, d * 0.9, 0.9)), total)
    return concat(level(fade(kicks)), level(fade(low)), level(fade(mix(kicks, low))), gap=0.4)


def at_gate():
    p = pad([hz(n) for n in ("D3", "A3", "D4", "F4")], 5.0, cutoff=2600, attack=0.05, release=0.2)
    sigma = [1 / (1 + math.exp(-9 * math.sin(TAU * 2.0 * i / SR))) for i in range(len(p))]  # σ(control)
    return concat(level(fade(p[: int(SR * 1.6)])), level(fade(times(p, sigma)[: int(SR * 3.2)])), gap=0.4)


def at_multiband():
    beat_s = 60 / 124
    total = 8 * beat_s
    kick_times = [k * beat_s for k in range(8)]
    kicks = hits(kick_times, kick(0.45), total)
    music = pad_to(mix(gain(synth(hz("A2"), total, 800, 0.01, 0.05), 0.5),
                       gain(pad([hz(n) for n in ("A3", "C4", "E4", "A4")], total, cutoff=6000, attack=0.05, release=0.1), 0.4),
                       gain(beat(2, 124, kick_pat="." * 16, snare_pat="." * 16), 0.6)), total)
    duck = duck_curve(len(music), kick_times, depth=0.8, release=0.13)
    low = lp4(music, 150)
    high = [m - l for m, l in zip(music, low)]
    return concat(level(fade(mix(kicks, times(music, duck)))), level(fade(mix(kicks, times(low, duck), high))), gap=0.5)


# ------------------------------------------------------------------ Every mix is a 3D scene

def sc_ear_delay():
    lag = int(round(SR * 0.00066))  # the most one ear can lead the other

    def train(left_first):
        n = int(SR * 1.7)
        L, R = [0.0] * n, [0.0] * n
        for k in range(6):
            a = int(SR * (0.05 + 0.27 * k))
            near, far = (L, R) if left_first else (R, L)
            for j, v in enumerate(click(seed=30 + k)):
                near[a + j] += v
                far[a + lag + j] += v
        return (L, R)

    return sconcat(train(True), train(False), gap=0.6)


def sc_panning():
    gtr = []
    for k, nm in enumerate("C3 G3 C4 E4 G4 E4 C4 G3".split()):
        place(gtr, pluck(hz(nm), 0.8, seed=40 + k), k * 0.25)
    voc = sing([(hz(n), 0.5) for n in ("E4", "G4", "A4", "G4")])
    kys = chords(("F3 A3 C4", 1.0), ("G3 B3 D4", 1.1))
    g, v, k = (slevel(pan(pad_to(x, 2.2), p), 0.12) for x, p in ((gtr, -0.8), (voc, 0.0), (kys, 0.8)))
    return sconcat(sfade(g), sfade(v), sfade(k), sfade(smix(g, v, k)), gap=0.35)


# ----------------------------------------------------------------- Mastering is photo editing

def ms_eq_match():
    tracks = [mixdown(song(v, 112))[: int(SR * 2.1)] for v in (0, 1, 2)]
    dark = lp4(tracks[0], 900)
    harsh = biquad(hp(tracks[1], 300), "highshelf", 2500, gain_db=12)
    boomy = biquad(tracks[2], "lowshelf", 180, gain_db=14)
    return concat(*[level(fade(x)) for x in (dark, harsh, boomy)], *[level(fade(list(x))) for x in tracks], gap=0.3)


# --------------------------------------------------------------------- How MP3 taught me JPEG

def mp_quality():
    m = fade(mixdown(song(1, 112)))
    return concat(level(m), level(fade(mp3_roundtrip(m, 192))), level(fade(mp3_roundtrip(m, 32))), gap=0.5)


def vocode(mod, car, bands=16, lo=110.0, hi=7500.0, release=0.03, hiss=0.0, seed=75):
    """Channel vocoder: the level of the voice in each band sets the level of the same
    band of the carrier (a synth, a buzz or noise)."""
    n = min(len(mod), len(car))
    mod, car = mod[:n], car[:n]
    edges = [lo * (hi / lo) ** (k / bands) for k in range(bands + 1)]
    nz = white(n / SR, seed) if hiss else None
    out = [0.0] * n
    for k in range(bands):
        fc = math.sqrt(edges[k] * edges[k + 1])
        q = fc / (edges[k + 1] - edges[k])
        m = bp(bp(mod, fc, q), fc, q)
        c = level(bp(bp(car, fc, q), fc, q), 0.1)  # even out the carrier, band by band
        if hiss and fc > 3000:
            c = mix(c, level(bp(bp(nz, fc, q), fc, q), 0.1 * hiss))
        env = follower(m, 0.002, release)
        for i in range(n):
            out[i] += c[i] * env[i]
    return out


def mp_bands14():
    v = speak("A voice, rebuilt from fourteen bands.")
    return concat(level(fade(list(v))), level(fade(vocode(v, white(len(v) / SR, 73), bands=14))), gap=0.6)


def mp_dither_steps():
    t = sine(440, 2.2, 0.8)
    return concat(fade(quantize(t, 0.4)), fade(quantize(t, 0.4, dither=True)), gap=0.6)


# -------------------------------------------------------- The vocoder started as a phone trick

def saw_chord(names, dur, detune=6):
    return mix(*[saw(hz(nm) * 2 ** (c / 1200), dur, (k * 0.13) % 1) for k, nm in enumerate(names) for c in (-detune, detune)])


def vc_voder():
    """No voice goes in: ten band levels set 'by hand' turn a buzz into vowels, and the
    'pedal' bends the pitch."""
    dur = 4.0
    keyframes = [(0.0, "a"), (0.7, "a"), (1.0, "i"), (1.7, "i"), (2.0, "u"), (2.7, "u"), (3.0, "a"), (dur, "a")]
    src = saw(lambda i: 110 * 2 ** (3 * math.sin(math.pi * i / (SR * dur)) / 12), dur)
    edges = [150 * (6000 / 150) ** (k / 10) for k in range(11)]
    centres = [math.sqrt(edges[k] * edges[k + 1]) for k in range(10)]
    banded = [level(bp(bp(src, fc, fc / (edges[k + 1] - edges[k])), fc, fc / (edges[k + 1] - edges[k])), 0.1)
              for k, fc in enumerate(centres)]
    shape = {v: [sum(a * math.exp(-(math.log(fc / F) / 0.22) ** 2) for F, _, a in VOWELS[v]) for fc in centres] for v in "aiu"}
    out = [0.0] * len(src)
    for b0 in range(0, len(src), 64):
        t = b0 / SR
        j = max(i for i in range(len(keyframes) - 1) if keyframes[i][0] <= t)
        (t0, v0), (t1, v1) = keyframes[j], keyframes[j + 1]
        x = (t - t0) / (t1 - t0)
        g = [(1 - x) * a + x * b for a, b in zip(shape[v0], shape[v1])]
        for i in range(b0, min(b0 + 64, len(src))):
            out[i] = sum(g[k] * banded[k][i] for k in range(10))
    return fade(envelope(out, 0.08, 0.3), 20)


def vc_robot():
    v = speak("Robot voice, made from band levels.")
    return fade(vocode(v, saw_chord(("A2", "E3", "A3", "C4", "E4"), len(v) / SR), bands=18, hiss=0.5))


def talk(src, keyframes):
    """A talk box: the synth's own sound goes through a 'mouth' whose vowel moves."""
    n = len(src)

    def vowel_at(t):
        for j in range(len(keyframes) - 1):
            (t0, v0), (t1, v1) = keyframes[j], keyframes[j + 1]
            if t <= t1:
                x = 0.0 if t1 == t0 else max(0.0, min(1.0, (t - t0) / (t1 - t0)))
                return [tuple((1 - x) * a + x * b for a, b in zip(f0, f1)) for f0, f1 in zip(VOWELS[v0], VOWELS[v1])]
        return list(VOWELS[keyframes[-1][1]])

    table = [vowel_at(b / SR) for b in range(0, n + 64, 64)]
    out = [0.0] * n
    for k in range(4):
        y = sweep_filter(src, "bp", lambda i, k=k: table[i // 64][k][0], lambda i, k=k: table[i // 64][k][0] / table[i // 64][k][1], 64)
        for i in range(n):
            out[i] += table[i // 64][k][2] * y[i]
    return out


def vc_talkbox():
    notes = [(hz(n), d) for n, d in (("A3", 0.4), ("C4", 0.4), ("E4", 0.8), ("D4", 0.4), ("C4", 0.4), ("A3", 0.8))]
    fc = pitch_curve(notes, glide=0.03, vibrato=0.0)
    src = saw(lambda i: fc[i], len(fc) / SR)
    keyframes = [(0.0, "u"), (0.12, "a"), (0.4, "i"), (0.52, "a"), (0.8, "u"), (0.95, "a"), (1.4, "o"), (1.6, "i"),
                 (1.72, "a"), (2.0, "u"), (2.12, "a"), (2.4, "a"), (3.2, "u")]
    return fade(envelope(talk(src, keyframes), 0.02, 0.2))


def vc_autotune():
    notes = [(hz(n), d) for n, d in (("D4", 0.5), ("F4", 0.5), ("E4", 0.4), ("G4", 0.6), ("A4", 0.8), ("F4", 0.5), ("D4", 0.9))]
    natural = pitch_curve(notes, glide=0.14, vibrato=0.35, rate=5.2)
    snapped = [440 * 2 ** (round(12 * math.log2(f / 440)) / 12) for f in natural]  # hard tuning: no glide, no vibrato
    return concat(level(fade(sing(notes, curve=natural))), level(fade(sing(notes, curve=snapped))), gap=0.6)


# ------------------------------------------------------------------ The universe plays in tune

def un_kepler():
    e, period, orbits = 0.2, 2.4, 3
    n = int(SR * period * orbits)
    out, ph, E = [0.0] * n, 0.0, 0.0
    for i in range(n):
        M = TAU * (i / SR) / period
        for _ in range(4):  # Kepler's equation, by Newton's method
            E -= (E - e * math.sin(E) - M) / (1 - e * math.cos(E))
        nu = 2 * math.atan2(math.sqrt(1 + e) * math.sin(E / 2), math.sqrt(1 - e) * math.cos(E / 2))
        f = 220.0 * ((1 + e * math.cos(nu)) / (1 - e)) ** 2  # angular speed: 220 Hz at the far point
        ph += TAU * f / SR
        out[i] = math.sin(ph) + 0.3 * math.sin(2 * ph) + 0.1 * math.sin(3 * ph)
    return fade(out, 40)


def un_string():
    """One string, C3, blended from two recorded ones. A finger that touches it half way leaves only
    what stands still there, overtones 2, 4, 6 …; a finger at a third leaves 3, 6, 9 …"""
    f = hz("C3")
    string = mix(pluck(f, 2.1, note=47), pluck(f, 2.1, note=48))
    x = array("f", bytes(4 * EDGE)) + array("f", string) + array("f", bytes(4 * EDGE))

    def t(m, d):
        y = x
        for _ in range(2 if m > 1 else 0):  # the string plus itself 1/m of a swing later, m times over: the rest cancels
            late = [read(y, [max(0.0, i - SR / f * k / m) for i in range(len(string))]) for k in range(m)]
            y = array("f", bytes(4 * EDGE)) + array("f", [sum(v) / m for v in zip(*late)]) + array("f", bytes(4 * EDGE))
        return level(envelope(list(y[EDGE:EDGE + int(SR * (d + 0.25))]), 0, 0.25))

    def both(m1, m2):  # the higher one a moment later, as fingers do: the ear then hears two notes, not one
        return level(mix(t(m1, 1.6), silence(0.03) + t(m2, 1.57)))

    return concat(t(1, 1.0), t(2, 1.0), t(3, 1.0), both(1, 2), both(2, 3), gap=0.3)


def un_jupiter():
    periods = (1.769, 3.551, 7.155)  # Io, Europa, Ganymede (days)
    k = 2.0 / periods[2]  # one Ganymede orbit = 2 seconds
    length = 4.2
    beats_ = mix(hits([j * periods[0] * k for j in range(9)], block(1500, 0.03), length, 0.6),
                 hits([j * periods[1] * k for j in range(5)], block(800, 0.04), length, 0.8),
                 hits([j * periods[2] * k for j in range(3)], tom(110), length, 1.0))
    notes = mix(*[organ(110.0 * periods[2] / p, 3.0, 0.25, 0.05, 0.4) for p in periods])
    return concat(level(fade(beats_)), level(fade(notes)), gap=0.6)


def un_neptune_pluto():
    f_pluto = 220.0
    f_nep = f_pluto * 247.94 / 164.79  # orbital periods in years; shorter period = higher note
    one = lambda f, d: organ(f, d, 0.3, 0.03, 0.4)
    return concat(one(f_pluto, 1.2), one(f_nep, 1.2), mix(one(f_pluto, 2.6), one(f_nep, 2.6)), gap=0.3)


def un_trappist():
    periods = (1.510826, 2.421937, 4.049219, 6.101013, 9.20754, 12.352446, 18.772866)  # b … h, days
    total = 0.9 * 7 + 2.6
    out = []
    for k, p in enumerate(reversed(periods)):  # outermost planet first
        place(out, organ(110.0 * periods[-1] / p, total - 0.9 * k, 0.16, 0.08, 0.6), 0.9 * k)
    return fade(out, 40)


def un_first_chord():
    f = 98.0
    a = organ(f, 5.0, 0.3, 0.3, 0.6)
    b = [0.0] * int(SR * 1.5) + organ(2 * f, 3.5, 0.15, 0.3, 0.6)
    c = [0.0] * int(SR * 3.0) + organ(3 * f, 2.0, 0.14, 0.3, 0.6)
    return fade(mix(a, b, c), 30)


def un_ratios():
    parts = []
    for fast, slow, cycles, cyc in ((2, 1, 2, 1.0), (3, 2, 2, 1.2), (8, 5, 1, 3.2)):
        length = cycles * cyc + 0.5
        a = hits([c * cyc + j * cyc / fast for c in range(cycles) for j in range(fast)], block(1400, 0.025), length, 0.6)
        b = hits([c * cyc + j * cyc / slow for c in range(cycles) for j in range(slow)], block(700, 0.04), length, 0.8)
        one = hits([c * cyc for c in range(cycles + 1)], bell(hz("E5"), 0.8), length, 0.3)
        parts.append(fade(mix(a, b, one)))
    return concat(*parts, gap=0.6)


# --------------------------------------------------------------------- scales and modes

SCALES = {  # semitones above the root
    "major": (0, 2, 4, 5, 7, 9, 11), "mixolydian": (0, 2, 4, 5, 7, 9, 10),
    "harmonic major": (0, 2, 4, 5, 7, 8, 11), "melodic major": (0, 2, 4, 5, 7, 8, 10),
    "melodic minor": (0, 2, 3, 5, 7, 9, 11), "dorian": (0, 2, 3, 5, 7, 9, 10),
    "harmonic minor": (0, 2, 3, 5, 7, 8, 11), "natural minor": (0, 2, 3, 5, 7, 8, 10),
    "lydian": (0, 2, 4, 6, 7, 9, 11), "ionian": (0, 2, 4, 5, 7, 9, 11), "aeolian": (0, 2, 3, 5, 7, 8, 10),
    "phrygian": (0, 1, 3, 5, 7, 8, 10), "locrian": (0, 1, 3, 5, 6, 8, 10),
    "lydian #2": (0, 3, 4, 6, 7, 9, 11), "ionian #5": (0, 2, 4, 5, 8, 9, 11), "dorian #4": (0, 2, 3, 6, 7, 9, 10),
    "phrygian dominant": (0, 1, 4, 5, 7, 8, 10), "locrian nat6": (0, 1, 3, 5, 6, 9, 10),
    "ultralocrian": (0, 1, 3, 4, 6, 8, 9), "altered": (0, 1, 3, 4, 6, 8, 10),
}


def rotate(steps, j):
    """The mode that starts on the j-th note of a scale."""
    return tuple(sorted((s - steps[j]) % 12 for s in steps))


def scales(*names, root="C4", dur=0.2, gap=0.35):
    return concat(*[run(root, SCALES[n], dur) for n in names], gap=gap)


def motifs(*phrases, home="C2"):
    """Short phrases, each over a drone on `home`."""
    parts = []
    for p in phrases:
        notes = p.split()
        mel = line(notes, [0.22] * (len(notes) - 1) + [0.7])
        parts.append(mix(mel, drone(hz(home), len(mel) / SR)))
    return concat(*parts, gap=0.35)


HOME = "C3 G3 C4 E4"
G7 = "G2 F3 B3 D4"
FM6 = "F2 Ab3 C4 D4"
DDIM7 = "D3 F3 Ab3 B3"


# ---------------------------------------------------------- How music taught me gradient descent

def gd_home():
    return concat(line("C4 E4 G4", 0.35), chord("C3 G3 C4 E4 G4", 2.2), gap=0.15)


def gd_distance():
    return chords(("C3 G3 C4 E4 G4", 1.3), ("A2 A3 C4 E4 A4", 1.3), ("F2 A3 C4 F4 A4", 1.3), ("G2 G3 B3 D4 F4", 2.0))


def gd_deceptive():
    return chords((HOME, 1.1), (G7, 1.3), ("A2 E3 C4 E4", 2.2))


def gd_saddle():
    homes = ("C2 C3 E3 G3 C4", "Eb2 Eb3 G3 Bb3 Eb4", "Gb2 Db3 Gb3 Bb3 Db4", "A2 C#3 E3 A3 C#4")
    return concat(*[chords((DDIM7, 1.1), (h, 1.5)) for h in homes], gap=0.35)


def gd_global():
    return chords((HOME, 1.0), (G7, 1.4), ("C3 E3 C4 E4", 2.2))


def gd_mirror():
    return concat(chords((G7, 1.3), ("C3 E3 C4 E4", 1.8)), chords((FM6, 1.3), (HOME, 1.8)), gap=0.5)


def gd_three_slopes():
    return concat(chords((G7, 1.2), ("C3 E3 C4 E4", 1.6)), chords((FM6, 1.2), (HOME, 1.6)),
                  chords(("Bb2 F3 Bb3 D4", 1.2), (HOME, 1.6)), gap=0.45)


def gd_hills():
    small = chords((HOME, 0.9, 0.5), ("G2 G3 B3 D4", 0.9, 0.5), (HOME, 1.6, 0.55))
    tall = chords((HOME, 0.8, 0.45), ("A2 A3 C4 E4", 0.8, 0.5), ("F2 A3 C4 F4", 0.8, 0.55), ("F2 Ab3 C4 F4", 0.8, 0.6),
                  ("G2 F3 C4 D4", 1.0, 0.65), ("G2 F3 B3 Ab4", 1.3, 0.72), ("C2 E3 G3 C4 G4", 2.6, 0.8))
    return concat(small, tall, gap=0.8)


# ------------------------------------------------------------------ Jazz is multi-resolution

def jz_skeleton():
    plain = chords(("C3 E3 G3 B3", 1.1), ("D3 F3 A3 C4", 1.1), (G7, 1.1), ("C3 E3 G3 B3", 1.8))
    jazz = chords(("C3 B3 D4 E4 G4", 1.1), ("C#3 G3 Bb3 E4", 1.1), ("D3 C4 E4 F4 A4", 1.1),
                  ("Db3 B3 Eb4 F4 Ab4", 1.1), ("C3 B3 D4 E4 G4", 1.8))
    return concat(plain, jazz, gap=0.8)


def jz_colours():
    return concat(chords(("G2 F3 B3 E4", 1.4), ("C3 E3 B3 D4", 1.8)), chords(("G2 F3 B3 Eb4 Ab4", 1.4), ("C3 E3 B3 D4", 1.8)), gap=0.6)


def jz_two_five_one():
    return chords(("D3 F3 A3 C4", 1.2), (G7, 1.2), ("C3 E3 G3 B3", 2.2))


def jz_circle():
    return chords(("E2 G#3 D4", 1.1), ("A2 G3 C#4", 1.1), ("D2 F#3 C4", 1.1), ("G2 F3 B3", 1.1), ("C2 E3 G3 C4", 2.2))


def jz_zoom_out():
    shells = ("B2 A3 D4", "E2 G#3 D4", "E2 G3 D4", "A2 G3 C#4", "A2 G3 C4", "D2 F#3 C4", "D2 F3 C4", "G2 F3 B3")
    busy = chords(*[(s, 0.45, 0.5) for s in shells], ("C2 E3 B3 D4", 1.4, 0.5))
    tune = line("A4 F#4 G#4 B4 G4 E4 C#5 A4 C5 A4 F#4 A4 F4 D4 B4 G4 E4", [0.225] * 16 + [1.4], vel=0.55)
    roots = chords(("E2 E3", 1.0), ("A2 A3", 1.0), ("D2 D3", 1.0), ("G2 G3", 1.0), ("C2 C3", 2.0))
    return concat(mix(busy, tune), roots, gap=0.8)


# --------------------------------------------------------- How music taught me Hamming distance

def hm_major_minor():
    return scales("major", "natural minor")


def hm_four_majors():
    return scales("major", "mixolydian", "harmonic major", "melodic major")


def hm_four_minors():
    return scales("melodic minor", "dorian", "harmonic minor", "natural minor")


def hm_modulate():
    return concat(scales("major", "harmonic major"), scales("natural minor", "melodic major", "mixolydian"), gap=0.8)


# ---------------------------------------------------------------------------- Negative harmony

def ng_mirror_chord():
    return chords(("C3 G3 C4 E4 G4", 1.6), ("C3 G3 C4 Eb4 G4", 2.0))


def ng_g7_fm6():
    return chords((G7, 1.6), (FM6, 2.0))


def ng_same_pull():
    # The note that moves is the highest one and a little louder, as in the topic's video:
    # B rises into C, A♭ falls into G.
    def pull(*steps):
        out, t = [], 0.0
        for low, top, dur in steps:
            late = 0.012 * len(low.split())  # it ends the roll of chord()
            place(out, chord(low, dur, 0.54), t)
            place(out, piano(hz(top), dur - late, 0.74), t + late)
            t += dur
        return out

    return concat(pull(("G2 G3 D4 F4 G4", "B4", 1.3), ("C3 G3 C4 E4 G4", "C5", 1.8)),
                  pull(("F2 F3 C4 D4 F4", "Ab4", 1.3), ("C2 G3 C4 E4", "G4", 1.8)), gap=0.5)


def ng_key_flip():
    # Reflecting around the C–G axis sends C D E F G A B C (up) to G F Eb D C Bb Ab G (down).
    up = line("C4 D4 E4 F4 G4 A4 B4 C5", [0.22] * 7 + [0.6])
    down = line("G4 F4 Eb4 D4 C4 Bb3 Ab3 G3", [0.22] * 7 + [0.6])
    return concat(*[mix(x, drone(hz("C2"), len(x) / SR)) for x in (up, down)], gap=0.5)


def ng_twins():
    pairs = (("C3 G3 C4 E4", "C3 G3 C4 Eb4"), ("D3 A3 D4 F4", "Bb2 F3 Bb3 D4"), ("E3 B3 E4 G4", "Ab2 Eb3 Ab3 C4"),
             ("F2 A3 C4 F4", "G2 G3 Bb3 D4"), ("G2 G3 B3 D4", "F2 F3 Ab3 C4"), ("A2 A3 C4 E4", "Eb3 G3 Bb3 Eb4"))
    return concat(*[chords((a, 0.85), (b, 1.1)) for a, b in pairs], gap=0.35)


def ng_progression():
    return chords((HOME, 0.95), ("A2 A3 C4 E4", 0.95), ("F2 A3 C4 F4", 0.95), ("G2 G3 B3 D4", 1.2),
                  ("C3 G3 C4 Eb4", 0.95), ("Eb3 G3 Bb3 Eb4", 0.95), ("G2 G3 Bb3 D4", 0.95), ("F2 Ab3 C4 F4", 1.2), (HOME, 2.2))


# ------------------------------------------------------------------------------ 4 doors into C

def dr_inversions():
    return chords((DDIM7, 0.9), ("F3 Ab3 B3 D4", 0.9), ("Ab3 B3 D4 F4", 0.9), ("B3 D4 F4 Ab4", 1.4))


def dr_three_dims():
    return chords(("C3 Eb3 Gb3 A3", 1.0), ("C#3 E3 G3 Bb3", 1.0), (DDIM7, 1.0), ("Eb3 Gb3 A3 C4", 1.6))


# ----------------------------------------------------------------------- The brightness ladder

def br_white_keys():
    roots = ("C4", "D4", "E4", "F4", "G4", "A4", "B3")
    return concat(*[run(r, rotate(SCALES["major"], j), 0.15) for j, r in enumerate(roots)], gap=0.25)


def br_fingerprints():
    return motifs("C4 D4 E4 F#4 G4 F#4 E4", "C4 E4 G4 Bb4 A4 G4 Bb4", "C4 Eb4 F4 A4 G4 A4 F4",
                  "C4 Db4 Eb4 Db4 C4 Db4 C4", "C4 Eb4 Gb4 F4 Eb4 Gb4 C4")


# ---------------------------------------------------------------------- Harmonic minor’s ladder

def hl_rotations():
    hm = SCALES["harmonic minor"]
    base = hz("C4")
    parts = []
    for j, s in enumerate(hm):
        r = base * 2 ** (s / 12)
        mel = line([r * 2 ** (x / 12) for x in rotate(hm, j)] + [r * 2], [0.15] * 7 + [0.45])
        parts.append(mix(mel, drone(r / 4, len(mel) / SR)))
    return concat(*parts, gap=0.25)


def hl_brightest():
    return scales("lydian #2", "ionian #5", "dorian #4")


def hl_darkest():
    return scales("harmonic minor", "phrygian dominant", "locrian nat6", "ultralocrian")


# ------------------------------------------------------------ I accidentally discovered a scale

def ds_locrian_b4():
    return scales("locrian", "altered")


def ds_all_flat():
    return scales("major", "altered")


def ds_db_melodic():
    return concat(run("Db4", SCALES["melodic minor"]), run("C4", SCALES["altered"]), gap=0.5)


def ds_c7alt():
    alt = chord("C3 E3 Bb3", 3.2, 0.55)
    for k, nm in enumerate(("Db4", "Eb4", "Gb4", "Ab4")):
        place(alt, piano(hz(nm), 3.2 - 0.4 * (k + 1), 0.5), 0.4 * (k + 1))
    return concat(chord("C3 G3 Bb3 E4", 1.5), alt, gap=0.4)


def ds_resolve():
    return chords(("C3 E3 Bb3 Db4 Gb4 Ab4", 1.6), ("F2 F3 A3 C4 F4 A4", 2.2))


def ds_snap():
    return concat(chords(("C3 E3 Bb3 D4 G4", 1.3), ("F2 F3 A3 C4 F4", 2.0)),
                  chords(("C3 E3 Bb3 Db4 Gb4 Ab4", 1.3), ("F2 F3 A3 C4 F4 A4", 2.0)), gap=0.6)


# ------------------------------------------------------- 8 things that make me love a song

def lv_odd_groups():
    pulse = 0.13

    def bar(groups):
        out, t = [], 0.0
        for g in groups:
            for k in range(g):
                place(out, hat(), t + k * pulse, 0.3)
            place(out, kick(0.35) if t == 0 else block(900, 0.04), t, 0.9)
            t += g * pulse
        return pad_to(out, t)

    twelve, sixteen = bar((2, 2, 3, 2, 3)), bar((3, 2, 2, 3, 2, 2, 2))
    return concat(twelve + twelve, sixteen + sixteen, gap=0.6)


def lv_borrowed():
    return scales("major", "natural minor")


def lv_minor_plagal():
    return concat(chords(("F2 F3 A3 C4", 1.3), ("C3 E3 G3 C4", 1.8)), chords(("F2 F3 Ab3 C4", 1.3), ("C3 E3 G3 C4", 1.8)), gap=0.5)


# ------------------------------------------------------------------------- the clips

def from_film():
    """Stands for the recipe of a clip that was made for the topic's narrated video, with
    its real singer, bass and drums. Only the finished files are here: this tool cannot
    make them again and leaves them alone."""
    raise NotImplementedError("this clip comes from the topic's video")


# topic slug → [(slide, file name, generator, label shown on the button, part labels)]
# Part labels name the pieces the clip is joined from, in order (see Seq); each becomes a
# chip that plays just that piece. None skips a piece (e.g. a repeat). Clips that are one
# continuous sound have no part labels.
CLIPS = {
    "how-sound-taught-me-pixels": [
        (4, "eq-blur-and-edges", from_film, "A band loses its highs, then its lows"),
        (5, "compression", from_film, "Loud drums and a quiet guitar",
         ("Original", "Compressed", "Overcooked")),
        (6, "room-reverb", from_film, "One clap, dry, in a small room and in a big hall"),
        (7, "saturation", from_film, "A guitar riff, clean, saturated, then bit-crushed"),
        (8, "chorus", from_film, "One voice turns into a choir of itself"),
        (9, "flanger", from_film, "A flanger sweeping through drums and guitar"),
        (10, "echoes", from_film, "Delay repeats a guitar chord, quieter each time"),
        (11, "mid-side", from_film, "A stereo mix, taken apart",
         ("Mid", "Side", "Together")),
        (12, "foldover", from_film, "Notes climb to the sampling limit, then fold back down"),
        (13, "four-waveforms", px_waveforms, "Four basic waveforms",
         ("Sine", "Triangle", "Square", "Saw")),
    ],
    "if-astrophysicists-built-guitar-pedals": [
        (2, "clean-riff", from_film, "A guitar riff, before any pedal"),
        (3, "held-and-plucked", from_film, "A guitar riff, its last chord fading two ways",
         ("Long sustain", "Short sustain")),
        (4, "tape-slowdown", from_film, "Slowed like tape, a guitar riff gets longer and lower",
         ("Normal", "Half speed")),
        (5, "pulsar-and-gate", from_film, "Steady pulses",
         ("Pulsar ticks", "Gated guitar")),
        (6, "tape-stop", from_film, "A guitar riff, then a tape stop"),
        (7, "chirp-and-riser", from_film, "Rising sweeps (the merger is a model, stretched to 3 seconds)",
         ("Merger", "Riser")),
        (8, "light-echo", from_film, "A guitar riff, then the reverb of a church"),
        (9, "multi-tap", from_film, "A guitar riff, its last chord heard four times"),
        (10, "microlensing-swell", from_film, "A riff swelling in the shape of a microlensing light curve"),
        (11, "dispersion-and-spring", from_film, "Highs arrive first, lows later",
         ("Click, then sweep", "Spring reverb")),
        (12, "resonators", from_film, "Noise bursts, the last one through C-chord resonators"),
        (13, "de-reverb", ped_de_reverb, "De-reverb leaves just the dry clap",
         ("Big room", "De-reverbed")),
    ],
    "physics-did-it-first": [
        (3, "waveforms", phys_waveforms, "Three basic waveforms",
         ("Sine", "Square", "Saw")),
        (4, "near-and-far", from_film, "Walking round the corner from a party"),
        (5, "resonance-q", from_film, "A synth’s filter, Q turned up push by push"),
        (6, "detune", phys_detune, "Detuned tones beat against each other",
         ("Two tones 3 Hz apart", "Supersaw")),
        (7, "doppler-and-leslie", from_film, "The Doppler effect, on the road and in a speaker",
         ("Siren passing", "Leslie organ")),
        (8, "plucked-string", from_film, "A pluck’s echoes, faster until they are a note"),
        (9, "drift", phys_drift, "Oscillator drift",
         ("Steady", "Drifting")),
        (10, "open-strings", from_film, "Open strings answer a piano note"),
        (11, "chaos-lfo", phys_chaos_lfo, "A chaotic LFO never repeats",
         ("Regular", "Chaotic")),
        (12, "click-and-tone", from_film, "Short and long",
         ("Click", "Tone")),
    ],
    "how-music-taught-me-gradient-descent": [
        (2, "home", gd_home, "Home",
         ("One by one", "As a chord")),
        (3, "distance-from-home", gd_distance, "C, Am, F, then G7"),
        (5, "deceptive-cadence", gd_deceptive, "C, G7, then Am"),
        (6, "saddle-point", gd_saddle, "Ddim7 can tip four ways",
         ("To C", "To E♭", "To G♭", "To A")),
        (7, "global-minimum", gd_global, "C, G7, then C"),
        (8, "mirror-paths", gd_mirror, "Two paths home, mirror images of each other",
         ("G7 to C", "Fm6 to C")),
        (9, "three-slopes", gd_three_slopes, "Three slopes down to C",
         ("G7 to C", "Fm6 to C", "B♭ to C")),
        (11, "small-and-tall-hill", gd_hills, "The taller the hill, the harder the landing",
         ("Small hill", "Tall hill")),
    ],
    "how-jazz-taught-me-multi-resolution-analysis": [
        (4, "skeleton-then-jazz", jz_skeleton, "The same chord path, plain and jazzed up",
         ("Plain", "Jazz")),
        (5, "inside-and-outside", jz_colours, "Colours from inside the key, then from outside",
         ("G13 to Cmaj9", "G7alt to Cmaj9")),
        (6, "two-five-one", jz_two_five_one, "Dm7, G7, Cmaj7"),
        (7, "circle-of-fifths", jz_circle, "E7, A7, D7, G7, then C"),
        (8, "zoomed-out", jz_zoom_out, "Zoomed out, just the roots walk home",
         ("Busy", "Zoomed out")),
    ],
    "attention-is-all-your-bass-needs": [
        (2, "sidechain-pump", from_film, "Kick, bass and chords",
         ("No ducking", "Pumping")),
        (3, "kick-and-bass-overlap", at_overlap, "Kick and bass crowd the same lows (headphones help)",
         ("Kick", "Bass", "Both")),
        (4, "gate-dimmer", at_gate, "A pad multiplied by a gate that opens and closes",
         ("Pad", "Gated")),
        (5, "voice-ducking", from_film, "Music that ducks whenever a voice speaks"),
        (6, "multiband-ducking", at_multiband, "Ducking everything, or only the lows so the highs stay put",
         ("Whole mix", "Low band only")),
    ],
    "your-ai-audio-tools-have-image-twins": [
        (3, "stems", from_film, "One bar of a song, and its stems",
         ("Mix", "Vocals", "Drums", "Bass", "Keys")),
        (4, "spectral-repair", from_film, "A cough painted out of a vocal",
         ("Before", "After")),
        (5, "noise-to-tone", ai_noise_to_tone, "Noise, filtered tighter and tighter until a pitch emerges"),
        (6, "restored-highs", from_film, "AI guesses the highs a song lost",
         ("Before", "After")),
        (7, "tape-vs-stretch", ai_stretch, "Slower two ways",
         ("Original", "Slowed like tape", "Time-stretched")),
        (7, "stretch-gaps", from_film, "A voice stretched to twice its length",
         ("With gaps", "Gaps filled in")),
        (8, "voice-to-violin", ai_timbre, "One melody, from voice to violin",
         ("Sung", "Violin")),
        (9, "one-band-at-a-time", from_film, "Six learned filters, low to high, then the whole song"),
    ],
    "diffusion-models-are-filter-sweeps": [
        (2, "white-noise", from_film, "Noise, then only its lows, then only its highs"),
        (3, "filter-denoise", from_film, "A noisy band, cleaned up two ways",
         ("Under hiss", "Low-passed", "Hiss removed")),
        (4, "opening-sweep", from_film, "Chords come out of noise, lows first"),
        (5, "envelope-schedules", from_film, "One chord, two filter envelopes",
         ("Fast", "Slow")),
        (6, "three-seeds", df_seeds, "One patch, three random seeds, three different hits",
         ("Seed 1", "Seed 2", "Seed 3")),
        (7, "three-patches", from_film, "One noise source, three patches",
         ("Wind", "Surf", "Hi-hats")),
        (8, "noise-to-melody", from_film, "Noise sinks away and a song comes out"),
    ],
    "music-through-computer-vision": [
        (2, "twinkle", cv_twinkle, "Twinkle Twinkle, the tune drawn in the spectrogram"),
        (3, "three-classes", cv_classes, "Three classes, three shapes",
         ("Piano", "Voice", "Snare")),
        (4, "piano-and-bass", cv_piano_bass, "Piano and bass together"),
        (5, "stem-masks", cv_masks, "A mix and each of its stems alone",
         ("Mix", "Vocal", "Drums", "Bass")),
        (6, "cross-or-bounce", cv_cross, "Two scales passing",
         ("One timbre", "Two timbres")),
        (7, "new-key", cv_transpose, "Twinkle",
         ("In C", "In E")),
    ],
    "sample-rate-is-resolution": [
        (2, "sampled-chord", from_film, "A chord sampled more and more often"),
        (4, "aliasing-sweep", from_film, "A rising pitch",
         ("True tone", "Sampled too slowly")),
        (5, "filtered-sweep", from_film, "Filtered first, a rising tone stops at the limit"),
        (6, "bit-depth", from_film, "One note dying away",
         ("8 levels", "16-bit")),
        (8, "speech-16k", sr_speech, "A voice as a 16 kHz speech model hears it",
         ("Full quality", "16 kHz")),
        (8, "missed-by-16k", from_film, "A voice, then what a 16 kHz model misses of it, turned up"),
    ],
    "every-mix-is-a-3d-scene": [
        (2, "ear-delay", sc_ear_delay, "Clicks reaching one ear 0.66 ms early (headphones)",
         ("Left first", "Right first")),
        (2, "click-slowed", from_film, "One click, then a thousand times slower (headphones help)"),
        (3, "panning", sc_panning, "Three parts placed across the stereo field",
         ("Guitar left", "Vocal centre", "Keys right", "All three")),
        (4, "near-and-far", from_film, "A voice down a hall, then at your ear (headphones help)"),
        (6, "moving-sound", from_film, "A voice moves left, then right (headphones help)"),
        (6, "rendered-for", from_film, "One bar of a band, rendered three ways (headphones help)",
         ("Headphones", "Soundbar", "Cinema")),
        (7, "staged-mix", from_film, "Left side, right side, then the whole room (headphones help)"),
    ],
    "mastering-is-photo-editing": [
        (2, "compression", from_film, "A loud bar, then a quiet one",
         ("Original", "Compressed")),
        (3, "clipping", from_film, "One bar of a song",
         ("Clean", "Clipped")),
        (4, "eq-matching", ms_eq_match, "Three tracks EQ’d to match",
         ("Dark", "Harsh", "Boomy", "Dark, EQ’d", "Harsh, EQ’d", "Boomy, EQ’d")),
        (4, "eq-before-after", from_film, "One song, less mud and more air",
         ("Before EQ", "After EQ")),
        (5, "normalisation", from_film, "Three tracks in a row",
         ("Uneven", "Normalised")),
        (6, "dither", from_film, "A last chord fading out",
         ("Too few levels", "With a little noise")),
        (7, "squashed-master", from_film, "A song squashed flat, then turned down"),
    ],
    "how-mp3-taught-me-jpeg": [
        (2, "mp3-quality", mp_quality, "One loop squeezed into MP3 at two sizes",
         ("Original", "Good MP3", "Tiny MP3")),
        (2, "dropped-by-mp3", from_film, "What MP3 drops, turned up, then what it keeps"),
        (3, "built-from-frequencies", from_film, "One chord, made of many waves or of a few",
         ("All 64", "The ten strongest")),
        (4, "flac-residual", from_film, "One bar of music, and the little that FLAC has to store",
         ("Original", "Prediction errors")),
        (5, "pre-echo", from_film, "One snare hit, stretched to eight times its length",
         ("Original", "Tiny MP3")),
        (6, "14-bands", mp_bands14, "A voice rebuilt from just 14 band levels",
         ("Voice", "14 bands")),
        (7, "masking", from_film, "A loud note hides quiet ones that never stop"),
        (8, "dither", mp_dither_steps, "A tone at only a few levels",
         ("Steps", "Dithered")),
        (9, "scrambled-phase", from_film, "Drums melt when only their phase is scrambled"),
    ],
    "your-favourite-edm-is-full-of-beats": [
        (2, "two-beats", from_film, "A beat in music, and a beat in physics",
         ("The pulse", "The wobble")),
        (3, "beats-440-444", edm_beats, "Two notes 4 Hz apart pulse 4 times a second",
         ("440 Hz", "444 Hz", "Both")),
        (4, "supersaw", from_film, "A trance lead",
         ("One saw", "Seven saws")),
        (5, "detune-octaves", from_film, "The same 10-cent detune, four octaves",
         ("A2", "A3", "A4", "A5")),
        (6, "mono-bass", from_film, "Eighth notes on a low A (headphones help)",
         ("One layer", "With a detuned copy")),
        (7, "kick-and-bass", from_film, "Kick and bass (headphones help)",
         ("3 Hz apart", "In tune")),
        (8, "tempered-fifth", edm_piano_fifth, "A piano’s fifth beats slowly, a pure fifth is still",
         ("Piano fifth", "Pure fifth")),
    ],
    "the-vocoder-started-as-a-phone-trick": [
        (2, "synth-talks", from_film, "A vocoder makes a synth chord speak a voice’s words",
         ("Voice", "Synth chord", "Vocoded")),
        (3, "ten-bands", from_film, "A voice rebuilt from 10 band levels on a buzz",
         ("Voice", "10 bands")),
        (4, "voder-vowels", vc_voder, "A Voder-style buzz"),
        (5, "scrambled-call", from_film, "Scrambled band levels, then the right ones"),
        (6, "robot-sings", from_film, "A vocoder sings the start of Beethoven’s Ode to Joy"),
        (7, "robot-names", from_film, "A vocoder calls out the six names"),
        (8, "robot-voice", from_film, "A voice that turns into a robot halfway"),
        (10, "vocoder", vc_robot, "Vocoder"),
        (10, "talk-box", vc_talkbox, "Talk box"),
        (10, "auto-tune", vc_autotune, "A sung line, then hard Auto-Tune snapping it to the notes"),
    ],
    "the-universe-plays-in-tune": [
        (2, "kepler-orbit", un_kepler, "An elliptical orbit as pitch"),
        (3, "string-ratios", un_string, "A string’s overtones and the intervals they make",
         ("1×", "2×", "3×", "2:1 octave", "3:2 fifth")),
        (4, "jupiter-moons", un_jupiter, "Io, Europa and Ganymede",
         ("As beats", "As notes")),
        (5, "neptune-pluto", un_neptune_pluto, "Two orbits sped up into notes make a fifth",
         ("Pluto", "Neptune", "Together")),
        (6, "trappist-1", un_trappist, "TRAPPIST-1’s seven planets as notes, added from the outermost in"),
        (7, "three-against-two", from_film, "Neptune’s 3 against Pluto’s 2"),
        (8, "first-chord", un_first_chord, "A low note, then tones near 2× and 3× join"),
        (9, "ratios-realign", un_ratios, "Ratios as rhythms realign every 2, 3 and 8 beats",
         ("2:1", "3:2", "8:5")),
    ],
    "8-flavours-of-major-and-minor": [
        (2, "major-then-minor", hm_major_minor, "Flatten C major’s 3rd, 6th and 7th",
         ("Major", "Minor")),
        (3, "three-switches", from_film, "The 3rd, the 6th, then the 7th, over C",
         ("Flat to natural", "Natural to flat")),
        (4, "four-majors", hm_four_majors, "The 4 majors",
         ("Major", "Mixolydian", "Harmonic major", "Melodic major")),
        (4, "four-minors", hm_four_minors, "The 4 minors",
         ("Melodic minor", "Dorian", "Harmonic minor", "Natural minor")),
        (5, "one-switch-walk", from_film, "From major to natural minor, one note at a time"),
        (6, "opposite-corners", from_film, "From natural minor to major, all three notes at once"),
        (7, "modulate", hm_modulate, "Modulating one switch at a time",
         ("Major", "Harmonic major", "Natural minor", "Melodic major", "Mixolydian")),
    ],
    "negative-harmony": [
        (3, "c-major-mirrored", ng_mirror_chord, "Mirrored, E becomes E♭",
         ("C major", "C minor")),
        (4, "g7-and-fm6", ng_g7_fm6, "A chord and its mirror image",
         ("G7", "Fm6")),
        (5, "same-pull", ng_same_pull, "The same pull home",
         ("G7 to C", "Fm6 to C")),
        (6, "key-flips", ng_key_flip, "A scale and its mirror image",
         ("C major, going up", "C minor, coming down")),
        (7, "chord-twins", ng_twins, "Six chords, each followed by its mirror twin",
         ("C and Cm", "Dm and B♭", "Em and A♭", "F and Gm", "G and Fm", "Am and E♭")),
        (8, "progression-mirrored", ng_progression, "C, Am, F, G, then mirrored"),
    ],
    "two-mirrors": [
        (2, "flip-every-switch", from_film, "The 3rd, 6th and 7th of C major flip, all at once"),
        (3, "across-the-axis", from_film, "Every note of C major glides to its mirror note"),
        (4, "where-they-agree", from_film, "Pairs both mirrors agree on",
         ("Major", "Natural minor", "Melodic minor", "Melodic major")),
        (5, "where-they-split", from_film, "Harmonic major and its two mirrors",
         ("Harmonic major", "Dorian", "Harmonic minor")),
        (7, "flip-then-swap", from_film, "Harmonic major flipped, then its 6th and 7th swapped"),
    ],
    "4-doors-into-c": [
        (2, "dim7-inversions", dr_inversions, "Ddim7 in four inversions"),
        (3, "lower-one-note", from_film, "Ddim7 with one note lowered",
         ("To G7", "To B♭7", "To D♭7", "To E7")),
        (4, "front-door", from_film, "G7 to C"),
        (5, "side-door", from_film, "D♭7 to C"),
        (6, "back-door", from_film, "B♭7 to C"),
        (7, "secret-door", from_film, "E7 to C"),
        (8, "four-homes", from_film, "One dominant, four homes",
         ("To C", "To E♭", "To G♭", "To A")),
        (9, "three-dim7s", dr_three_dims, "Cdim7, C♯dim7, Ddim7, then E♭dim7"),
    ],
    "the-brightness-ladder": [
        (2, "white-key-modes", br_white_keys, "The white keys from each starting note",
         ("C Ionian", "D Dorian", "E Phrygian", "F Lydian", "G Mixolydian", "A Aeolian", "B Locrian")),
        (3, "brightest", from_film, "Bright modes on C, each one note flatter than the last",
         ("Lydian", "Ionian", "Mixolydian")),
        (4, "darkest", from_film, "Dark modes on C, each one note flatter than the last",
         ("Dorian", "Aeolian", "Phrygian", "Locrian")),
        (5, "fingerprints", br_fingerprints, "Each mode’s fingerprint note, over C",
         ("Lydian ♯4", "Mixolydian ♭7", "Dorian ♮6", "Phrygian ♭2", "Locrian ♭5")),
        (6, "loops-to-lydian", from_film, "C Locrian, its C sung down to B, then B Lydian"),
        (7, "seven-clicks", from_film, "From C Lydian, seven clicks down to B Lydian"),
    ],
    "harmonic-minors-ladder": [
        (2, "one-raised-note", from_film, "Raise C minor’s B♭ to B",
         ("Natural minor", "Harmonic minor")),
        (3, "seven-rotations", hl_rotations, "C harmonic minor started on each of its notes",
         ("Harmonic minor", "Locrian ♮6", "Ionian ♯5", "Dorian ♯4", "Phrygian dominant", "Lydian ♯2", "Ultralocrian")),
        (4, "brightest", hl_brightest, "The three brightest, on C",
         ("Lydian ♯2", "Ionian ♯5", "Dorian ♯4")),
        (5, "darkest", hl_darkest, "The four darkest, on C",
         ("Harmonic minor", "Phrygian dominant", "Locrian ♮6", "Ultralocrian")),
        (6, "phrygian-dominant", from_film, "A sung melody in C Phrygian dominant"),
    ],
    "i-accidentally-discovered-a-scale": [
        (2, "locrian-flat-4", ds_locrian_b4, "Lower C Locrian’s F",
         ("Locrian", "Locrian ♭4")),
        (3, "every-note-flat", ds_all_flat, "Flatten every note of C major but C",
         ("Major", "All flattened")),
        (4, "same-notes", ds_db_melodic, "The same notes from a different root",
         ("D♭ melodic minor", "Altered, from C")),
        (5, "c7-to-c7alt", ds_c7alt, "C7alt adds ♭9, ♯9, ♯11 and ♭13",
         ("C7", "C7alt")),
        (6, "c7alt-to-f", ds_resolve, "C7alt to F"),
        (7, "snap-home", ds_snap, "Further out, harder landing",
         ("C9 to F", "C7alt to F")),
    ],
    "8-things-that-make-me-love-a-song-instantly": [
        (2, "seven-eight", from_film, "7/8, counted 2+2+3"),
        (2, "three-against-four", from_film, "3 against 4"),
        (3, "odd-groups", lv_odd_groups, "Even bars counted in odd groups",
         ("12: 2-2-3, 2-3", "16: 3-2-2, 3-2-2-2")),
        (4, "call-and-response", from_film, "A singer’s call rises, a piano’s answer falls"),
        (5, "contrary-motion", from_film, "Melody climbs while the bass falls, then the reverse, closing on C"),
        (6, "chromatic-line", from_film, "C, Cmaj7, C7, F"),
        (7, "borrowed-notes", lv_borrowed, "Borrowing E♭, A♭ and B♭ from C minor",
         ("C major", "C minor")),
        (8, "minor-plagal", lv_minor_plagal, "Minor plagal",
         ("F to C", "Fm to C")),
        (8, "falling-a-flat", from_film, "F, Fm, then C, the falling note sung"),
        (9, "mario-cadence", from_film, "A♭, B♭, C"),
        (10, "colour-notes", from_film, "Colour notes over C",
         ("Phrygian ♭2", "Lydian ♯4", "Aeolian ♭6")),
        (11, "suspension", from_film, "C minor, Gsus4, G, then C minor"),
        (12, "secondary-dominant", from_film, "D7 to G7 to C"),
        (13, "tritone-sub", from_film, "D7, D♭7, then C"),
        (13, "same-two-notes", from_film, "G7 turns into D♭7 while F and B stay"),
    ],
    "sound-plus-sound-equals-silence": [
        (3, "tone-and-copy", from_film, "A tone’s copy joins in step, slides half a wave, then leaves"),
        (5, "flanger-sweep", from_film, "A guitar through a flanger, sweeping up and down"),
        (6, "anti-noise", from_film, "A song in a plane, then anti-noise joins in"),
        (7, "two-speakers", from_film, "Walking past two speakers that play one tone"),
        (9, "black-holes", from_film, "Two black holes merging (a model, slowed and raised)"),
    ],
    "the-bass-that-isnt-there": [
        (3, "tones-in-a-note", from_film, "A bass note, then five of the tones inside it, one by one"),
        (4, "missing-fundamental", from_film, "A bass line (headphones help)",
         ("Original", "Fundamentals removed")),
        (5, "phone-call", from_film, "A man’s voice goes onto the phone mid-sentence"),
        (7, "distorted-808", from_film, "One bar with an 808 (headphones help)",
         ("Clean", "Clean on a phone", "Distorted on a phone")),
        (8, "two-organ-pipes", from_film, "Two organ pipes a fifth apart",
         ("Lower", "Upper", "Together")),
        (9, "three-notes-one-low", from_film, "Three notes glide into tune, and a low one seems to join"),
    ],
    "the-endlessly-rising-tone": [
        (2, "stacked-octaves", from_film, "One note, then the same note in many octaves, all rising"),
        (4, "endless-staircase", from_film, "Every step goes up, yet it ends where it began"),
        (5, "risset-rhythm", from_film, "A drum beat that keeps speeding up"),
        (7, "two-risers", from_film, "One build-up, two ways to climb",
         ("Normal riser", "Shepard riser")),
    ],
    "vinyls-eq-is-gamma-correction": [
        (2, "groove-limits", from_film, "On a record cut flat",
         ("Bass makes the needle jump", "Treble sinks into the noise")),
        (3, "bend-and-unbend", from_film, "Bass turned down and treble up, then both turned back"),
        (4, "less-crackle", from_film, "The same music on the same worn record",
         ("Without the curve", "With the curve")),
        (7, "radio-tape-phone", from_film, "First without the curve, then with it",
         ("FM radio", "Cassette", "Phone call")),
        (8, "curve-in-inverse-out", from_film, "A crackling record as stored, then as played back"),
    ],
    "your-room-is-an-eq": [
        (2, "notes-that-fit", from_film, "A voice slides up, and the notes that fit ring out"),
        (3, "dead-spot", from_film, "One held note, while you walk through a dead spot"),
        (4, "your-seat", from_film, "The same five notes",
         ("What the speaker plays", "What your seat hears")),
        (6, "bowed-plate", from_film, "A bowed, sand-covered plate, then a higher mode"),
        (7, "cut-boost-move", from_film, "One loop in your room, changed halfway",
         ("Peak cut", "Null boosted", "Seat moved")),
        (8, "string-modes", from_film, "A guitar string ringing whole, in halves, then in thirds"),
    ],
    "auto-tune-came-from-oil-exploration": [
        (2, "thump-and-echoes", from_film, "A thump, then an echo from each layer"),
        (3, "sing-in-tune", from_film, "One sung note, a little too low, then in tune"),
        (4, "later-and-lower", from_film, "The later the match, the lower the note"),
        (5, "sung-and-corrected", from_film, "The five notes of the drawing",
         ("Sung", "Corrected")),
        (6, "glide-and-jump", from_film, "One sung tune",
         ("Glides like a singer", "Jumps like a machine")),
    ],
    "zoom-doesnt-compress-distance-does": [
        (2, "near-and-far", from_film, "A piano fades with distance, its hall stays",
         ("Up close", "Ten times as far")),
        (5, "too-close", from_film, "A voice comes too close to the mic, and its bass swells"),
        (6, "reverb-swell", from_film, "A piano stays as loud, the hall behind it swells"),
        (7, "valley-echoes", from_film, "Three notes, with a valley behind them",
         ("Close by", "From far away, turned up")),
    ],
    "the-circle-of-fifths-hides-a-keyboard": [
        (2, "white-and-black", from_film, "Neighbours on the circle, then sorted into a scale",
         ("Seven white keys", "Five black keys")),
        (3, "one-note-up", from_film, "C, G, then D major, one more note raised each time"),
        (5, "every-key", from_film, "One chord for every key, clockwise from C"),
        (6, "dorian-mirror", from_film, "D Dorian, up and down at once"),
        (8, "back-to-c", from_film, "From C until C comes back",
         ("Steps of 7", "Steps of 4", "Steps of 3")),
    ],
}
def entries(clips):
    """CLIPS rows as (slide, name, make, label, part labels or ())."""
    for row in clips:
        yield row if len(row) == 5 else (*row, ())


MAKERS = {(slug, name): (make, parts) for slug, clips in CLIPS.items() for _, name, make, _, parts in entries(clips)}


def yaml_str(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def write_front_matter():
    """Rewrite the `sounds:` list at the end of each topic's front matter from CLIPS."""
    for slug, clips in CLIPS.items():
        path = os.path.join("_notes", f"{slug}.md")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        end = text.index("\n---\n", 3)
        lines = text[4:end].split("\n")
        if "sounds:" in lines:  # drop the old list: from `sounds:` to the next top-level key
            i = lines.index("sounds:")
            j = i + 1
            while j < len(lines) and (lines[j].startswith(" ") or not lines[j]):
                j += 1
            lines = lines[:i] + lines[j:]
        block = ["sounds:"]
        for slide, name, _, label, parts in entries(clips):
            shown = [p for p in parts if p]
            if shown:  # files <name>.1.m4a, <name>.2.m4a … in this order; the label is the lead line
                block += [f"  - slide: {slide}", f"    name: {name}", f"    label: {yaml_str(label)}",
                          f"    parts: [{', '.join(yaml_str(p) for p in shown)}]"]
            else:
                block += [f"  - slide: {slide}", f"    file: {name}.m4a", f"    label: {yaml_str(label)}"]
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n" + "\n".join(lines + block) + text[end:])
        print(f"{path}: {len(clips)} clips")


def parts_of(x, n):
    """The n pieces a clip was joined from: its top-level parts or, if that count is off,
    their parts in turn (e.g. two pairs of scales → four scales). Stereo pairs up L and R."""
    if isinstance(x, tuple):
        return list(zip(parts_of(x[0], n), parts_of(x[1], n)))
    ps = list(getattr(x, "parts", ()))
    if len(ps) == n:
        return ps
    if ps and all(getattr(p, "parts", ()) for p in ps) and sum(len(p.parts) for p in ps) == n:
        return [q for p in ps for q in p.parts]
    inner = "+".join(str(len(getattr(p, "parts", ()))) for p in ps)
    raise ValueError(f"{n} part labels, but the clip has {len(ps)} parts" + (f" ({inner} one level down)" if ps else ""))


def render(job):
    slug, name = job
    make, labels = MAKERS[job]
    raw = make()
    pieces = [p for p, label in zip(parts_of(raw, len(labels)), labels) if label] if labels else []
    whole = os.path.join(OUT, slug, f"{name}.m4a")
    for old in glob.glob(os.path.join(OUT, slug, f"{name}.*.m4a")) + ([whole] if pieces else []):
        if os.path.exists(old):  # files from an earlier version: parts of a now-whole clip, or vice versa
            os.remove(old)
    # One gain for the whole clip: every part keeps the loudness it has within it.
    paths = [os.path.join(OUT, slug, f"{name}.{k}.m4a") for k in range(1, len(pieces) + 1)] or [whole]
    shape = (lambda g: [finish_part(p, g) for p in pieces]) if pieces else (lambda g: [finish(raw, g)])
    loud, peak = meter_samples(pieces or [raw])
    budget = 0.0 if name in NO_LIMITER else LIMIT_DB
    margin = extra = 0.0  # learnt from the encoded files: codec overshoot, loudness the limiter took
    for _ in range(8):
        ceiling = CEILING_DBTP - margin
        g = TARGET_LUFS + extra - loud
        over = peak + g - ceiling  # dB of limiting that gain would need
        bound = over > budget
        if bound:
            g -= over - budget
        outs = shape(10 ** (g / 20))
        if over > 0 and budget:
            outs = [limit(o, 10 ** (ceiling / 20)) for o in outs]
        for o, p in zip(outs, paths):
            write_m4a(o, p)
        got, tp = meter(paths)
        if tp > CEILING_DBTP:
            margin += tp - CEILING_DBTP + 0.1
        elif not bound and abs(got - TARGET_LUFS) > 0.3:
            extra += TARGET_LUFS - got
        else:
            break
    else:
        raise ValueError(f"no level found: {got:.1f} LUFS, {tp:.1f} dBTP")
    lim = f", limited {min(over, budget):.1f} dB" if over > 0 and budget else ""
    what = f"{os.path.join(OUT, slug, name)}.1-{len(pieces)}.m4a" if pieces else whole
    return f"{what}  {got:5.1f} LUFS  {tp:5.1f} dBTP{lim}{' (peak-bound)' if bound else ''}"


def main(argv):
    if "--front-matter" in argv:
        return write_front_matter()
    only = argv[1:]  # topic slugs or parts of clip names; none = everything
    jobs = [(slug, name) for slug, clips in CLIPS.items() for _, name, make, _, _ in entries(clips)
            if make is not from_film and (not only or any(o == slug or o in name for o in only))]
    failed = 0
    with ProcessPoolExecutor() as pool:
        futures = {pool.submit(render, job): job for job in jobs}
        for fut in futures:
            try:
                print(fut.result(), flush=True)
            except Exception as e:  # report and carry on with the other clips
                failed += 1
                print(f"FAILED {futures[fut]}: {type(e).__name__}: {e}", flush=True)
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main(sys.argv)
