# FACTS — "A Clock Made of Light"

**Paper.** Venkatesa Chandrasekaran (Leinweber Institute for Theoretical Physics, Stanford University). *An algebraic
quantization of gravity from the null cone.* arXiv:2611.34924v1 [hep-th], submitted 25 Nov 2026 (dated 23 Nov 2026 in the
file). 54 pages + appendices, 34 figures. https://arxiv.org/abs/2611.34924
Local copies: `sources/paper.pdf`, `sources/paper.txt`, the TeX source in `sources/tex/main.tex` (line refs "L…" below),
page renders in `sources/pages/`. Section-by-section fact sheets written from the full TeX: `sources/facts_part1.md`
(§2–3, App. A–B), `facts_part2.md` (§4, App. C), `facts_part3.md` (§5–6, App. D–E). Sen's paper: `sources/sen/`.

**Licence: arXiv non-exclusive distribution** → none of the paper's figures may be shown. Every picture in the film is our
own drawing; equations and numbers are quoted with credit.

**Status of the paper (must shape every verb in the narration).** A single-author preprint, one day old when the film was
made (26 Nov 2026), not peer reviewed. No expert commentary found online (searched 26 Nov 2026; one Hacker News thread
containing only the abstract). The abstract opens "We propose".

Legend: **[paper]** stated in the text (line) · **[checked]** I read the TeX lines myself · **[derived]** our arithmetic on
the paper's formulas · **[textbook]** standard physics · **[bg]** background literature · **[ours]** illustration or
framing made for the film.

## The problem
| # | Fact | Source | Kind |
|---|---|---|---|
| P1 | In perturbative quantum gravity one fixes a background spacetime and quantizes small fluctuations of its metric; nonperturbatively, background independence requires treating all spacetimes dynamically, so observables must be specified independently of any background. | L85 | paper, checked |
| P2 | One way: "dress" a field to a reference frame defined by gravitational data on the boundary of a finite subregion; relative to it one can say where to evaluate a field even as the metric fluctuates. | L85, L93 | paper |
| P3 | Loop corrections to graviton scattering in pure GR have UV divergences that make it perturbatively nonrenormalizable; the on-shell 2→2 amplitude at two loops needs a counterterm cubic in the Riemann tensor (Goroff & Sagnotti 1986). | L87, L1386 | paper, bg |
| P4 | The paper's own framing of other approaches: string theory reproduces GR at long wavelengths but its expansion does not fix amplitudes nonperturbatively; in loop quantum gravity solving the Hamiltonian constraint for general boundary states remains open; AdS/CFT defines bulk amplitudes through a boundary CFT. The film names none of these (not needed by the spine, and a one-line summary would be unfair to each). | L87–91 | paper |
| P5 | A light cone bounds the region an event can influence; in GR the metric determines the light cones (causal structure). | — | textbook |
| P6 | Quantum amplitudes are complex numbers that add; probabilities come from the squared length of the sum. | — | textbook |

