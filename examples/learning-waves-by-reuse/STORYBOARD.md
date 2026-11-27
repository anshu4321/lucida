# STORYBOARD — "Learning Waves by Reuse"

**The film's single question:** a neural network can learn how one antenna radiates; how can that learned answer be
reused so that a huge antenna array costs barely more to learn than a small one?

Spine: concrete field (open) → what a wave field is and the rule it obeys → how a PINN learns it and why waves defeat it
→ PE-PINN builds the oscillation in (kernel × envelope) → but kernels pile up with array size → PE-EK-PINN: learn,
freeze, reuse (translation symmetry) → the count (O(N) → O(log N)) and the measured times → accuracy, rotation,
honest limits → return to the opening field, now understood.

Runtime 16:18 (978.5 s), 1080p60, narrator James (Eleven v4), score ElevenLabs Music (7 cues, `music_plan.json`).
Timings: `timeline.json` (global seconds). Every animation is cued on a spoken word with `W(line, word)`.

## Rules for every act
- 3Blue1Brown look: black background, Tex/MathTex (CMU serif), smooth transforms, colour carries meaning (kit.py).
- Nothing below y = −2.45 while anyone speaks (captions). Safe area x ∈ [−6.7, 6.7], y ≤ 3.65.
- Text ≥ 34 font_size for labels, 44–56 for statements, 60+ titles. Never more than ~3 new things at once.
- No dead air: something on screen changes when the idea changes; nothing static for > ~6 s while speaking (a live
  field counts as moving).
- Every number on screen must match FACTS.md to the digits shown. Extrapolated times are always marked "estimated"
  and drawn dashed. Paper images always carry `credit()`. Our computed fields are "exact"; network outputs only from
  the paper's crops (`sources/crops/*_peek.png`).
- Acts end on black (ActScene.finish) and start from black within 0.3 s; the cut sits in the silence between acts.

## Assets
- `data/*.npy` exact complex fields on the paper's 40 λ square (1041²): point, dipole, pair (two opposed point
  sources), array2/4/8/16, box (reflecting walls, no ABC), line (2 λ), cross, star. 16:9 versions: array16_wide,
  point_wide, array4_wide (1041 × 1849). `data/fields.json`: λ, pitch, star segment endpoints.
- `data/toy.json`: real toy runs. A = spectral bias (snapshots `A.snaps`, preds `A.pred[str(it)]`, 40,000 iterations;
  hump learned by ~200, wiggles only ~6,000–15,000). B = plain vs factored on env×cos(9 cycles), 6,000 iterations
  (plain never fits: loss stays ≈ 0.199; factored fits within ~100). `B.envelope_learned` = the factored net's envelope.
- `sources/crops/{d1,d2,d4,d8,d16,line,cross,star,xline,xcross,x2,x4}_{exact,peek,error}.png` — the paper's panels
  (white background, red/blue colormap; frame them on a dark card with a thin border, never recolour).

