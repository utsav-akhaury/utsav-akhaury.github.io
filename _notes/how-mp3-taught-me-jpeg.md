---
title: How MP3 taught me JPEG
order: 13
music: production
category: signal-processing
description: "Your music and your photos are compressed with the same trick."
alt:
  - "How MP3 taught me JPEG: sound frequencies and an 8×8 image block, each keeping a few values and dropping the rest."
  - "What codecs throw away: a song through MP3 and a photo through JPEG, ending with an ear and an eye that can’t tell."
  - "MP3 = JPEG: a slice of sound split into frequencies beside an 8×8 pixel block and its 64 frequencies."
  - "FLAC = PNG: audio samples and a photo, each stored as small prediction errors instead of raw values."
  - "Artifacts look alike: MP3 noise smeared before a drum hit beside JPEG ripples around sharp edges."
  - "Vocoder = mosaic: a voice reduced to 14 bands beside a picture reduced to coarse blocks."
  - "Masking = hidden detail: a loud note hiding a quiet one beside a sky and grass compressed with the same setting."
  - "Dither = dithering: four-level steps and dithered steps, in a sine wave and in a gradient."
  - "Phase holds the shape: drum hits melting into a wash beside two photos with their phases swapped."
sounds:
  - slide: 2
    name: mp3-quality
    label: "One loop squeezed into MP3 at two sizes"
    parts: ["Original", "Good MP3", "Tiny MP3"]
  - slide: 3
    file: built-from-frequencies.m4a
    label: "A tone built up from its frequencies, one at a time"
  - slide: 4
    name: flac-residual
    label: "FLAC stores only the prediction errors (turned up here)"
    parts: ["Original", "Prediction errors"]
  - slide: 5
    name: pre-echo
    label: "Squeezed MP3-style, noise smears in before each hit"
    parts: ["Original", "Squeezed"]
  - slide: 6
    name: 14-bands
    label: "A voice rebuilt from just 14 band levels"
    parts: ["Voice", "14 bands"]
  - slide: 7
    name: masking
    label: "A loud sound makes a soft beep vanish"
    parts: ["Beep alone", "Under the noise"]
  - slide: 8
    name: dither
    label: "A tone at only a few levels: dither trades the steps for smooth hiss"
    parts: ["Steps", "Dithered"]
  - slide: 9
    name: scrambled-phase
    label: "Same frequencies, scrambled phase: the drums become a wash"
    parts: ["Drums", "Scrambled phase"]
---

MP3 is JPEG, FLAC is PNG, a vocoder is a mosaic. Here are 7 codec twins.
