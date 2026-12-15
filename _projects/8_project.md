---
layout: page
title: SUNet deconvolution for GOGREEN
description: Instrument-specific SUNet models sharpened optical and near-infrared images of z ≈ 1 cluster galaxies for spatially resolved star-formation studies.
importance: 2.5
category: PhD
img: assets/img/publication_preview/henry2026gogreen_galaxies.jpg
hero: false
thumb: assets/img/proj8_best.jpg
github: https://github.com/utsav-akhaury/SUNet/tree/main/Deconvolution
---

For the Gemini Observations of Galaxies in Rich Early Environments (GOGREEN) survey, a multi-observatory study of galaxy clusters at 1 < z < 1.4, I worked on the deconvolution pipeline used to resolve galaxy structure.

## The problem

The goal was to compare star formation in galaxy centers and outskirts, but atmospheric seeing blurs the small features needed to make that distinction in ground-based images.

## Approach

The pipeline first applies Tikhonov deconvolution in Fourier space, then uses a Swin Transformer U-Net (SUNet) to remove correlated artifacts. A multi-resolution-support step limits bias while preserving faint structure. Adapting it to GOGREEN took three parts:

- **Instrument setup** — I built image-specific point-spread functions (PSFs) and adapted the model setup to the different seeing and native pixel scales of the GOGREEN instruments.
- **Near-infrared models** — I reused the existing optical model and trained three near-infrared models for HAWK-I, FOURStar, and WIRCam. Each model was trained on roughly 20,000–25,000 galaxies from COSMOS-Web, a Cycle 1 James Webb Space Telescope (JWST) Treasury survey. I used F277W images from JWST's Near-Infrared Camera (NIRCam); the mission is NASA-led and developed with the European Space Agency (ESA) and Canadian Space Agency (CSA).
- **Training images** — I blurred the training images with representative ground-based PSFs and noise, then matched the output sampling and deconvolution factor to each instrument.

## Result & scope

Validated against NASA/ESA Hubble Space Telescope (HST) and JWST images, the pipeline recovered galaxy colors with an uncertainty of about **0.035 mag** and produced usable deconvolutions for **more than 95%** of the target galaxies.

<div class="row mt-3 justify-content-center">
  <div class="col-10">
    {% include figure.liquid loading="lazy" path="assets/img/proj8_best.jpg" class="img-fluid rounded z-depth-1" zoomable=true alt="Two GOGREEN galaxy comparisons, each showing the ground-based input, deconvolved result, and HST reference" %}
  </div>
</div>
<div class="caption">
  Optical (top) and near-infrared (bottom) examples from <a href="https://arxiv.org/abs/2609.01903">Henry et al. (2026)</a>. Each row shows the ground-based input, SUNet deconvolution, and HST reference; HST images were used only for comparison, not as deconvolution inputs. Used under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
</div>

<i class="fa-brands fa-github"></i> **Code:** [github.com/utsav-akhaury/SUNet/tree/main/Deconvolution](https://github.com/utsav-akhaury/SUNet/tree/main/Deconvolution)
&nbsp; · &nbsp;
<i class="fa-solid fa-file-lines"></i> **Paper:** [arXiv 2026](https://arxiv.org/abs/2609.01903)
