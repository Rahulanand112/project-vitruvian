# Should Project Vitruvian use SMPL / SMPL-X?

**Status: investigation only. No SMPL code has been written, and no SMPL model
files have been downloaded or added to this repository.**

This document exists because "use a real parametric body model" is the obvious
next step for anyone looking at the current cross-section renderer, and it
deserves a real answer rather than a shrug. The answer is not a simple yes or
no, so the reasoning is written out.

---

## 1. What SMPL-X is

SMPL-X is a learned parametric model of the human body from the Max Planck
Institute for Intelligent Systems. It represents a body as a function
`M(θ, β, ψ)`:

| Symbol | Meaning | Size |
|---|---|---|
| `β` | shape | 10 coefficients |
| `θ` | pose | 55 joints, 3 DOF each |
| `ψ` | facial expression | 10 coefficients |

and produces a mesh of **10,475 vertices**. The shape space `β` was learned
from thousands of registered body scans, so any `β` within its range
describes a body that looks like a real one.

Compared with what this project renders today — 13 stacked superelliptical
cross-sections — that is a very large increase in fidelity. It is also where
essentially all published work on 3D human bodies happens, so adopting it
would put the project in the same representation as the literature.

## 2. What it would actually buy us

Three real gains:

1. **Visual credibility.** A SMPL-X mesh looks like a person. The current
   model looks like a stack of smooth rings with capsule limbs, which is
   honest but not impressive.
2. **Pose.** SMPL-X separates shape from pose. The current model has no pose
   at all — it renders one A-stance and cannot do anything else.
3. **A shared language.** Garment-fitting research (drape simulation, virtual
   try-on, dataset work) is almost entirely built on SMPL/SMPL-X. Interop
   would be free.

## 3. What it would cost us — the part that matters

**The current system's load-bearing invariant is that every rendered outline is
scaled until its perimeter equals a measured girth.** The picture is not an
illustration of the measurements; it *is* the measurements, and the fit engine
and the renderer cannot disagree because they read the same numbers.

SMPL-X does not work that way. You fit `β` to observations and receive a mesh
whose chest girth is *whatever the learned shape space produces*. It is a
plausible body. It is not necessarily this body, and it is specifically not
guaranteed to have the chest girth someone measured with a tape.

For a system whose entire output is "your chest is 100 cm, this shirt is
116 cm, that is +16 cm of ease", swapping the measured girth for a regressed
one is a downgrade in exactly the quantity everything else depends on — while
being an upgrade in everything a viewer looks at.

There are ways to have both. You can fit `β` *subject to* the constraint that
the resulting mesh's girths match the tape measurements, and libraries exist
to measure girths on a SMPL mesh (e.g. the `SMPL-Anthropometry` project). But
constrained shape fitting that lands measured circumferences exactly is a
research problem in its own right, not an integration task. It is not
something to attempt against a demo deadline.

## 4. Licensing

This is the hard constraint, and it is worth stating precisely.

The SMPL-X model is distributed by Max-Planck under a licence that grants a
**single-user, non-exclusive, non-transferable, free-of-charge right** to use
the model **solely for non-commercial scientific research, non-commercial
education, or non-commercial artistic projects.** Commercial use is
prohibited, including incorporation into a commercial product or use in a
commercial service. Registration on the project website is required to obtain
the model files; they are not redistributable.

What that means concretely for this project:

| Scenario | Permitted? |
|---|---|
| This academic mini-project, presented for a course | Yes — non-commercial education/research |
| Publishing a paper using it | Yes, with the required citations |
| Committing the `.npz` model files to this repository | **No** — they are not redistributable |
| Turning the project into a product or service later | **No**, not without a separate commercial licence |

The last row is the one that matters strategically. The project is currently
positioned as a prototype of something that could plausibly become a real
sizing service. Building the body representation on SMPL-X would mean that
path requires a commercial licence negotiation with Max-Planck. The
measurement-driven model carries no such encumbrance: it is ellipse
perimeters and arithmetic.

## 5. Computational feasibility

Two very different routes, with very different costs.

### Optimisation-based fitting (SMPLify-X)

Fits the model to 2D keypoints by iterative optimisation. Reported runtimes
are roughly **1–4 minutes per image**, and notably it is *CPU*-bound in
practice — reports put GPU memory use under 1 GB, with the CPU doing most of
the work. So it would run on the ASUS without CUDA. It would just be far too
slow: the current capture path returns measurements in about a second, and a
demo that pauses for two minutes per photograph is not a demo.

### Regression-based fitting (ExPose, PIXIE, SMPLer-X and similar)

A feed-forward network predicts `β` and `θ` directly, roughly **an order of
magnitude faster** than optimisation — around 0.1 s per image on suitable
hardware. That is fast enough. The costs move elsewhere:

- A trained network, typically hundreds of MB, which is itself separately
  licensed and not redistributable here.
- PyTorch in the backend. The project currently has no deep-learning
  dependency at all; the browser does pose detection in WASM and the server
  does arithmetic. Adding torch is a large dependency and a large install.
- On the ASUS (Intel Iris Xe, no CUDA) inference would be CPU-only. Workable
  for one image, but it changes the deployment story.
