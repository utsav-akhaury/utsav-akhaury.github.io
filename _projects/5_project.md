---
layout: page
title: ML surrogate for gprMax
description: An automated gprMax workflow that learns to predict ground-penetrating-radar simulation outputs from randomized model parameters.
importance: 5
category: Open source
img: assets/img/publication_preview/akhaury2021machine.png
hero: false
thumb: assets/img/proj5_thumb.png
github: https://github.com/utsav-akhaury/gprMax/tree/devel/ML
---

During Google Summer of Code 2021, I built an ML-based forward-solver workflow for gprMax, the open-source ground-penetrating-radar (GPR) simulator.

## The problem

gprMax uses finite-difference time-domain (FDTD) simulation to model electromagnetic wave propagation. Running the solver repeatedly across different model parameters is expensive, which limits how quickly a parameterized GPR scenario can be explored.

## Approach

The workflow has three parts:

- **Training data** — randomized parameter generation creates a training set automatically. The example dataset contains 6,250 simulations of a metal cylinder in a dielectric medium: 5,000 for training and 1,250 for testing.
- **Compression** — principal-component analysis (PCA) or truncated singular-value decomposition (SVD) compresses each 637-sample A-scan to about 30 components.
- **Regression** — regression models learn to map the simulation parameters to the compressed waveforms; the notebook makes it possible to compare models and tune them for other GPR scenarios.

## Result & scope

PCA/SVD reconstructs the compressed waveforms with NMSE around 10⁻¹². On the held-out test set, Random Forest achieved the best prediction NMSE among the tested regressors (**0.0182**), with a training time of 2.8 seconds. Chain regression did not improve the test error and substantially increased training time. The resulting framework provides a reusable starting point for near-real-time surrogates; this evaluation covers the example 2D geometry and parameter range.

<div class="row mt-3 justify-content-center">
  <div class="col-9">
    {% include figure.liquid loading="lazy" path="assets/img/publication_preview/akhaury2021machine.png" class="img-fluid rounded z-depth-1" zoomable=true %}
  </div>
</div>
<div class="caption">
  Three example A-scans, each overlaid with its PCA-compressed reconstruction (left), and the corresponding PCA components (right).
</div>

The ML module and sample notebook are available in the gprMax repository.

<i class="fa-brands fa-github"></i> **Code:** [github.com/utsav-akhaury/gprMax/tree/devel/ML](https://github.com/utsav-akhaury/gprMax/tree/devel/ML)
&nbsp; · &nbsp;
<i class="fa-solid fa-file-lines"></i> **Paper:** [IEEE IWAGPR 2021](https://doi.org/10.1109/IWAGPR50767.2021.9843172)
