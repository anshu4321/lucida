# FACTS — "A Ripple Tank for Light"

**Paper.** Arjun Ashoka (1\*), Juhwan Lim (1), Akshay Rao (1), Dmitry A. Zimin (1, 2\*). *Electric Field Resolved Image
Formation in a Widefield Optical Microscope.* arXiv:2603.02362 [physics.optics], submitted 2 Mar 2026. (1) Cavendish
Laboratory, University of Cambridge; (2) Laboratory of Physical Chemistry, ETH Zürich. Correspondence aa2066@cam.ac.uk,
dzimin@ethz.ch. One-sentence summary in the paper: **"An all-optical ripple-tank."**
Local copies: `sources/2603.02362.pdf`, `sources/paper.txt` (`pdftotext -layout`), figures `sources/img/fig-00{2,5,8,11}.png`.

**Licence: CC BY 4.0** (arXiv listing). Figures and data may be shown with credit; recoloured panels are labelled
"recoloured". Fig. 1A's setup rendering: Blender images by Ryo Mizuta Graphics (paper's acknowledgements).

Legend: **[paper]** stated in the text · **[fig]** read from a figure (data extracted by `tools/extract.py`,
`tools/trace1b.py`) · **[derived]** our arithmetic on paper values · **[textbook]** · **[ours]** illustration.

## The problem
| # | Fact | Source | Kind |
|---|---|---|---|
| P1 | Optical microscopes are time-integrated, square-law detectors: they discard the temporal domain of the light wave | p2 ¶2 | paper |
| P2 | Simulations (FDTD, PSSD) propagate the field to the image plane and compute its mean squared intensity, losing the temporal information | p2 ¶2 | paper |
| P3 | FDTD assumes the medium is unperturbed by the light field and that the refractive index acts instantaneously | p2 ¶3 | paper |
| P4 | Field-resolved imaging exists in the THz (diffraction limit of hundreds of µm, cycles ~1 ps); field measurements usually need CEP-stable pulses | p2 ¶4 | paper |
| P5 | Light cycle: ~1.6 fs at 500 nm | p2 ¶2 | paper |
| P6 | At 1030 nm the carrier is c/λ = 291 THz, one cycle = 3.44 fs; "hundreds of trillions of times a second" | derived | derived |
| P7 | Fig 2A frames (0.33 fs apart) correlate with the first frame as a cosine of period **3.43 fs** (our fit), i.e. the 1030 nm carrier | fig 2A | derived |

