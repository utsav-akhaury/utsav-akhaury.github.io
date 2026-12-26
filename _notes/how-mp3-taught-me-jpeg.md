---
title: How MP3 taught me JPEG
order: 16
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
  - slide: 2
    file: dropped-by-mp3.m4a
    label: "What MP3 drops, turned up, then what it keeps"
  - slide: 3
    name: built-from-frequencies
    label: "One chord, made of many waves or of a few"
    parts: ["All 64", "The ten strongest"]
  - slide: 4
    name: flac-residual
    label: "One bar of music, and the little that FLAC has to store"
    parts: ["Original", "Prediction errors"]
  - slide: 5
    name: pre-echo
    label: "One snare hit, stretched to eight times its length"
    parts: ["Original", "Tiny MP3"]
  - slide: 6
    name: 14-bands
    label: "A voice rebuilt from just 14 band levels"
    parts: ["Voice", "14 bands"]
  - slide: 7
    file: masking.m4a
    label: "A loud note hides quiet ones that never stop"
  - slide: 8
    name: dither
    label: "A tone at only a few levels"
    parts: ["Steps", "Dithered"]
  - slide: 9
    file: scrambled-phase.m4a
    label: "Drums melt when only their phase is scrambled"
---

MP3 is JPEG, FLAC is PNG, a vocoder is a mosaic. Here are 7 codec twins.
