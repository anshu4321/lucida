# What the paper-reader wrote: Electric Field Resolved Image Formation in a Widefield Optical Microscope

This is an excerpt of the `paper-reader`'s output (`READING.md` / `reading.json`) for this example's paper. The reader was run **after** the film was made, blind: in a fresh clone, in a neutral folder, told not to open `examples/` or the docs. The film itself predates the reader stage, so it did not use this plan. The excerpt keeps the question, the aha, the tier decision, the concept ladder and the act plan. It leaves out the reader's working notes for the director (the risks of each rung, what the film must not say, the data plan and the paper's soft spots), which in Lucida stay with the person making the film.

**Paper:** Electric Field Resolved Image Formation in a Widefield Optical Microscope · arXiv:2603.02362

## The question
Light is a wave that rises and falls hundreds of trillions of times a second, far too fast for any camera. How can a microscope film that rising and falling itself as it washes around a tiny crystal, and what does the film show about how a picture forms?

## The aha
A picture is not formed all at once. The fine stripes in a microscope image are made of ripples that leave the object's edges and run sideways along the image plane, so they need travel time (light takes about thirty femtoseconds to cross ten micrometres) and build up later, on average, than the plain shadow. A camera, which only adds up brightness, hides this; a film of the field itself shows the picture being assembled.

## The tier: 5 minutes, 6 rungs
Six rungs (one prerequisite, two core, two results, one caveat) give about 5:00, and the paper is one instrument with one clear finding, which is what the five-minute tier is for. The deciding merge is R2: interference is taught inside the reference-wave picture instead of as its own prerequisite, and the crystal's conversion to green light is stated, not explained. R1 likewise carries 'light is a swinging field' and 'a camera keeps only brightness' in one picture. A ten-minute film would need about twelve rungs, and the only material that could supply them is the paper's two most hedged items (pulse broadening and field lines) and its Fourier-space analysis, none of which the result needs. R2 and R5 are the dense rungs: give them about 55 and 65 seconds and take the time from R1, R3 and R6.

## The concept ladder

### R1 · prerequisite
Light is an electric field that swings back and forth, here about once every three and a half femtoseconds, and a camera is far too slow to follow it: it records only brightness, the square of the field averaged over a vast number of swings, so the field's sign and timing are lost.

- **Picture:** One strand of near-infrared light crosses black space. At one point on it a small arrow (the push the light gives an electric charge) flips up, down, up. A dial in the corner, the film's femtosecond clock, shows the world slowed a thousand trillion times and marks one swing: about 3.4 fs. Then a camera pixel takes the arrow: both directions become the same glow (the square), and a long exposure smears the flicker into one steady brightness. The arrow fades and only the glow is left. Cut to the paper's own ordinary image of the flake (Fig. 1D, a grey shadow) as 'what a camera keeps'.
- **Source:** p2 ¶2 (time-integrated, square-law detectors); p4 ¶3 (1030 nm, 200 fs); Fig. 1B; Fig. 1D; textbook (period = wavelength / c: 1030 nm gives 3.44 fs)

### R2 · core
Give the camera a strong reference wave, a copy of the same laser burst: where the sample's weak wave is in step with the reference the total is brighter, and where it is out of step the total is dimmer, so the brightness now rises and falls with the field itself, sign included. In the instrument this comparison is made in green light inside a thin crystal.

- **Picture:** Two strands side by side: a tall golden one (the strong copy) and a small red one (the light that went through the sample). They merge and add crest to crest: the sum stands a little taller and a green glow above it brightens. Slide the small strand half a swing: the sum is a little shorter and the glow dims. A needle under the glow moves up and down about a fixed mark, in step with the small wave. Then place this in the instrument, redrawn in our own style: one burst leaves the laser and is split in two; the weak copy passes through the flake, and two matched microscope objectives carry its image onto a crystal five micrometres thick; the strong copy arrives by a side path. Inside the crystal infrared becomes green: a steady green from the strong copy alone and a small extra green made by the pair together, and the two greens add on the camera.
- **Source:** p4 ¶2 (one pulse split by WG1 into two phase-locked replicas; 5 µm BBO crystal in the conjugate 'GHOST plane'; second-harmonic and sum-frequency light both at 515 nm; their interference gives 'an intensity that is proportional to the electric field of the imaging pulse'); Fig. 1A and caption; p4 ¶1 (no CEP-stabilised pulses needed); refs 14 and 15

### R3 · core
Slide the reference copy later by a fraction of a femtosecond and the camera's picture becomes the map of the field a moment later; one picture per step, played in order, is a film of the field in the microscope's own image plane.

- **Picture:** First the whole measured burst, re-plotted after Fig. 1B: swings that grow and die over a few hundred femtoseconds; zoom into the central twenty. A mirror on a rail moves back by a hair (thirty nanometres of extra path delays the copy by a hundred attoseconds), and each click of the mirror drops one frame onto a growing stack. Use the paper's real frames: the six of Fig. 1C, from -1.16 to +2.16 fs, each tied by a coloured line to its instant on the trace, as the paper does. Then the stack tips over and becomes the signature sheet: the measured map as a glowing surface that rises (blue) and sinks (red) around the dark outline of the flake. The femtosecond clock ticks a third of a femtosecond per frame.
- **Source:** p4 ¶2 ('As a delay line ... are varied (Δt), the image on the emCCD maps out the full spatiotemporal electric field in the microscope plane with 100-as temporal resolution and 200-nm spatial resolution'); Fig. 1B and 1C with caption; Fig. 2A (frames 0.33 fs apart); p4 ¶3; derived: 100 as x c = 30 nm

