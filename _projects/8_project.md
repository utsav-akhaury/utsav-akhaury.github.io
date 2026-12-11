---
layout: page
title: SUNet deconvolution for GOGREEN
description: Instrument-specific SUNet models sharpened optical and near-infrared images of z ≈ 1 cluster galaxies for spatially resolved star-formation studies.
importance: 2.5
category: PhD
img: assets/img/publication_preview/henry2026gogreen_galaxies.jpg
github: https://github.com/utsav-akhaury/SUNet/tree/main/Deconvolution
---

<div class="caption">
  Three galaxy comparisons from Figures 3–6 of <a href="https://arxiv.org/abs/2609.01903">Henry et al. (2026)</a>. Each row shows the ground-based input, SUNet deconvolution, and NASA/ESA Hubble Space Telescope (HST) reference. Used under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.
</div>

For the Gemini Observations of Galaxies in Rich Early Environments (GOGREEN) survey, a multi-observatory study of galaxy clusters at 1 < z < 1.4, I worked on the deconvolution pipeline used to resolve galaxy structure. The goal was to compare star formation in galaxy centers and outskirts, but atmospheric seeing blurs the small features needed to make that distinction in ground-based images.

## Adapting SUNet to GOGREEN

The pipeline first applies Tikhonov deconvolution in Fourier space, then uses a Swin Transformer U-Net (SUNet) to remove correlated artifacts. A multi-resolution-support step limits bias while preserving faint structure. I built image-specific point-spread functions (PSFs) and adapted the model setup to the different seeing and native pixel scales of the GOGREEN instruments.

I reused the existing optical model and trained three near-infrared models for HAWK-I, FOURStar, and WIRCam. Each model was trained on roughly 20,000–25,000 galaxies from COSMOS-Web, a Cycle 1 James Webb Space Telescope (JWST) Treasury survey. I used F277W images from JWST's Near-Infrared Camera (NIRCam); the mission is NASA-led and developed with the European Space Agency (ESA) and Canadian Space Agency (CSA). I blurred the training images with representative ground-based PSFs and noise, then matched the output sampling and deconvolution factor to each instrument.

## Deconvolution results

Validation against high-resolution images from the NASA/ESA Hubble Space Telescope (HST) and James Webb Space Telescope (JWST) showed color-recovery uncertainties of about 0.035 mag and color-gradient uncertainties of about 0.05 mag. The pipeline produced usable deconvolutions for more than 95% of the target galaxies; most failures occurred in faint, low-surface-brightness images.

The montage combines all 11 optical and near-infrared examples from Figures 3–6 into one figure. Each comparison shows the ground-based input, SUNet reconstruction, and HST reference; HST images were used only for comparison, not as deconvolution inputs. From <a href="https://arxiv.org/abs/2609.01903">Henry et al. (2026)</a>, used under <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a>.

{% include figure.liquid loading="lazy" path="assets/img/gogreen_deconvolution/all_deconvolution_examples.jpg" class="img-fluid rounded z-depth-1" zoomable=true alt="Montage of 11 GOGREEN galaxy comparisons, each showing the ground-based input, deconvolved result, and HST reference" %}

<i class="fa-brands fa-github"></i> **Code:** [SUNet Deconvolution](https://github.com/utsav-akhaury/SUNet/tree/main/Deconvolution)
&nbsp; · &nbsp;
<i class="fa-solid fa-file-lines"></i> **Paper:** [The GOGREEN Survey (arXiv:2609.01903)](https://arxiv.org/abs/2609.01903)