## The method
| # | Fact | Source | Kind |
|---|---|---|---|
| M1 | A causal diamond 𝒟 is bounded by the future null cone of a past point and the past null cone of a future point; the two cones intersect at a spacelike corner S (a closed 2-surface). The tips are cut off by small spacelike caps Σ₀, Σ₁ so that incoming and outgoing states can be specified. | L93, L105, L337–343 | paper, checked |
| M2 | Observables are dressed to a dynamical reference frame at the corner S; its position and orientation are kept as "edge modes" in the phase space. | L93 | paper, checked |
| M3 | The gravitational clock: follow an incoming null generator from the cap Σ₀ to the corner S; with the affine parameter set to zero at Σ₀ and its scale fixed by boundary data there, its value at S is the clock reading. Per ray: u_*(y); averaged over S: ū_*. | L105, L118, L581–594 | paper, checked |
| M4 | It is not proper time and not an observer's clock: it is an affine distance along a light ray on the region's boundary. | part1 §6 | paper |
| M5 | Free data on a null cone: the conformal metric of its cuts along each generator, i.e. "the two polarizations of gravitational radiation"; its derivative along the ray is the shear. The area radius ϱ is not free: the Raychaudhuri equation ϱ″ + (ϱ/8)(∂_u q̄)^{AB}∂_u q̄_AB = 0 fixes it. The idea of free characteristic data is older (Sachs; Choquet-Bruhat; Reisenberger). | L95, L496, L564–567 | paper, bg |
| M6 | **Shear only delays.** u_*(y) = ϱ_S(y) ∫_ε^1 e^{Ξ_y(v)} dv with Ξ_y(v) = (1/8)∫_ε^v s (∂_s q̄)^{AB}∂_s q̄_AB ds ≥ 0. "Since Ξ ≥ 0, shear increases the affine parameter needed to reach a given ϱ_S(y)"; "the delay continues to grow even after the shear has vanished". With no shear u_* = (1−ε)ϱ_S. | L573–583, L579 | paper, checked |
| M7 | A bound on the clock bounds the area: (1−ε)√(𝒜/4π) ≤ ū_*, so ū_* ≤ ℓ(𝒟) gives 𝒜 ≤ 4πℓ(𝒟)²/(1−ε)². | L596, L1644 | paper, checked |
| M8 | Quantization: canonical pairs (radiative polarizations on the cone plus corner variables: area density and relative boost angle) get Gaussian wavefunctions; excitations form a Fock space at fixed area; one excitation mixes a graviton polarization with an edge-mode fluctuation. [q̂_j, p̂_j] = iħ. | L1034–1076 | paper |
| M9 | The outgoing state can be a superposition of different clock readings. | Fig. 17 caption, L1144 | paper |
| M10 | Gluing: match fields on a shared cap/corner; the amplitude for the union is the sum over an orthonormal basis of states on the shared cut: ⟨φ|U₂U₁|ψ⟩ = Σ_α ⟨φ|U₂|e_α⟩⟨e_α|U₁|ψ⟩. Covering a spacetime by diamonds gives a Lorentzian path integral. | L103, L1267, L1009 | paper, checked |
| M11 | **Convergence.** Σ_α |⟨φ|U₂|e_α⟩⟨e_α|U₁|ψ⟩| ≤ √(⟨φ|φ⟩⟨ψ|ψ⟩): the two factors are components of two vectors whose norms time evolution preserves, so Cauchy–Schwarz bounds the sum, "even when Σ admits infinitely many independent states". | L1370–1378 | paper, checked |
| M12 | The Hilbert space rests on a chosen pure state ω (Gaussian); whether different choices give unitarily equivalent representations is deferred to future work. Type I is a consequence of that choice. The film does not mention operator-algebra types. | L1032, L1115, L1621 fn | paper, checked |