### R4 · result
In the film the main beam arrives head-on, so the whole sheet rises and falls together, but the flake's edges also throw off ripples that run sideways along the sheet, and where these ripples overlap they make the stripes (fringes) that surround objects in microscope images.

- **Picture:** The signature sheet with the flake's outline, Fig. 1C playing: the whole surface breathes up and down once every 3.4 fs, dimmer and slightly late over the flake. Then, as the paper does, the smooth part is drained away and only the fine structure stays (Fig. 2A, twelve measured frames, 0.33 fs apart, played as a loop of about one swing): bright stripes hug the flake's edges and flip red to blue and back. Over this, our own illustration, labelled as one: small wavelets leave each edge, run inward and cross. Tag the data 'measured: Fig. 2A, recoloured'.
- **Source:** p6 ¶2 (a sudden change of refractive index at the edge scatters light into the sample plane; 'Every flake edge acts as a source of these in-plane scattered wavefronts, which propagate and interfere'); Fig. 2A and caption ('A standing wave appears to form'); p5 ¶2 to p6 ¶1 (removing the smooth, 'DC', part); p4 ¶3 (the flake attenuates and retards the field)

### R5 · result
The stripes do not appear together with the rest of the picture: on average the fine, striped part of the field peaks later than the smooth part, because the ripples that make it must first travel in from the edges (light needs about thirty femtoseconds to cross ten micrometres), and a standard computer simulation of light waves around a similar flake shows the same lateness.

- **Picture:** Bring back the burst as a whole (the rise and fall from R3). Split the sheet into the two parts the paper separates: the smooth part (the plain shadow) and the fine, striped part from R4. As the burst passes, the smooth part swells to full strength first and the striped part swells after it. This is our illustration of 'later, on average', labelled as one, with the lag not to scale. Then the paper's arrival-time maps side by side, experiment (Fig. 3B) and simulation (Fig. 3H), each with its own scale shown, as 'the same pattern in experiment and in simulation'. Do not animate these maps point by point: their stripes read alternately early and late. The femtosecond clock gains its third mark: one swing 3.4 fs, crossing ten micrometres about 33 fs, the burst about 200 fs. Hold on the sheet with the stripes complete.
- **Source:** p6 ¶3 ('on average the electric fields at higher in-plane k-vectors appear to form later than the main plane wave'; 'the finite time the scattered waves take to propagate in-plane from the edges of the flake and interfere'; 'scales with the speed of light over the flake dimensions'; repeated on several flakes and in FDTD); Fig. 2C and 2D; p6 ¶4 with Fig. 3A, 3B, 3E; p7 ¶1 with Fig. 3G, 3H (the simulation reproduces the delayed fringes); derived: 10 µm / c = 33 fs

### R6 · caveat
What this is and is not: the film is assembled over a train of identical bursts, one delay step per frame, not shot in a single pass; in this paper the burst is long and nearly one colour, so the authors themselves call the detection window narrow and leave the short-pulse version to a later paper; and the work is a preprint on a few flakes of one material.

- **Picture:** Rewind the sheet into its stack of frames. Each frame is shown gathering a stream of identical bursts through the flake while the mirror waits; then the mirror clicks. Beside the long burst, a much shorter one drawn dim and dashed, tagged 'not shown in this paper'. A plain card: 'preprint, March 2026 · flakes of MoTe2 · one direction of the field per run'.
- **Source:** p4 ¶2 (the delay line is scanned; resolvable bandwidth is 'thrice the bandwidth of the sampling pulse'); p8 ¶2 to p9 ¶1 ('the downside of the SFG-SHG GHOST frequency detection window being narrow'; the 5-fs version 'will be the subject of another paper'); p6 ¶3 (several flakes); p8 ¶1 (one polarisation per measurement); sources/meta.json and the arXiv listing (v1, preprint)

## The act plan

| act | name | rungs | purpose |
|---|---|---|---|
| A | open | · | Hook with the paper's own image: a ripple tank, then the measured field maps breathing around the flake (the ripple sheet, teased). Pose the question. The act ends on the team and the title card: Arjun Ashoka, Juhwan Lim, Akshay Rao and Dmitry Zimin, at Cambridge and ETH Zürich. About 3 lines. |
| B | problem | R1 | Why nobody sees this: the field swings about every three and a half femtoseconds, and a camera keeps only brightness. Starts the femtosecond clock. About 3 lines. |
| C | the trick | R2 | A strong copy of the same burst makes brightness follow the field; then where this happens in the instrument (split, sample, crystal, green light, camera). The two strands. About 4 lines, longer than the film's average, because R2 is the dense rung. |
| D | the film | R3 | Slide the copy and stack the frames: the measured burst, the first real field maps, and the stack becoming the ripple sheet. About 3 lines. |
| E | result | R4, R5 | What the film shows, on real data: the edges launch ripples that make the stripes, and the stripes build up late, on average, as a simulation also finds. The aha lands at the end of this act. About 6 lines. |
| F | honest limits | R6 | What this is and is not: assembled over many bursts, a long single-colour burst and a narrow window, a preprint on a few flakes of one material. About 3 lines. |
| G | close | · | Callback to the ripple tank: a picture is assembled, not delivered. Credit line with the CC BY licence, then the end card. About 3 lines. |
