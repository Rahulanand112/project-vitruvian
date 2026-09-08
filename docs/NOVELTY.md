# Novelty and related work

What this project claims to contribute, and — more importantly — what it does
not.

---

## 1. What is *not* claimed as novel

Each of these is established work. Vitruvian uses them and cites them.

| | Status |
|---|---|
| Body measurement from photographs | Established. Commercial products and a substantial literature. |
| Silhouette-based anthropometry using an ellipse model | Established, and directly the method used here. **Aslam et al. (2017)** compare shape models for circumference estimation from frontal and lateral silhouettes and report the ellipse model as having the smallest mean absolute difference against manual measurement. |
| Ease-based fit evaluation | Established. An interpretable multi-dimensional fit-evaluation framework using the concept of *ideal ease* is published in **Textiles (2026)**. |
| Cross-brand size normalisation | Established commercially (True Fit, Fit Analytics, Virtusize, Bold Metrics) and in patents. |
| Virtual try-on | Established (VITON-HD, TryOnDiffusion, and commercial systems). |
| 3D avatars, fit heatmaps | Established. |

Claiming any of these would not survive a viva. The measurement method in
particular is *taken from* the literature rather than invented, which is the
honest and the stronger position: it means the numbers rest on a method
someone else has already evaluated.

---

## 2. Comparison with existing systems

| System class | Body input | Fit basis | Explains itself? | Cross-brand? | Open? | Images leave device? |
|---|---|---|---|---|---|---|
| Conventional size chart | self-reported | label lookup | no | no | — | n/a |
| E-commerce recommenders (True Fit, Fit Analytics) | purchase and return history | collaborative filtering | **no — black box** | yes | proprietary | n/a |
| Body-measurement apps (3DLOOK, Sizer) | photographs | measurements only | partly | **stops at measurement** | proprietary | yes |
| Virtual try-on (VITON-HD, TryOnDiffusion) | photograph | **none — appearance only** | no | no | research code | yes |
| Academic ease frameworks (Textiles 2026) | measurements given | ideal ease | **yes** | partly | paper only | n/a |
| **Vitruvian** | two photographs, on-device | shared cross-section geometry | **yes, full trace** | yes, measurement-driven | yes | **no** |

The gap this occupies is not any single column. It is that no row combines
*explainable ease reasoning*, *measurement-driven cross-brand translation*,
and *on-device capture* in one system that a user can actually operate.

---

## 3. The contribution

### 3.1 One representation, three uses

In comparable systems these are three separate subsystems: a measurement
estimator, a 3D avatar (usually a decorative imported mesh), and a fit
calculator (usually a table lookup). The avatar is something to look at while
the numbers are computed elsewhere.

Vitruvian makes them **one object**. A body is a stack of elliptical
cross-sections, each with a height, width and depth. That single structure is:

- **the measurement** — girth is the outline's perimeter
- **the geometry** — the 3D torso is a surface lofted through the stack
- **the comparison** — garment rings, built the same way from flat garment
  measurements, are compared ring to ring

Consequences that follow rather than being engineered:

- the picture and the numbers cannot disagree, because they are the same data
- the fit heatmap is per-ring ease, so the colours *are* the calculation
- changing a measurement visibly changes the body, because it must
- the garment shell shows real clearance rather than an artistic impression

The representation was later sharpened from ellipses to **asymmetric
superellipses** — a waist is flatter-sided than an ellipse, a chest projects
further forward than back — without disturbing any of the above, because
every outline is still scaled until its perimeter equals the measured girth.
Shape parameters decide what a section looks like; they never decide how big
it is.

One honest caveat belongs here rather than in a footnote. The per-angle
clearance field is a *finer view* of the ease figures, not a second source of
evidence: mean clearance is ease / 2π. It adds direction — which side of the
body a garment runs closest to — and the fit score is deliberately unchanged
by it. Presenting it as independent corroboration would be a claim the
geometry does not support.

### 3.2 The trace as the interface

The explanation is not generated *about* the computation — it **is** the
computation's intermediate state, rendered. There is no prose generator that
could describe the maths differently from how it ran, because there is only
one of them.

Existing interpretable frameworks expose interpretability to researchers.
Here it is the primary interface: the wearer sees the ease, the target band,
the fabric contribution and the reason each rejected size was rejected.

### 3.3 A structural privacy split

Inference runs in the browser; only derived scalars reach the server. The
capture schema has **no field capable of carrying an image**, so a photograph
cannot reach the server even by mistake.

This makes "your photographs are never uploaded" a property of the
architecture, verifiable from the network tab, rather than a policy in a
privacy notice. Commercial measurement apps upload your body.

### 3.4 Provenance and confidence as first-class data

Every body measurement carries its source (`estimated` / `user_confirmed` /
`tape_measured`) and a confidence derived from observable capture quality.
Every garment measurement carries its provenance (`official_size_chart` /
`physically_measured` / `user_entered` / `synthetic_demo`) and cannot be stored
without it.

The interface shows both everywhere. The system currently reports around 57%
confidence on its own demonstration data, and says the reason is that the
catalogue is synthetic — an unusual thing for a demo to admit, and the point.

---

## 4. Honest statement of contribution

> A novel *integration* and a novel *representation*, built on established
> measurement and ease methods which are cited and reused. The specific
> contributions are a unified cross-section geometry shared by measurement,
> visualisation and fit reasoning; an explanation surface that is the
> computation itself rather than a description of it; and a capture
> architecture in which privacy is structural rather than promised.

Not: "the first system to…", "unprecedented", or any accuracy claim.

---

## 5. References

- Aslam, M., et al. *Automatic measurement of anthropometric dimensions using
  frontal and lateral silhouettes.* IET Computer Vision 11(6), 2017.
  https://ietresearch.onlinelibrary.wiley.com/doi/10.1049/iet-cvi.2016.0406
- *An Interpretable Multi-Dimensional Fit Evaluation Framework for Online
  Apparel Size Recommendation.* Textiles, 2026.
  https://doi.org/10.3390/textiles6030075
- Ramanujan, S. *Modular equations and approximations to π.* Quarterly Journal
  of Mathematics 45, 1914. (Source of the ellipse-perimeter approximation.)
- MediaPipe Pose Landmarker and Image Segmenter, Google, Apache-2.0.
  https://ai.google.dev/edge/mediapipe/solutions/vision/pose_landmarker

> Further literature review is warranted before the final report. The two
> primary references above were checked against the published record during
> design; the comparison table in §2 is compiled from public product
> descriptions and should be verified claim by claim before submission.
