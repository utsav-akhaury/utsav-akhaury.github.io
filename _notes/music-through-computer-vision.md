---
title: Music, through computer vision
order: 9
music: production
category: ai
description: "To a computer, a song is a picture."
alt:
  - "Music, through computer vision: a spectrogram of Twinkle Twinkle, every note boxed and labelled piano or bass."
  - "Sound is an image: Twinkle Twinkle as a spectrogram, time across and pitch up, bright lines stepping up and down."
  - "Instruments are classes: piano lines fade, voice lines wobble, snare hits are vertical bursts; each panel gets one label."
  - "Notes are objects: the same spectrogram with a box around every note, labelled piano or bass, like a piano roll."
  - "Stems are masks: a song’s spectrogram with every pixel coloured by source: vocals cyan, drums orange, bass violet."
  - "Voices are tracks: a rising and a falling scale, each tracked with an ID; where they meet, do they cross or bounce?"
  - "A new key is a shift: the opening of Twinkle Twinkle in C and in E, the same shape moved up."
  - "Engineer’s take: classify, detect, segment and track, shown on camera frames and on spectrograms side by side."
sounds:
  - slide: 2
    file: twinkle.m4a
    label: "Twinkle Twinkle, the tune drawn in the spectrogram"
  - slide: 3
    name: three-classes
    label: "Three classes, three shapes: a fade, a wobble, a burst"
    parts: ["Piano", "Voice", "Snare"]
  - slide: 4
    file: piano-and-bass.m4a
    label: "Piano and bass together: every note is one box"
  - slide: 5
    name: stem-masks
    label: "A mix and each of its stems alone"
    parts: ["Mix", "Vocal", "Drums", "Bass"]
  - slide: 6
    name: cross-or-bounce
    label: "Two scales passing: do they bounce or cross?"
    parts: ["One timbre", "Two timbres"]
  - slide: 7
    name: new-key
    label: "Twinkle: the same shape, moved up"
    parts: ["In C", "In E"]
---

Turn sound into a spectrogram and the big computer vision tasks carry over: classification names the instrument, detection finds every note, segmentation splits the stems and tracking follows each voice.
