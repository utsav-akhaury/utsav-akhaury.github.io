---
title: Sample rate is resolution
order: 11
music: production
category: signal-processing
description: "44.1 kHz is a pixel grid for time. Sample too slowly and you get aliasing, the audio version of moiré. Use too few bits and smooth sounds turn into steps, like banding in a sky."
alt:
  - "Sample rate is resolution: a smooth wave measured at regular points beside a ring drawn on a coarse pixel grid."
  - "Samples are pixels: one cycle of a 1 kHz tone measured 44 times beside a smooth curve drawn in pixel squares."
  - "Two samples per wave: a fast wave caught just over twice per cycle beside the finest stripes a grid can show."
  - "Aliasing = moiré: a tone sampled too slowly traces a false slow wave; a fine ring pattern shrunk too far grows false rings."
  - "Blur before you sample: unfiltered, a tone and rings give a false low tone and false rings; filtered first, neither does."
  - "Bit depth is colour depth: a wave and a gradient at 8 levels show steps and bands; at full depth both are smooth."
  - "Hi-res vs megapixels: 96 kHz reaches far past the ~20 kHz limit of hearing; a photo with fewer pixels looks the same."
  - "Engineer’s take: a speech model listens at 16 kHz, so hears up to 8 kHz; image models see photos at 224 × 224."
sounds:
  - slide: 2
    file: sampled-chord.m4a
    label: "A chord sampled more and more often"
  - slide: 4
    name: aliasing-sweep
    label: "A rising pitch"
    parts: ["True tone", "Sampled too slowly"]
  - slide: 5
    file: filtered-sweep.m4a
    label: "Filtered first, a rising tone stops at the limit"
  - slide: 6
    name: bit-depth
    label: "One note dying away"
    parts: ["8 levels", "16-bit"]
  - slide: 8
    name: speech-16k
    label: "A voice as a 16 kHz speech model hears it"
    parts: ["Full quality", "16 kHz"]
  - slide: 8
    file: missed-by-16k.m4a
    label: "A voice, then what a 16 kHz model misses of it, turned up"
---