## Act A — open + waves (0 → cut W11|P1 ≈ 202 s)
| id | picture | cues |
|---|---|---|
| O1 | Fade up from black on the full-frame **array16_wide** field, waves sliding outward (live_field, slow phase), pink dipole glyphs in the centre square, soft black gradient over the caption band. Small DIM note top-left: "exact field, computed from the paper's formulas". | "sixteen" → badge "16 × 16 dipole antennas" (SRC) beside the array; "wavelength" → a white λ bracket between two crests on the main beam. |
| O2 | Field dims to ~35 %. Paper title card (two lines, 40) + authors · UW–Madison · arXiv:2609.38023 (DIM 32). Then two bars: PE-EK-PINN "2 h 11 min" (yellow, solid) vs earlier PE-PINN "≈ 71 h, estimated" (grey, dashed outline). | "paper" → title card; "two hours" → yellow bar; "three days" → grey dashed bar. |
| O3 | Teaser of the idea: one dipole tile (small dipole field) → lock icon (frozen) → four copies fly into a 2×2 → that block shrinks and four of it form a 4×4. | "learned" → tile; "frozen" → lock; "reused" → copies; "larger" → 4×4. |
| (pause) | Title card in the 3.2 s silence: **Learning Waves by Reuse** (72) + "PE-EK-PINN, explained from first principles" (DIM 36). | — |
| O4 | Title slides up and fades; a single **point** field fades in, small, with its source dot. | "wave field" → point field; "equation" → faint ∇²E + k²E = 0 above it. |
| W1 | One antenna (pink dot, left). Three probe points at different distances; for the first probe a scrolling time trace E(t) at right. | "every nearby point" → the other probes + their traces (stacked, each a different amplitude and phase). |
| W2 | On the traces: vertical double-arrow "how strongly" (amplitude) and horizontal offset arrow "when" (timing). | "strongly" / "peak". |
| W3 | Each probe gets a phasor (rotating arrow in a small circle); its shadow on the real axis draws the trace. Arrow length = swing, angle = timing. MathTex E = E^{re} + j\,E^{im}. | "complex number"; "length"; "angle". |
| W4 | Zoom out: the 2D **point** field (live, phases sliding outward). Legend swatches: red "+", blue "−". | "red"; "blue"; "slides". |
| W5 | Field moves left and shrinks; big Helmholtz equation right: ∇²E + k²E = 0, title "the Helmholtz equation", note "uniform medium, away from sources". | "Helmholtz". |
| W6 | Laplacian intuition: a 1D curve with a point and two neighbours; dashed chord; the gap between neighbour average and the value is labelled ∝ ∇²E (curvature). | "Laplacian" → highlight ∇²; "average" → chord midpoint; "curving". |
| W7 | 1D sine wave; arrows of curvature always point toward zero (down where positive, up where negative); then E'' = −k²E. | "toward zero"; "sine waves". |
| W8 | k = 2π/λ appears; a slider changes k and the sine's wavelength squeezes / stretches, then locks. | "k"; "frequency"; "one particular wavelength". |
| W9 | "f = 2.4 GHz (Wi-Fi) → λ ≈ 12.5 cm" with a ruler; back to the point field with the 40 λ square outlined and a brace "40 λ ≈ 5 m". | "Wi-Fi"; "pen"; "forty". |
| W10 | Edge of the square glows BC periwinkle with outward arrows; MathTex ∂E/∂r + jkE = 0 (BC) "absorbing boundary condition". | "edge"; "absorbing"; "outward". |
| W11 | Split screen: left "absorbing edge" (point field, clean), right "reflecting edge" (**box** field, a mess of echoes), both live. | "reflect" → right panel; "echoes". |