## Results
| # | Fact | Source | Kind |
|---|---|---|---|
| R1 | **The check.** On one incoming null cone at fixed corner area, one polarization, one angular harmonic, radial modes k = 1…N (larger k = shorter wavelength). A quadratic insertion creates a graviton pair in mode k; a boundary unitary gives each quantum the phase e^{−ik/s}; a second insertion annihilates the pair. Connected two-point function: lim 2Σ_k (Δq_k)⁴ e^{−2ik/s} = (1/2s²) Σ_k e^{−2ik/s}/k² = Li₂(e^{−2i/s})/(2s²), with s = 𝒜/(4G_Nħ). "This sum converges absolutely for every s > 0." | L1397–1419 | paper, checked |
| R2 | Expanding in G_N before summing: the cubic term is −(i/s³) Σ_{k≤N} 1/k = −(i/s³)[log N + O(1)], a logarithmic divergence. Summing first converts it into the finite term −i log s/s³. "A finite amplitude at every positive G_N, even though its third derivative diverges as G_N → 0⁺." | L1424–1438 | paper, checked |
| R3 | Scope of R1–R2: one two-point function on one cone, with the phase chosen by a boundary unitary and "motivated" by the clock delay. The Goroff–Sagnotti divergence is cited as "a familiar example"; no scattering amplitude or loop diagram is recomputed. | L1386, L1421 fn | paper, checked |
| R4 | **Finite Hilbert space.** ℋ_𝒟 = P_𝒟 ℋ_ω, P_𝒟 = projection onto clock readings in [0, ℓ(𝒟)]. Claim: ℋ_𝒟 is finite dimensional, hence the area operator has a discrete spectrum (at most d_𝒟 values). Argument by contradiction using cut-independence ("diffeomorphism invariance") of the amplitude and a relative boost at S acting on two graviton insertions. | L1447, L1456, L1800–1851 | paper, checked |
| R5 | Hedges inside R4: existence of a normalisable state with allowed clock reading is supported by "strong evidence at finite G_N and ħ", with one estimate called "a heuristic", and concluded with "thus argue". Finiteness itself is stated as shown ("Hence ℋ_𝒟 is finite dimensional"; App. E: "we proved"). No area eigenvalues, spacing or closed form for the dimension are given; a footnote gives dim(𝟙_{[0,a s_*]}ℋ_𝒟) = exp[a s_* + o(s_*)] for large Schwarzschild interiors. | L1583, L1608, L1834, L2043, L3753 | paper, checked |
| R6 | **JT contrast.** In 2D JT gravity (with a scalar field) the clock reads only the diamond's width; matter does not move it; a diamond of bounded size "admits infinitely many orthogonal states with identical clock probabilities". "In four dimensions … shear changes the affine parameter … so a bound on the clock reading also restricts gravitational radiation … it is precisely this fact which, unlike in JT gravity, yields a finite dimensional Hilbert space." | L131, L1443–1445 | paper, checked |
| R7 | **Entropy.** Gluing the future half of 𝒟 to its time reflection gives each state of dimensionless area s_i the weight e^{−s_i}; ρ_𝒟 = e^{−𝒜̂/4G_Nħ}/Z; S(ρ_𝒟) = ⟨𝒜̂⟩/(4G_Nħ) + log Z. The boost-weight origin of the area term is credited to earlier work. "We use a marginally trapped surface as our local notion of a black hole": Θ_(ℓ) = 0, Θ_(n) < 0 at S. | L1916–1930 | paper, checked |
| R8 | **Log correction.** S = ⟨𝒜̂⟩/4G_Nħ + [q/(2(1−q))] log(⟨𝒜̂⟩/4G_Nħ) + o(log); one loop about Schwarzschild gives q = 257/302; at fixed mass with angular momenta summed the coefficient of log s_b is q/(2(1−q)) − ½ = 106/45, "in agreement with Sen's classic result". | L2046–2095 | paper, checked |
| R9 | Sen (arXiv:1205.0971, JHEP04(2013)156), Euclidean gravity: for pure gravity in D = 4, C_local = 212/45, and the mixed ensemble (fixed mass interval, all angular momenta summed) has S_mixed = S_BH + C_local ln a with A_H ∼ a², i.e. (212/45) ln a = (106/45) ln A_H. Same number, same ensemble. | sources/sen/sen.txt L290–410 | bg, checked |
| R10 | **Classical limit.** For states sharply peaked on smooth data, invariance of the amplitude under interior field shifts gives R_ab − ½Rg_ab + Λg_ab = 0 in each diamond, matched on overlaps; through one loop E_ab[ḡ] + ⟨E⁽²⁾_ab[h,h]⟩ = O(ħ²): the source is graviton fluctuations, not matter. | L2287–2295, L2376 | paper |
| R11 | The 4D theory is vacuum gravity (a cosmological constant is allowed); matter appears only in the 2D prologue. | L72, L402 | paper, checked |
| R12 | **Acknowledgement (verbatim).** "Several of the calculations and proofs in this paper were developed through detailed, back and forth collaboration with GPT-6 Astra over the course of many months, amounting to ∼400M total tokens spent; I thank OpenAI for providing this compute." The author also thanks "my OpenAI colleagues". | L2400 | paper, checked |
| R13 | Also in the paper, left out of the film: the ER=EPR/topology result (§5.4), the AdS thermal-trace bound, the axioms of App. E, the type I/type I_∞ statements. | — | paper |

## Numbers and formulas used on screen
- arXiv:2611.34924 · 25 November 2026 (meta.json; abs page).
- s = 𝒜/(4G_Nħ) (R1). Term k of the sum: e^{−2ik/s}/k² (times 1/2s²); closed form Li₂(e^{−2i/s})/(2s²) (R1).
- Third-order coefficient: Σ 1/k ≈ log N (R2).
- u_* = ϱ_S ∫ e^{Ξ} dv, Ξ ≥ 0 (M6).
- Goroff & Sagnotti, 1986 (P3). Bekenstein 1973, Hawking 1975 (the paper cites these years, L1930).
- S = A/(4G_Nħ) + (106/45) log(A/4G_Nħ) + … at fixed mass (R8); "Sen (2013), Euclidean" (R9).
- G_ab + Λ g_ab = 0 (R10).
- The acknowledgement sentence (R12), quoted.

