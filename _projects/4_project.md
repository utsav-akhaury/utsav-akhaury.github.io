---
layout: page
title: Ground-based deconvolution with Swin Transformer UNet
description: A Tikhonov-plus-Swin-UNet pipeline that recovers small galaxy structures from blurred ground-based images.
importance: 2
category: PhD
img: assets/img/publication_preview/akhaury2024ground.png
github: https://github.com/utsav-akhaury/SUNet/tree/main/Deconvolution
---

For my PhD, I developed a fast deconvolution pipeline for recovering small-scale galaxy structure from ground-based, multi-band observations.

## From blurred images to resolved structure

Atmospheric blurring makes clumps and other fine structures difficult to study in distant galaxies. Direct deconvolution is ill-conditioned: undoing the telescope's PSF amplifies noise along with the signal.

## Approach

The pipeline first applies Tikhonov regularization to reverse the PSF blur, then uses a Swin Transformer U-Net (SUNet) to denoise the correlated artifacts in that reconstruction. I trained SUNet on images from the NASA/ESA Hubble Space Telescope (HST), drawn from the Cosmic Assembly Near-infrared Deep Extragalactic Legacy Survey (CANDELS). I evaluated it on real observations from the European Southern Observatory's (ESO) Very Large Telescope (VLT) of galaxies in the ESO Distant Cluster Survey (EDisCS), comparing the recovered structures with HST images. A final multi-resolution-support (MRS) debiasing step corrects flux bias introduced by the network.

## Results and application

On the EDisCS data, I recovered structures at an estimated resolution of about 0.129 arcseconds, with false-positive and false-negative clump rates of 4.16% and 3.57%. The pipeline runs in about 15.2 ms per image on a Titan RTX, roughly 10,000 times faster than Firedec. Applying it to the galaxy sample also revealed fewer detected clumps in red-disc galaxies than in normal or blue-disc galaxies.

These results demonstrate fast recovery on real observations; the clump statistics are specific to the evaluated EDisCS sample.

<i class="fa-brands fa-github"></i> **Code:** [SUNet Deconvolution](https://github.com/utsav-akhaury/SUNet/tree/main/Deconvolution)
&nbsp; · &nbsp;
<i class="fa-solid fa-file-lines"></i> **Paper:** [A&A 2024](https://doi.org/10.1051/0004-6361/202449495)

Related work on the broader CNN-to-Transformer transition: [IEEE ICCP 2024](https://doi.org/10.5281/zenodo.20394147).
