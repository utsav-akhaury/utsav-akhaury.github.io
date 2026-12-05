---
title: How sound taught me pixels
order: 1
music: production
category: signal-processing
description: Every plugin in my DAW has a twin in computer vision.
alt:
  - "Title: How sound taught me pixels. A cyan sound wave turns into the same wave drawn as stripes."
  - "How I’m wired: piano and production, electronics engineering and an astrophysics PhD patch into signal processing."
  - "One idea, three signals: sound is 1D over time, an image is 2D over space, and video is 3D, both at once."
  - "EQ = image filtering: low-pass and high-pass on a sound’s 1D spectrum and an image’s 2D spectrum. Blur vs edges."
  - "Compression = tone mapping: a compressor curve beside an image tone curve, and a clipped sky vs a tone-mapped one."
  - "Reverb = motion blur: a clap convolved with a room’s impulse response; a photo convolved with a shaky-hand kernel."
  - "Saturation = S-curves: soft curves round a sine and add photo contrast; hard steps give bit-crushing and posterising."
  - "Chorus = misaligned copies: three slightly late, wobbling waves, and a test card on an old CRT with its colours off."
  - "Flanger = soap-bubble colours: a comb filter’s moving notches beside a soap film where some colours cancel."
  - "Delay = ghosting: a pluck with fading echoes, an image with a shifted ghost copy, and fading motion trails."
  - "Mid/side = luma/chroma: left/right become mid (shared) and side (width); an image becomes sharp brightness, blocky colour."
  - "Foldover = moiré: harmonics above the Nyquist limit fold back as fake notes; aliased rings; wheels spinning backwards."
  - "Waveforms = stripes: sine, triangle, square and saw with their harmonics, and the same four drawn as stripes."
sounds:
  - slide: 4
    name: eq-blur-and-edges
    label: "Low-pass blurs a loop, high-pass keeps its edges"
    parts: ["Original", "Blur", "Edges"]
  - slide: 5
    name: compression
    label: "Compression pulls loud and soft notes closer together"
    parts: ["Original", "Compressed"]
  - slide: 6
    name: room-reverb
    label: "A room smears a clap"
    parts: ["Dry", "In a room"]
  - slide: 7
    name: saturation
    label: "A tone rounded off softly, then crushed into steps"
    parts: ["Clean", "Saturated", "Bit-crushed"]
  - slide: 8
    name: chorus
    label: "Chorus adds wobbling, slightly late copies of a synth line"
    parts: ["Dry", "Chorused"]
  - slide: 9
    name: flanger
    label: "A flanger sweeps notches through noise and drums"
    parts: ["Noise", "Drums"]
  - slide: 10
    name: echoes
    label: "Delay repeats a pluck, quieter each time"
    parts: ["Dry", "With delay"]
  - slide: 11
    name: mid-side
    label: "A stereo mix split into its centre (mid) and its width (side)"
    parts: ["Stereo", "Mid only", "Side only"]
  - slide: 12
    name: foldover
    label: "A rising saw whose harmonics fold back as fake notes"
    parts: ["Clean", "Folding back"]
  - slide: 13
    name: four-waveforms
    label: "Four basic waveforms"
    parts: ["Sine", "Triangle", "Square", "Saw"]
---

Curiosity about electronic music led me to electronics engineering. From signals, I moved to images: a [PhD in astrophysics](/notes/an-optician-for-the-universe/), training AI to de-blur telescope images. That took me deeper into computer vision.

The two worlds merged until I could see every sound as an image: EQ is image filtering, reverb is motion blur, compression is tone mapping. Here are 10 overlaps, and counting.