## What the film must NOT say
- Not "proved", "solved quantum gravity", "the theory of quantum gravity". It is a proposal in a one-day-old preprint.
- Not "the infinities are cured" / "gravity is renormalizable" / "the two-loop divergence is removed". One two-point
  function on one cone is evaluated; the general statement is convergence of sums over intermediate states.
- Not "gravity cuts off short wavelengths". All modes are summed; the finite answer comes from not expanding the phase.
- Not "the diamond has e^{A/4G} states" as the theorem; not "area comes in Planck-sized steps" (no spectrum is given).
- Not "identifies the black hole's microstates", "solves the information paradox", "resolves the singularity".
- Not "S = A/4G exactly": it is the leading term, in an ensemble where the area fluctuates.
- Not "black hole = event horizon" for the paper's surface: it is a marginally trapped surface.
- Not "with matter": the 4D theory is vacuum. Not "predicts something measurable".
- Not "an observer's clock" or "proper time" for the gravitational clock. Not "gravitational waves slow light down":
  the statement is that a sheared bundle of rays needs more affine parameter to reach the same area.
- Not "the data on one cone fix the spacetime" without qualification (cone + cap, domain of dependence).
- No comparison of merit with string theory or loop quantum gravity. No statement about what experts think.
- About the AI acknowledgement: quote it, attribute it to the author, and add nothing about how the work was divided.
- In 2+1 pictures there is no shear and there are no gravitons: every picture of a sheared cone is tagged as an
  illustration with one dimension of space left out, and the ring is said to stand for a sphere.

## Our checks
- Re-derived the pair sum: with x = 1/s, f(x) = (x²/2) Σ e^{−2ikx}/k² = (x²/2) Li₂(e^{−2ix}); small-x expansion
  π²x²/12 − (π/2)x³ − i x³[1 + ln(s/2)] + …, so the cubic coefficient is non-analytic (log) exactly as R2 states.
  Numerical check in `data/checks.py` (written with the kit).
- Sen's coefficient read from Sen's own paper (R9): 212/45 multiplies ln a (a = size), which is 106/45 per ln(area).
- 257/302: q/(2(1−q)) = 257/90, and 257/90 − 1/2 = 106/45 exactly.
- Clock delay curves in the film are computed from M6 for a chosen shear profile (illustration of the formula).

## Accuracy corrections made to the narration (independent referee pass against main.tex, 26 Nov 2026)
- The turning angle of the arrows in the pair example is *chosen* by the author ("By choosing the phase", L1388; "We
  choose this relative phase", L1399; only "motivate[d]" by the clock, L1421 fn): the narration says the author sets it.
- The spiral closes because the arrow lengths shrink as 1/k² ("converges absolutely", L1419), at any angle; the film no
  longer ties finiteness to gravity having non-zero strength.
- The divergent pile is the FIRST correction for the turning (third order in G overall, eq. 4.34), not a "third
  correction"; pictures label it "first correction" with "third order in the strength of gravity" as small print.
- "The sum at every join stays below a ceiling" (per join, for any finite subdivision, L1378–1384), not "the whole sum
  over histories".
- "How an infinity could arise … illustrates one way", not "where the old infinity came from" (Goroff–Sagnotti is cited
  as "a familiar example", L1386).
- The stretching has two orientations and is "almost all" of the freedom (two functions per ray plus data at the cuts
  and three pairs per point of the rim, L99, L496, L2493).
- The one-dimensional model is a *contrast* case; there, matter leaves the clock unchanged (L120, L137). The film says
  "the paper concludes that the tie between gravitational waves and the clock" keeps the count finite, and no longer
  links this to "the old infinities" (that link was ours).
- 106/45 is shown only with the label "at fixed mass, all rotations counted" (L1932, L2091); the paper's own
  area-weighted trace gives 257/90. Sen's card shows his own form, (212/45) ln(size) = (106/45) ln(area).
- "Not yet through peer review or independent checking" (the author thanks fifteen physicists for comments on the
  draft, L2400, so "not examined by other physicists" would be wrong).
- "No agreed theory … for a universe like ours" (the paper itself notes AdS/CFT defines amplitudes nonperturbatively).
- The AI sentence now says exactly what the acknowledgement says: a model called GPT-6 Astra, compute provided by
  OpenAI. The paper does not itself call it "OpenAI's model".
- The bounded reading is the average over all rays (eq. 3.28): stated as small print in act G.
