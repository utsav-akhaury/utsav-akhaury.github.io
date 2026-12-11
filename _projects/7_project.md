---
layout: page
title: "ShapeNet: shape-aware galaxy deconvolution"
description: Shape-aware deep-learning deconvolution for optical and radio galaxy images, evaluated on realistic simulated telescope data.
importance: 4
category: Research internships
img: assets/img/publication_preview/nammour2022shapenet.png
github: https://github.com/CosmoStat/ShapeDeconv
---

At CEA, I worked on deep-learning methods for deconvolving optical and radio galaxy images. The work addressed a gap between pixel-level reconstruction quality and the astronomical measurements that matter: a reconstruction can have low pixel error yet still distort a galaxy's flux or shape.

## Preserving galaxy shape

ShapeNet extends the two-stage Tikhonet pipeline: a Tikhonov filter first deconvolves the observation, then a four-scale X-Dense U-Net removes the correlated noise. Its training loss combines pixel-wise error with a shape constraint. Rather than penalize ellipticity directly, the constraint uses weighted, multi-scale measurements of the image residual, giving the model a noise-tolerant signal about galaxy shape. The method was evaluated on both optical and radio-interferometric observations.

## Datasets and evaluation

For optical tests, the CFHT2HST dataset pairs galaxy images from the Canada-France-Hawaii Telescope (CFHT) with simulated CFHT-like observations, using references from the NASA/ESA Hubble Space Telescope (HST). For radio tests, the MeerKAT3600 dataset uses realistic point-spread functions from MeerKAT, operated by the South African Radio Astronomy Observatory (SARAO), and galaxy properties from the Tiered Radio Extragalactic Continuum Simulation (T-RECS). It contains more than 51,000 simulated images and was released for community use.

Compared with Tikhonet, ShapeNet reduced optical reconstruction errors by 26% for MSE, 48% for flux, and 6% and 5% for the two ellipticity components. On the radio simulations, it reduced those errors by 17%, 7%, 1%, and 2%, respectively.

These results are from simulated data; testing ShapeNet on real observations is the next step. The MeerKAT3600 dataset is publicly available as a community benchmark.

<i class="fa-brands fa-github"></i> **ShapeNet code:** [ShapeDeconv](https://github.com/CosmoStat/ShapeDeconv)
&nbsp; · &nbsp;
<i class="fa-solid fa-file-lines"></i> **Paper:** [ShapeNet, A&A 2022](https://doi.org/10.1051/0004-6361/202142626)

Related CEA work: [PnP-ADMM](https://github.com/utsav-akhaury/PnP-ADMM), a separate implementation that combines plug-and-play ADMM with an X-Dense-U-Net denoiser.
