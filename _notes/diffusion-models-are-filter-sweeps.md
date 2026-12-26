---
title: Diffusion models are filter sweeps
order: 9
music: production
category: ai
description: "One slide in my AI twins post compared diffusion to subtractive synthesis. This is the deep dive."
alt:
  - "Diffusion models are filter sweeps: a low-pass filter opening beside an image forming from blurry shapes to detail."
  - "Both start from noise: white noise beside pixel noise, each with a flat spectrum."
  - "Filter = denoiser: noise through a low-pass curve beside a noisy image cleaned up by a network."
  - "The sweep: a filter opening over time beside the model’s guess sharpening from shapes to fine detail."
  - "Schedule = envelope: a filter envelope’s rising cutoff beside a diffusion model’s noise schedule."
  - "Seed = new noise: one patch giving three different hits beside one prompt giving three different images."
  - "Prompt = patch: synth knobs shaping a filter beside a text prompt steering an image."
  - "Full circle: a spectrogram played back as sound beside noise denoised into a spectrogram."
  - "Where it breaks: one fixed filter curve beside a large learned network."
sounds:
  - slide: 2
    file: white-noise.m4a
    label: "Noise, then only its lows, then only its highs"
  - slide: 3
    name: filter-denoise
    label: "A noisy band, cleaned up two ways"
    parts: ["Under hiss", "Low-passed", "Hiss removed"]
  - slide: 4
    file: opening-sweep.m4a
    label: "Chords come out of noise, lows first"
  - slide: 5
    name: envelope-schedules
    label: "One chord, two filter envelopes"
    parts: ["Fast", "Slow"]
  - slide: 6
    name: three-seeds
    label: "One patch, three random seeds, three different hits"
    parts: ["Seed 1", "Seed 2", "Seed 3"]
  - slide: 7
    name: three-patches
    label: "One noise source, three patches"
    parts: ["Wind", "Surf", "Hi-hats"]
  - slide: 8
    file: noise-to-melody.m4a
    label: "Noise sinks away and a song comes out"
---

Noise drowns an image’s fine detail first, so a diffusion model tends to rebuild coarse structure first and fine detail last. Researchers describe this as approximate spectral autoregression: generation that moves from low to high frequencies.

To a synth player, that is a low-pass filter opening.

The carousel maps the rest: noise as the shared starting point, the denoiser as a learned filter, the noise schedule as a filter envelope, seeds and prompts as patches, and Riffusion, which fine-tuned Stable Diffusion to paint spectrograms.
