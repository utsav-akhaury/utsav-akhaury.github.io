---
layout: page
title: Joint multiband deconvolution for Euclid and Rubin
description: Jointly deconvolving Rubin r-, i-, and z-band images with Euclid VIS to recover fine structure while preserving band-specific galaxy information.
importance: 1
category: PhD
img: assets/img/publication_preview/akhaury2025joint_cfht.png
hero: false
github: https://github.com/utsav-akhaury/Multiband-Deconvolution
---

For my PhD, I developed a joint reconstruction method that uses Euclid's high spatial resolution to sharpen images from the Vera C. Rubin Observatory's Legacy Survey of Space and Time (LSST) in the r-, i-, and z-bands. The ground-based Rubin Observatory is a project of the U.S. National Science Foundation (NSF) and Department of Energy (DOE).

## The problem

Rubin provides deep, multi-band observations, but atmospheric seeing blurs small galaxy structures. Euclid's broad VIS channel resolves finer detail, but does not provide the spectral separation of Rubin's filters. The challenge is to use Euclid's spatial information without copying features into a Rubin band where the galaxy has no signal.

## Approach

The method estimates a high-resolution image for each Rubin band at once:

- **Two data constraints** — each estimate must explain its corresponding blurred Rubin observation, and their weighted combination, convolved with the Euclid point-spread function (PSF), must match the Euclid VIS image.
- **Iterative optimization** — a FISTA-based solver balances the band-specific Rubin residuals against the shared Euclid constraint, uses the estimated spectral energy distribution to weight each band's contribution, and enforces non-negative reconstructions.
- **Denoising** — a final DRUNet step reduces residual background noise.

## Result & scope

I tested the method on simulated Rubin and Euclid observations built from 92 galaxy images in NASA's Great Observatories Origins Deep Survey (GOODS), specifically its GOODS-N and GOODS-S fields, using images from the NASA/ESA Hubble Space Telescope (HST). With telescope PSFs and several noise levels, joint reconstruction recovers fine structures blurred out in the Rubin inputs, reaches resolution close to the HST references, and preserves each band's flux with **mean errors below 5%**. Noise-only tests confirm that Euclid detail is not imprinted in a Rubin band without corresponding input signal. Joint processing also outperforms independent deconvolution of each band.

I also applied the method to real Perseus Cluster images from the CFHT, combining its r-, i-, and z-band observations with a Euclid VIS image. The [CFHT demonstration notebook](https://github.com/utsav-akhaury/Multiband-Deconvolution/blob/main/Euclid_CFHT_psfex.ipynb) uses PSFEx-based point-spread-function modeling and starlet-domain noise estimates.

The quantitative Rubin-Euclid evaluation uses simulated observations; the CFHT notebook demonstrates the method on real data.

<div class="row mt-3 justify-content-center">
  <div class="col-12">
    {% include figure.liquid loading="lazy" path="assets/img/publication_preview/akhaury2025joint_cfht.png" class="img-fluid rounded z-depth-1" zoomable=true %}
  </div>
</div>
<div class="caption">
  Perseus Cluster example: input images from the Canada-France-Hawaii Telescope (CFHT) r-, i-, and z-bands (top), the visible (VIS) channel from Euclid, the European Space Agency's (ESA) space telescope (bottom left), and the corresponding deconvolved and denoised outputs (bottom right).
</div>

<i class="fa-brands fa-github"></i> **Code:** [github.com/utsav-akhaury/Multiband-Deconvolution](https://github.com/utsav-akhaury/Multiband-Deconvolution)
&nbsp; · &nbsp;
<i class="fa-solid fa-file-lines"></i> **Paper:** [A&A 2025](https://doi.org/10.1051/0004-6361/202452308)