## Act B — PINNs and PE-PINN (≈ 202 → cut E7|B1 ≈ 459 s)
| id | picture | cues |
|---|---|---|
| P1 | network_diagram: inputs x, y → outputs E^{re}, E^{im}; a small domain square at left with a moving dot feeding the input. | "position"; "two parts". |
| P2 | Edges flicker (weights); label "weights"; a small loss readout ticks down as the edges shimmer. | "weights"; "nudging"; "small". |
| P3 | Left: "usual learning: compare with known answers" (data points); fades/crossed. Right: "PINN: graded against the equations" with ∇²E + k²E = 0. | "known answers"; "PINN"; "equations". |
| P4 | Collocation points sprinkle across the domain square; residual MathTex r(x) = ∇²Ê + k²Ê (PDE white), L_pde = mean |r|². Note "derivatives: automatic differentiation". | "derivatives"; "sample points"; "violates". |
| P5 | Source ring (SRC) and edge (BC) highlighted; L = λ_src L_src + λ_pde L_pde + λ_bc L_bc colour-coded; a total-loss bar shrinks. | "source"; "absorbing"; "zero". |
| P6 | Title "spectral bias"; a smooth bump (learned fast) beside fine ripples (learned slowly). | "spectral bias"; "broad"; "fine ripples". |
| P7 | **Toy A** (real): target dashed white; network prediction (NET) morphing through snapshots; iteration counter (log time). Hold on the hump-only fit, then let the wiggles appear. Note "a small network trained for this film". | "hump" → hump-only fit visible; "wiggles" → later snapshots. |
| P8 | Back to a field (**dipole**), with "almost entirely fine ripples" emphasis. | "fine ripples". |
| P9 | Manufactured test: a smooth sin·sin pattern few wavelengths across, label sin(4πx₁)sin(4πx₂)sin(3πx₃); bar "CoPINN 0.5 % error". | "invented"; "few wavelengths"; "below one percent". |
| P10–P11 | The realistic task: exact **dipole** field; bar for CoPINN grows from 0.5 % to 99.5 % (orange). Note "error = size of the difference ÷ size of the true field". | "dipole"; "one hundred percent". |
| E1 | Title "PE-PINN" (authors' earlier method, Zhang, Ye & Ma 2026). | "PE-PINN"; "already know". |
| E2 | Point source: rings; a ray from the source with phasors along it turning once per λ; Ψ_m(x) = e^{−jk‖x−x_m‖} in KERNEL yellow; label "kernel". | "phase"; "kernel". |
| E3 | 1D radial cut: true field (white) = envelope A (teal, smooth) × kernel (yellow, fast). E = A·Ψ. | "envelope"; "smooth". |
| E4 | AM radio: fast carrier (yellow) × slow message (teal) = transmitted signal. | "carrier"; "message". |
| E5 | **Toy B** (real): two panels, same iteration counter: "ordinary network" (fails) vs "oscillation built in" (succeeds; show its learned envelope in teal). | "ordinary network fails"; "succeeds". |
| E6 | E(x) = Σ_m w_m(x) A_m(x) Ψ_m(x) colour-coded (gate purple, envelope teal, kernel yellow). | "gate". |
| E7 | **pair** field (two opposed point sources) → dipole; "q = 2 kernels". Error bars: CoPINN 99.5 % vs PE-PINN 2.1 % (same dipole). | "two kernels"; "two percent". |

## Act C — the bottleneck and evolving kernels (≈ 459 → cut K12|C1 ≈ 688 s)
| id | picture | cues |
|---|---|---|
| B1 | PE-PINN model: backbone network with one output head per kernel (yellow branches); heads multiply. | "every kernel"; "single antenna". |
| B2 | Hierarchy: 1 dipole → 2×2 → 4×4 → 8×8 → 16×16 (pink glyphs, nested squares); N = 4^ℓ. | "four dipoles"; "four of those"; "multiplies". |
| B3 | K_direct = q·N = 2 × 256 = 512; 512 yellow dots fill a block. | "two kernels"; "five hundred". |
| B4 | Measured bars: 8 kernels 1 h 08 min vs 32 kernels 4 h 28 min (×3.98) (Table 3). | "proportion"; "four times". |
| B5 | Dashed estimated bars: 8×8 ≈ 17.9 h, 16×16 ≈ 71 h; title "the kernel scalability problem". | "estimate"; "kernel scalability problem". |
| K1 | Left: hardware hierarchy; right: mirrored hierarchy of learned kernels. | "mirroring". |
| K2 | **dipole** field learned by a network diagram; then lock icon, edges turn FROZEN ice. | "converged"; "frozen". |
| K3 | The frozen network's output becomes **evolved kernel K⁰(x)** (yellow frame); compare with Ψ: "same job". | "evolved kernel"; "smooth envelope". |
| K4 | K⁰: "whole dipole", "learned"; Ψ: "single point", "written by hand". | "whole dipole"; "hand". |
| K5 | Translation symmetry: ∇²E + k²E = 0 "same at every point of a uniform medium". | "symmetry"; "same form". |
| K6 | The dipole tile slides; K(x − Δc) still satisfies the equation (residual ≈ 0 ✓). | "slid"; "legitimate". |
| K7 | 2×2 = four shifted K⁰ copies, each × A_m (teal) × w_m (purple); E^{(1)} = Σ_{m=1}^{4} w_m A_m K⁰(x − Δc_m); only teal/purple glow ("trained"), K⁰ locked. | "four"; "envelope and gate"; "trained". |
| K8 | Isolated sum ≠ combined solution (≠). | "simple sum"; "not the solution". |
| K9 | Envelopes absorb interactions; the array's source rings and outer edge enforced. | "interactions"; "source and boundary". |
| K10 | Collocation points over the whole new domain flash white: PDE re-checked. | "checked again"; "afresh". |
| K11 | Cascade with real fields: array2 → frozen → K¹ → array4 → frozen → K² → array8 → K³ → array16. | "frozen"; "four copies"; "largest". |
| K12 | Cycle diagram learn → freeze → reuse; "4 kernels trained at every stage". | "learn, freeze and reuse"; "only four kernels". |

## Act D — counting, results, limits, close (≈ 688 → 978.5 s)
| id | picture | cues |
|---|---|---|
| C1 | K_direct = q·N grows with N. | "direct approach". |
| C2 | K_peak = max(q, I) = 4, fixed. | "peak". |
| C3 | K_total = q + I·L, L = log_I N; 256 = 4⁴ → L = 4 (four ×4 jumps drawn). | "multiply by four"; "logarithm". |
| C4 | Curves: O(N) vs O(log N). | "quadrupling"; "one more stage". |
| C5 | **Measured chart** (Table 3, log time axis): direct PE-PINN grey (20 min, 68 min, 268 min, then dashed estimates 1,074 and 4,284 min); cascade stage yellow (27–30 min, flat); cumulative yellow dashed (47, 74, 101, 131 min). "≈ 2 h 11 min vs ≈ 71 h (estimated)". | "same time"; "two hours". |
| R1 | Relative L2 error = ‖Ê − E‖ / ‖E‖ (orange). | "exact field"; "fraction". |
| R2 | Paper crops d16 exact vs PE-EK-PINN side by side (credit) + error table: 1.55, 1.62, 2.71, 9.43 %; PE-PINN 2.37, 2.22 %. | "three percent"; "faster and also more accurate". |
| R3 | Few smooth envelopes vs a tangle of coupled branches. | "handful"; "compete". |
| R4 | **line** field + "10 kernels"; rotation arrow. | "rotation"; "line source"; "ten". |
| R5 | Rotated copy → **cross** field; error bars 13.3 % → 3.34 %. | "cross"; "quarter". |
| R6 | Stage 3 h 13 min → 16 min (×11.7); incl. base 1 h 54 min (×1.7). | "twelve times"; "factor of two". |
| R7 | **star** field; trained square [−2.5, 2.5]² outline; rotated corners reach ±3.53. | "star"; "outside the square". |
| R8 | Enlarged square [−3.6, 3.6]²: line retrained 2 h 22 min, 7.56 %; star 6.32 %. | "larger square"; "cost". |
| R9 | Cross arrays (crops xcross, x2, x4); stage ≈ 16, 32, 32 min; errors 4.2–5.9 %. | "crosses"; "four and six percent". |
| X1 | Frozen kernel with an error blemish that persists up the hierarchy. | "inherited"; "cannot be corrected". |
| X2 | 16×16 error 9.43 %; single-centre radial ABC rays from one centre vs an extended array. | "nine percent"; "single centre". |
| X3 | Uniform vs non-uniform medium (shifted copy fails across a material block); random layout = no reuse. | "uniform"; "known in advance". |
| X4 | Three complementary routes: subdomains (locality), separable nets (low rank), PE-EK-PINN (repetition). | "subdomains"; "repetition". |
| Z1 | Return to the full-frame **array16_wide** field; nested squares 2×2 → 4×4 → 8×8 → 16×16 light up in sequence over the array, "four rounds of reuse". | "four rounds"; "single learned dipole". |
| Z2 | Field keeps travelling; then end card: paper citation, "exact fields computed for this film; network results from the paper", "made with Lucida". | "reusable"; end. |
