# FACTS — "Learning Waves by Reuse" (PE-EK-PINN explainer)

Source paper: Huiwen Zhang, Feng Ye, Chu Ma, *PE-EK-PINN: Physics Embedding with Evolving Kernel for Scalable
Physics-Informed Neural Networks*, arXiv:2609.38023v1 (submitted 29 Sep 2026; cs.AI; ICLR 2027 submission template,
17 pages). Department of Electrical & Computer Engineering, University of Wisconsin–Madison (emails @wisc.edu).
Local copies (after `tools/fetch_paper.py`): `sources/paper.pdf`, `sources/paper.tex`; line numbers below refer to
paper.tex.

Legend: **[paper]** stated in the paper · **[paper-extrap]** the paper's own extrapolation, not a run ·
**[textbook]** standard physics/ML · **[ours]** computed for this film (toy or exact formula) · **[derived]** arithmetic on paper values.

## Physics setup
| # | Fact | Source | Kind |
|---|---|---|---|
| F1 | 2D complex field E_z = E^re + jE^im obeys homogeneous Helmholtz ∇²E + k²E = 0, k = 2π/λ | tex 229–237 | paper |
| F2 | Frequency 2.4 GHz, free space, domain [−2.5, 2.5]² m | tex 507 | paper |
| F3 | λ = c/f = 0.1249 m ≈ 12.5 cm; domain 5 m ≈ 40 λ across ("~40 wavelengths" in Table 1) | derived; tex 105 | derived |
| F4 | Absorbing boundary: first-order *radial* outgoing condition ∂E/∂r + jkE = 0 on all four edges, r measured from the source-configuration centre | tex 237, 1118–1123 | paper |
| F5 | Excitation is imposed as prescribed field values on a boundary around each source (dipole: circle r = 0.5λ; line: capsule r = 0.05λ), not as a forcing term | tex 237, 475, 1006–1018 | paper |
| F6 | Collocation: uniform 0.01 m grid (~12.5 points per wavelength); 2,004 boundary samples | tex 507 | paper |
| F7 | Time convention e^{jωt}; outgoing waves via Hankel H^(2) | tex 989 | paper |
| F8 | Dipole field: −(jk/4) H1^(2)(kr) · p·(x−x_s)/r (cos pattern, lobes along p) | tex 996–1004 | paper |
| F9 | A dipole "consists of two point sources"; PE-PINN uses 2 kernels for one dipole (q = 2) | tex 264, Table 3 (694) | paper |
| F10 | Line source: integral of (j/4)H0^(2) along segment; 2λ line → 10 spherical kernels, 0.5λ line → 4 | tex 1050–1095 | paper |
| F11 | Arrays: coherent superposition of normalised element fields, all excitations 1+0j; 1λ centre spacing on square lattice | tex 680, 1031–1042 | paper |
| F12 | Helmholtz operator invariant under translations (and rigid motions) in homogeneous media → translated copies of a solution are solutions | tex 56, 392 | paper/textbook |
| F13 | Laplacian ∝ (neighbour average − value): discrete ∇²f ≈ (Σ neighbours − 4f)/h² | textbook | textbook |

