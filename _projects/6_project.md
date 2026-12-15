---
layout: page
title: SKA source detection
description: Extended DeepSource to 3D for the Square Kilometre Array's second Science Data Challenge, training on 60,462 radio sub-cubes.
importance: 3
category: Research internships
img: assets/img/oca_deepsource_thumbnail.png
hero: false
img_fit: cover
website: https://sdc2.skao.int/sdc2-challenge/data
---

At the Observatoire de la Côte d'Azur (OCA), I extended the 2D DeepSource algorithm to detect point sources in three-dimensional radio data from the second Science Data Challenge (SDC2), organized by the SKA Observatory (SKAO) to prepare for the Square Kilometre Array (SKA).

## The problem

SDC2 asked participants to find and characterize galaxies' neutral-hydrogen signal in a simulated 1 TB radio datacube covering 20 square degrees. I treated its third, spectral dimension as part of the detection problem rather than processing the cube as independent 2D images.

## Approach

I implemented the workflow in Julia with Flux. It has four parts:

- **Training data** — a training pipeline extracted 60,462 sub-cubes of 31 × 31 × 47 voxels from the sky and truth catalogs. Each input sub-cube was paired with a target built from the catalogued source positions and line fluxes.
- **3D detection** — the network maps each radio sub-cube to a demand volume whose peaks mark source locations.
- **Noise-aware targets** — a sparse map of single-voxel targets made an ordinary squared-error objective favor predicting zeros everywhere, so I smoothed the target locations with a 3D Gaussian and scaled them according to the input intensity. A small background term also teaches the model about non-source regions. This noise-aware objective balances sensitivity to faint sources against false positives, using α = 0.75 and bₙ = 0.05.
- **Inference** — the model processes larger 101 × 101 × 251 sub-cubes; binary thresholding converts its output to source coordinates, with nearby detections suppressed to avoid duplicates.

## Result & scope

I trained the model on 57,439 sub-cubes and validated it on 3,023. The validation examples include detections of very low signal-to-noise sources. The resulting Julia pipeline takes a large radio cube through 3D detection and returns source coordinates.

<div class="row mt-3 justify-content-center">
  <div class="col-8">
    {% include figure.liquid loading="lazy" path="assets/img/oca_deepsource_result.png" class="img-fluid rounded z-depth-1" zoomable=true %}
  </div>
</div>
<div class="caption">
  Example held-out sub-cube slice: noisy radio input (top), Gaussian-smoothed catalog target (middle), and DeepSource output (bottom). Each panel is independently scaled.
</div>

<i class="fa-solid fa-link"></i> **Challenge data:** [sdc2.skao.int/sdc2-challenge/data](https://sdc2.skao.int/sdc2-challenge/data)
