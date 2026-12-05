---
title: Diffusion models are filter sweeps
order: 8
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
    label: "White noise: every frequency at the same strength"
  - slide: 3
    file: filter-denoise.m4a
    label: "A melody under hiss, then low-passed: most of the hiss is gone"
    parts: ["Under hiss", "Low-passed"]
  - slide: 4
    file: opening-sweep.m4a
    label: "A chord behind a filter that opens: from blur to full detail"
  - slide: 5
    file: envelope-schedules.m4a
    label: "One note, three filter envelopes: fast, medium, slow"
    parts: ["Fast", "Medium", "Slow"]
  - slide: 6
    file: three-seeds.m4a
    label: "One patch, three random seeds: three different hits"
    parts: ["Seed 1", "Seed 2", "Seed 3"]
  - slide: 7
    file: three-patches.m4a
    label: "One noise source, three patches: wind, surf, then hi-hats"
    parts: ["Wind", "Surf", "Hi-hats"]
  - slide: 8
    file: noise-to-melody.m4a
    label: "Pure noise, denoised step by step until a melody appears"
---

Noise drowns an image’s fine detail first, so a diffusion model tends to rebuild coarse structure first and fine detail last. Researchers describe this as approximate spectral autoregression: generation that moves from low to high frequencies.

To a synth player, that is a low-pass filter opening.

The carousel maps the rest: noise as the shared starting point, the denoiser as a learned filter, the noise schedule as a filter envelope, seeds and prompts as patches, and Riffusion, which fine-tuned Stable Diffusion to paint spectrograms.
