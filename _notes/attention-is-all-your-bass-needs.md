---
title: Attention is all your bass needs
order: 6
music: production
category: ai
description: "That pumping bass in dance music is attention, set by hand."
alt:
  - "Attention is all your bass needs: bass moments link back to kick hits, strongest to the latest, and dip after each hit."
  - "The kick ducks the bass: kick hits on top; below, the bass volume dips after each hit and recovers, so the bass pumps."
  - "Two sounds, one space: kick and bass spectra overlap, both carrying most of their energy between about 40 and 150 Hz."
  - "A gate is a dimmer: a signal times a gate between 0 and 1 fades in and out; output = σ(control) × signal."
  - "Ducking is attention: while a voice speaks, its share of a fixed budget grows and the music’s shrinks; shares add up to 1."
  - "Multiband is channel attention: a kick turns only the low band down to 30%; eight network channels each get a 0–1 weight."
  - "Engineer’s take: four compressor knobs set by ear beside a grid of weights learned from data, and the attention formula."
sounds:
  - slide: 2
    file: sidechain-pump.m4a
    label: "Kick and bass, then with sidechain ducking: the bass pumps"
    parts: ["No ducking", "Pumping"]
  - slide: 3
    file: kick-and-bass-overlap.m4a
    label: "A kick, a bass, then both crowding the same lows (headphones help)"
    parts: ["Kick", "Bass", "Both"]
  - slide: 4
    file: gate-dimmer.m4a
    label: "A pad, then multiplied by a gate that opens and closes"
    parts: ["Pad", "Gated"]
  - slide: 5
    file: voice-ducking.m4a
    label: "Music that ducks while a voice speaks, then comes back"
  - slide: 6
    file: multiband-ducking.m4a
    label: "The whole mix ducking, then only its low band (highs stay put)"
    parts: ["Whole mix", "Low band only"]
---

Every kick turns the bass down for a moment so the two can share the low end. Neural networks do the same with gates, attention weights and channel scores: one signal decides how much of another gets through.