## The method (GHOST, the CEP-unstable special case)
| # | Fact | Source | Kind |
|---|---|---|---|
| M1 | Long-coherence oscillator, CEP-unstabilised pulses, 1030 nm ± 10 nm, 200 fs; same pulse for imaging and sampling | p4 ¶2, ¶3 | paper |
| M2 | Split by a wire-grid polariser (WG1) into two identical, orthogonally polarised, phase-locked replicas: weak imaging pulse, strong sampling pulse | p4 ¶2 | paper |
| M3 | Imaging pulse loosely focused on the sample in the focal plane of a high-NA oil objective O1; image relayed by a 4-f line to the identical objective O2 | p4 ¶2, Fig 1 caption | paper |
| M4 | 5 µm thick z-cut BBO χ(2) crystal in the image plane of O2 ("GHOST plane") | p4 ¶2 | paper |
| M5 | Sampling pulse goes through a delay stage, is recombined (WG2) and focused into the back focal plane of O2 → homogeneous widefield second harmonic in the crystal, plus spatially varying sum frequency of sampling + imaging pulses | p4 ¶2 | paper |
| M6 | SHG and SFG are both at 515 nm; imaged by a 0.9 NA air objective O3 at 255× onto an emCCD; they interfere after polariser WG3; a band-pass filter isolates the heterodyned SFG–SHG signal, an intensity proportional to the imaging pulse's field | p4 ¶2 | paper |
| M7 | Varying the delay Δt maps the full spatiotemporal field: **100 as temporal and 200 nm spatial resolution** (paper's statement) | abstract, p4 ¶2 | paper |
| M8 | Frequency bandwidth that can be resolved = 3× the sampling pulse's bandwidth (SHG–SFG scheme) | p4 ¶2 | paper |
| M9 | Why the laser's drift cancels: SFG carries the phase φ_img + φ_ref, SHG carries 2φ_ref; their interference depends on φ_img − φ_ref, and both copies share the laser's random carrier–envelope phase | textbook (heterodyne), consistent with "CEP-unstabilised" p4 | textbook |
| M10 | Cross term: \|a + b\|² = a² + b² + 2ab — linear in the weak field, sign included | textbook | textbook |

## Results
| # | Fact | Source | Kind |
|---|---|---|---|
| R1 | Sample: thick flake of bulk MoTe₂, chosen for its absorptive and refractive features at this wavelength | p4 ¶3 | paper |
| R2 | Fig 1D = standard absorption image of the flake (a dark shape) | Fig 1D | fig |
| R3 | Fig 1C: field at six delays (−1.16 … 2.16 fs); expected attenuation and retardation by the flake's complex index; over one cycle the field returns approximately, not exactly | p4 ¶3 | paper |
| R4 | Per-pixel temporal FT: power at the peak frequency (286 THz) captures the absorption image's features; the FT **phase** captures the edges much more clearly — phase contrast, in the time domain | p4 ¶3, Fig 1E–F | paper |
| R5 | Bright edge in the power map: likely a waveguided mode in the flake | p4 ¶3 | paper |
| R6 | Suppressing the spatial DC part (2D FFT × inverted Gaussian, σ = 6 px) leaves the in-plane scattered field | p5–6 | paper |
| R7 | Every flake edge is a source of in-plane scattered wavefronts; they interfere into transient standing waves: at 0 and 2 fs (≈ half a cycle) positive regions turn negative and vice versa | p6 ¶2, Fig 2A | paper |
| R8 | Our check: Fig 2A frame at 0 fs vs 2.00 fs correlate at −0.70 (sign flip) | fig 2A | derived |
| R9 | Higher in-plane k components form **later** than the DC part ("markedly different arrival time") — delayed build-up of interferometric fringes; explained by the finite time scattered waves take to propagate in-plane from the edges and interfere; scales with c over the flake size | p6 ¶3, Fig 2C–D | paper |
| R10 | The delay is reproduced on several flakes and in FDTD | p6 ¶3, Fig 3G–H | paper |
| R11 | Real-space Gaussian envelope fits: amplitude, pulse delay, pulse width; fringes appear at a different time from the background | p6 ¶4, Fig 3A–B | paper |
| R12 | **Pulse width varies in space** (Fig 3C, 3F: colour scale ~100–1000 fs); FDTD of a similar flake: 220–245 fs, "no pulse width dependence in space at all" (Fig 3I) | p6–7, Fig 3 | paper/fig |
| R13 | Not GVD dispersion: flake micron-scale, pulse spectrally narrow (200 fs, transform limited) → "only electronic effects as a plausible explanation" | p7 | paper |
| R14 | Hypothesis: standing waves generate large in-plane polarisation fields that decay in finite time, broadening the pulse where the standing-wave field is largest | p7 | paper |
| R15 | Caveat: with current SNR they cannot clarify whether it is non-linear absorptive loss of spectral content or chirping of the input pulse | p6 ¶4 | paper |
| R16 | Rotating the z-cut BBO (trigonal symmetry) with a polariser after it selects which polarisation of the imaging field is sampled; two angles 30° apart, aligned approximately in time and space → in-plane vector field lines vs time (Fig 4C) | p8 | paper |
| R17 | Field lines propagate around the edge of the material; shows which sections have the strongest induced optical dipoles | p8 | paper |
| R18 | Outlook: improved benchmarks for computational microscopy; new field-imaging modalities for materials; a modified setup has sensed a 5 fs, 200 THz-bandwidth pulse (future paper) | p8–9 | paper |

## Numbers used on screen
1030 nm · 291 THz · one cycle ≈ 3.4 fs · 200 fs pulse · 5 µm crystal · 515 nm · 100 as · 200 nm · delays as in Figs 1C, 2A, 4 ·
widths 200–1000 fs (Fig 3C scale) vs 220–245 fs (FDTD, Fig 3I) · scale bars 5 µm (Figs 1–3A–F), 2 µm (Fig 3G–I, Fig 4).

## What the film must NOT say
- That nobody has ever measured light's field in a microscope (field-resolved NIR microscopy exists, e.g. Mamaikin et al.
  2022). The paper's "first" is specific: image formation in a **widefield** transmission microscope with a
  **CEP-unstable** source.
- A number for the fringe delay (Fig 2D's lower colour scale is non-linear; we could not calibrate it). Say "later".
- That the broadening is explained: it is a hypothesis with an SNR caveat (R14–R15).
- That the sampling pulse is a strobe shorter than a cycle (it is 200 fs; the delay sets the phase of the cross term).
- "Charge neutrality makes field lines continuous" (the paper uses it as a reconstruction constraint; not needed).