## PINNs and the failure on real waves
| # | Fact | Source | Kind |
|---|---|---|---|
| P1 | PINNs embed PDE, boundary and initial conditions in the training objective; mesh-free | tex 51 | paper |
| P2 | Spectral bias: low-frequency components learned faster than high-frequency | tex 51 (Rahaman 2019, Xu 2020) | textbook |
| P3 | Loss L = λ_src L_src + λ_pde L_pde + λ_bc L_bc; weights 10, 0.01, 1; PDE residual evaluated on the composite field over the whole level-(ℓ+1) domain | tex 441–444, 508 | paper |
| P4 | Manufactured benchmark: u = sin(4πx1)sin(4πx2)sin(3πx3) on [−1,1]³, separable, ~4 wavelengths | tex 79, 93 | paper |
| P5 | CoPINN: 5.0×10⁻³ (0.5 %) on manufactured (as reported by CoPINN) → 9.95×10⁻¹ (99.5 %) on the 2.4 GHz dipole (authors' runs, recommended settings) | tex 52, 101, 106 | paper |
| P6 | PE-PINN: 6×10⁻⁵ manufactured; 2.14×10⁻² (2.1 %) on the dipole | tex 102, 107 | paper |
| P7 | Plain PINN on manufactured: 0.976 | tex 94 | paper |
| P8 | Backbone: hidden widths [40,120,120,120], sinusoidal activations, one output head per active kernel (envelope re/im + gate); Adam, lr 1e-4, 50,000 iterations; RTX 4090 | tex 507–508 | paper |

## PE-PINN (the earlier method, "architectural physics embedding")
| # | Fact | Source | Kind |
|---|---|---|---|
| E1 | E_z(x) = Σ_m w_m(x) A_m(x) Ψ_m(x); Ψ_m = e^{−jk‖x−x_m‖} (point-source / spherical-wave kernel); A_m learnable envelope; w_m ∈ (0,1) spatial gate | tex 243–258 | paper |
| E2 | Because the rapid phase is in Ψ_m, the network learns only the smoother envelopes, reducing the burden of spectral bias ("bypassing" it) | tex 125, 262 | paper |
| E3 | Accuracy depends on kernel dictionary completeness; anything the kernels miss must be reproduced by envelopes | tex 262 | paper |
| E4 | Kernel dictionary is designed manually and grows with the source configuration: q kernels per unit → qN kernels | tex 54, 280–284 | paper |

## The kernel scalability problem
| # | Fact | Source | Kind |
|---|---|---|---|
| S1 | Hierarchy: C^(ℓ+1) = ∪ T_i(C^(ℓ)); N_ℓ = I^ℓ (geometric in depth) | tex 265–275 | paper |
| S2 | Per-iteration cost ~ linear in active kernels; total T ~ c q N | tex 286–288 | paper |
| S3 | PE-PINN 2×2 (8 kernels) 1:07:48; 4×4 (32 kernels) 4:27:47 → 3.98× for 4× kernels | Table 3 (700–701), tex 714 | paper |
| S4 | Direct PE-PINN extrapolated: 8×8 ≈ 17.9 h, 16×16 ≈ 71.4 h (NOT run) | tex 1193 | paper-extrap |
| S5 | 16×16 direct would need q·N = 2 × 256 = 512 kernels | derived from F9 | derived |
| S6 | Name: "kernel scalability problem" | tex 54 | paper |

## PE-EK-PINN (the new method)
| # | Fact | Source | Kind |
|---|---|---|---|
| K1 | Train PE-PINN on a subsystem; after convergence freeze Θ* and promote the learned field to an *evolved kernel* K^(ℓ)(x) = Ê^(ℓ)(x; Θ*) | tex 353–357 | paper |
| K2 | Evolved kernel is composite and learned, but plays the same role as Ψ: carries the dominant oscillation so the next level learns a comparatively smooth envelope | tex 360 | paper |
| K3 | Translated copies K_m(x) = K(x − Δc_m) | tex 392–397 | paper |
| K4 | Level ℓ+1: Ê = Σ_{m=1}^{I_ℓ} w_m A_m K_m; envelopes and gates trained, kernels frozen | tex 399–404 | paper |
| K5 | Envelopes needed: "a simple superposition of isolated subsystem fields is generally not the solution of the composite problem"; interactions, per-element source constraints and the outer absorbing condition must still be satisfied | tex 404 | paper |
| K6 | Recursion: primitive → K⁰ → K¹ → … → K^L; "learn-freeze-reuse" | tex 346, 406–410 | paper |
| K7 | Dipole hierarchy: 1 → 2×2 → 4×4 → 8×8 → 16×16; every level has exactly four active kernels | tex 492, 680 | paper |
| K8 | Peak active kernels = max(q, max I_ℓ), independent of N | tex 446–447 | paper |
| K9 | Cumulative cost q + Σ I_ℓ = q + I·L = q + I log_I N → O(log N) vs O(N) | tex 452–455 | paper |
| K10 | Translation is the focus; formulation extends to rigid transformations (rotations used for lines) | tex 269, 495 | paper |

## Results
| # | Fact | Source | Kind |
|---|---|---|---|
| R1 | Accuracy metric: complex relative L2 error, ‖Ê − E_ref‖ / ‖E_ref‖; reference fields are closed-form (no numerical solver) | tex 475, 675 | paper |
| R2 | Dipole: PE-PINN single dipole 2 kernels, 0:19:47, 2.14 % | Table 3 | paper |
| R3 | PE-EK-PINN stage / cumulative / rel L2: 2×2 0:26:51 / 0:46:38 / 1.55 %; 4×4 0:26:53 / 1:13:31 / 1.62 %; 8×8 0:27:29 / 1:41:00 / 2.71 %; 16×16 0:29:35 / 2:10:35 / 9.43 % | Table 3 | paper |
| R4 | Direct PE-PINN: 2×2 1:07:48, 2.37 %; 4×4 4:27:47, 2.22 % → where both were trained, PE-EK-PINN faster and more accurate | Table 3 | paper |
| R5 | 256-dipole array: 2 h 11 m vs extrapolated 71 h ("more than 30 times faster") | abstract; tex 68 | paper / paper-extrap |
| R6 | Stage time 26.9–29.6 min from 2×2 to 16×16 despite 64× more dipoles | tex 714 | paper |
| R7 | Likely reason for better accuracy: each level optimises a few smooth envelopes instead of many coupled branches | tex 710 | paper (hedged "likely") |
| R8 | 2λ line: 10 kernels, 1:37:08, 4.12 %. Two-line cross: PE-EK-PINN 2 kernels 0:16:29 (11.73× stage; 1.70× end-to-end incl. base), 3.34 %; PE-PINN 20 kernels 3:13:19, 13.3 % | Table 4, tex 738 | paper |
| R9 | 5-point star: 5 rotated+translated copies; rotation needs coordinates up to ±3.53 > ±2.5 trained → extrapolation unreliable → retrained line on [−3.6,3.6]² (57.6 λ): 2:21:57, 7.56 %; star stage 0:39:18, 6.32 %, cumulative 3:01:14; no PE-PINN baseline (would need 50 kernels) | tex 740–741, Table 4 | paper |
| R10 | Cross array (0.5λ line → cross → 2×2 → 4×4): 6.39 % → 4.18 % → 5.07 % → 5.90 %; stage ≈ 16, 32, 32 min; PE-PINN cross 8 kernels 1:00:50, 9.33 %; 2×2 32 kernels 4:05:07, 10.1 %; 4×4 extrapolated ≈ 16.3 h | Table 5, tex 1171–1173, 1229 | paper |
| R11 | Errors in 16×16 likely from (a) error accumulating through frozen levels and (b) mismatch between an extended array and the single-centre radial ABC | tex 709 | paper (hedged "likely") |

## Limitations (paper's own)
| # | Fact | Source | Kind |
|---|---|---|---|
| L1 | Evolved kernel is approximate; errors propagate; later envelopes cannot correct errors internal to a frozen kernel | tex 948 | paper |
| L2 | Relies on translation invariance in homogeneous media | tex 951 | paper |
| L3 | MLP kernel reliable only within trained coordinate range | tex 951 | paper |
| L4 | Assumes a known hierarchy; limited compression without repeated substructure; automatic discovery is future work | tex 953 | paper |
| L5 | Complementary: domain decomposition exploits spatial locality, separable architectures exploit low-rank structure, PE-EK-PINN exploits redundancy in the source configuration | tex 953 | paper |
| L6 | Speed-up grows more slowly than the reduction in kernel count (an evolved kernel is a forward pass, costlier than a formula) | tex 946 | paper |

## Things the film must NOT say
- Do not say PE-EK-PINN was 4× more accurate on the 256-dipole array: no direct 16×16 run exists. The "fourfold" error
  reduction (tex 68) is the two-line cross result (13.3 % → 3.34 %).
- The 71 h and 17.9 h direct times are **extrapolations**; always label "estimated".
- The open-shot field is the *exact analytical* field computed by us from F8/F11, not the network's prediction; label it.
- Field images labelled "PE-EK-PINN" must come from the paper's figures (credited), never from our own computations.
- Toy 1D spectral-bias and carrier×envelope demos are ours; label as such.

## Our own computations
- `data/fields.py`: exact fields from F8, F10, F11 (scipy Hankel), normalised as in tex 1020–1029.
- `data/toy.py`: 1D spectral-bias demo (tanh MLP, regression) and factored carrier×envelope network.

## Attribution notes
- PE-PINN is the same authors' earlier paper: Zhang, Ye, Ma, "Physics-Informed Neural Networks with Architectural Physics
  Embedding for Large-Scale Wave Field Reconstruction", arXiv:2603.02231 (2026) (bib line 1–6) → "the authors' earlier method" is accurate.
- CoPINN: Duan et al., ICML 2025 (bib 414–419).