- On the MacBook M4 it would run well via MPS.

Neither route is impossible on the available hardware. Both are large.

## 6. What is actually limiting the current renderer

Worth being clear about, because "adopt SMPL-X" is not the only way forward
and is not obviously the cheapest.

The visible weaknesses today are:

| Weakness | Needs SMPL-X? |
|---|---|
| Limbs are capsules, torso is rings | No — more cross-sections and better limb geometry would fix most of it |
| No pose | Yes, realistically |
| Shoulder/armhole region is crude | No — this is a sectioning problem, not a model-class problem |
| Garment is a straight-sided shell, no drape | No — and SMPL-X would not fix it either; drape needs a cloth simulator |

Only one of four wants SMPL-X. In particular, note that **SMPL-X would not
improve the garment side at all**, which is half the system.

## 7. Recommendation

**Do not adopt SMPL-X as the body representation. Keep the measurement-driven
cross-section model as the system of record.**

The reasoning in one line: the project's claim is that it compares *measured*
quantities honestly, and SMPL-X replaces a measured quantity with a regressed
one in exchange for looking better.

If the visual quality becomes the priority, the right shape for the work is:

1. Keep the cross-section model as the measurement and fit path. Unchanged.
2. Add SMPL-X as an **optional renderer** behind a flag, fitted under the
   constraint that its girths match the measured ones, and shown with a clear
   label saying it is a visualisation of measurements rather than a
   reconstruction of the person.
3. Never let the fit engine read from it.

That ordering keeps the licence problem contained to an optional component
that can be removed, keeps the honesty property intact, and means the system
still works on a machine that cannot or may not run the model.

Anything short of that ordering trades away the one thing this project has
that a prettier renderer does not.

---

## Sources

- [SMPL-X Model License — Max-Planck-Gesellschaft](https://smpl-x.is.tue.mpg.de/modellicense.html)
- [SMPL Model License — Max-Planck-Gesellschaft](https://smpl.is.tue.mpg.de/modellicense.html)
- [smplx — reference implementation and licence](https://github.com/vchoutas/smplx/blob/main/LICENSE)
- [smplify-x — optimisation-based fitting](https://github.com/vchoutas/smplify-x)
- [Average GPU usage? — smplify-x issue #97](https://github.com/vchoutas/smplify-x/issues/97)
- [SMPL-Anthropometry — measuring the SMPL body model](https://github.com/DavidBoja/SMPL-Anthropometry)
- [SMPLer-X: Scaling Up Expressive Human Pose and Shape Estimation](https://arxiv.org/pdf/2309.17448)

---

# Re-evaluation at Level 2

The Level 1 recommendation was to keep the measurement-driven model. The body
has since gained an abdomen and an underbust level, blended section profiles,
tapered measurement-driven limbs, and a garment with a shoulder yoke, sleeves,
a collar and a real hem. That changes the comparison enough to be worth
redoing rather than assuming the earlier answer still holds.

## What changed on our side

| | Level 1 | Level 2 |
|---|---|---|
| Trunk levels | 13 rings, 4 measured | 19 rings, 4 measured + 3 derived |
| Section profile | per level, stepped | per level, blended between levels |
| Limbs | uniform capsules, chest heuristic | tapered tubes from measured arm girth |
| Garment | torso tube, chest→hip | yoke, sleeves, collar, hem from body length |
| Material effect | scalar score only | moves vertices, direction- and stiffness-aware |
| Cost of a full analysis | 9.6 ms | 19.1 ms |

## Does that close the gap SMPL-X would have filled?

Partly, and precisely in the places that mattered.

**Surface plausibility** — largely closed. The remaining visible gap is the
shoulder/armhole junction and the fact that limbs are separate primitives
rather than part of one continuous surface. Both are sectioning problems.

**Pose** — not closed, and not closeable this way. SMPL-X remains the only
serious answer if the project ever needs a body that is not standing in an
A-stance. Nothing at Level 2 needs one.

**Interop with the literature** — not closed. Still the strongest argument
for adopting it, and still not a reason on its own.

## The decision, unchanged and for the same reason

**Do not adopt SMPL-X as the body representation.**

The argument was never that our model looked better. It was that this system's
claim is that it compares *measured* quantities, and fitting a learned shape
space replaces a measured girth with a regressed one. Level 2 strengthens that
argument rather than weakening it, because the measurability invariant now
carries more: seven trunk levels, a garment anchored at six dimensions, and a
deformation budget spent against a measured girth. Every one of those would
become an estimate downstream of `β`.

The licensing position is unchanged — non-commercial research and education
only, model files not redistributable — and now applies to more of the system
than it would have at Level 1.

## What was actually built instead, and why it was the better use of the effort

The 9.5 ms this level added buys a garment that responds to its own
measurements and its material. SMPL-X would have bought a better-looking body
and **no** improvement to the garment side at all, which is half the system
and the half a fitting service actually sells.

If pose becomes a requirement, the Level 1 recommendation stands: add SMPL-X as
an optional renderer, fitted under the constraint that its girths match the
measured ones, labelled as a visualisation rather than a reconstruction, and
never read by the fit engine.
