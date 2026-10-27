# Architecture

## The central idea

Most garment-fitting systems keep three things separate: a measurement
estimator, a 3D avatar (usually a decorative asset), and a fit calculator
(usually a table lookup). Vitruvian makes them **one object**.

The body is represented as a stack of **anatomical cross-sections** — an
asymmetric superelliptical outline at the neck, shoulder, chest, waist and
hip, each with a width, a depth, and a height along the body. That single
structure is used three ways:

| Use | How |
|---|---|
| **Measurement** | Girth is the perimeter of the outline |
| **Visualisation** | The 3D torso is a surface lofted through the ring stack |
| **Fit analysis** | Garment rings, built the same way from flat garment measurements, are compared ring-to-ring |

Because the garment is expressed in the same representation, fit is a direct
geometric comparison, and the 3D picture and the numeric result cannot disagree
— they are computed from the same rings.

## Layers

```
┌─ BROWSER ─────────────────────────────────────────────────────┐
│  Camera / file input                                          │
│    → MediaPipe Pose Landmarker (WASM)    33 landmarks         │
│    → MediaPipe segmentation              body silhouette      │
│    → silhouette widths at normalised heights                  │
│    → landmark quality metrics                                 │
│  ══ only derived scalars cross this boundary ══               │
│  React Three Fiber — body, garment shell, fit heatmap         │
└───────────────────────────────────────────────────────────────┘
                  │  { landmarks, widths, height_cm, quality }
                  ▼
┌─ FASTAPI ─────────────────────────────────────────────────────┐
│  app/domain/     pure logic, no framework imports             │
│    measurement/  scale calibration, elliptical girth model    │
│    bodymodel/    measurements → cross-section stack           │
│      surface.py     body outlines and the clearance field     │
│      garment_shell  torso, collar and sleeve from dimensions  │
│      deformation    material-aware push out of the body       │
│    garment/      catalogue, provenance, fabric properties     │
│    fit/          ease → material adjustment → score → trace   │
│    recommendation/ size ranking, cross-brand equivalence      │
│  app/api/        HTTP routing only                            │
└───────────────────────────────────────────────────────────────┘
                  ▼
              SQLite via SQLAlchemy
```

`app/domain/` contains no FastAPI or SQLAlchemy imports. The measurement,
fit and recommendation engines are plain functions over plain data and are
tested without a server, a database, or a single image fixture.

## Why the computer vision runs client-side

1. **Privacy becomes structural.** Photographs never leave the browser, so
   there is no upload to secure, no retention policy to enforce, and no
   storage to breach. The claim "your images are never uploaded" is verifiable
   from the network tab.
2. **Portability.** `mediapipe` and `opencv` Python wheels are the least
   reliable part of the ecosystem across Windows x64 and macOS ARM64. Running
   inference as WASM removes both from the backend entirely.
3. **Testability.** The backend receives numbers, so its tests need fixtures,
   not images.
4. **Performance.** Still-image inference is comfortably fast on integrated
   graphics via WebGL.

The cost is that the browser must download ~10 MB of model assets once.

## Configuration

Settings are read from `VITRUVIAN_*` environment variables through
`pydantic-settings`. Relative SQLite paths are anchored to the repository root
rather than the process working directory, so the server finds the same
database whether launched from the repo root or from `backend/`, on either
operating system.

## Error handling

Domain engines raise `ValueError` for physically impossible input — a negative
girth, an inverted size range, a garment dimension of zero. `create_app`
installs a handler mapping these to **HTTP 422**, since they are client
mistakes rather than server faults. Unhandled exceptions remain 500.

## The surface layer

`bodymodel/surface.py` turns the cross-section stack into sampled outlines and
measures the radial gap between two surfaces. `garment_shell.py` builds the
garment — torso, collar and sleeves — from the garment's own measurements, and
`deformation.py` pushes it out of the body as far as its fabric allows.

**`services/geometry.py` is the single pipeline.** Both the surface endpoint
(which the 3D view draws) and the fit endpoint (which the panel reports) call
`dressed_body`, so the geometry behind the picture and the geometry behind the
numbers are the same objects, built once:

```
body measurements  -> body surface
garment dimensions -> garment shell (torso, collar, sleeves)
material           -> deformation
body + shell       -> clearance field -> fit result, heatmap, explanation
```

They did not always share it, and the two disagreed by up to 0.45 cm on a
deep-chested subject. A test now asserts the routes return identical
clearance.

The clearance field is reported alongside the fit result but deliberately does
not affect the score: it is derived from the same girths the ease figures come
from, so it adds *where* a garment sits close, not *how much* room there is.
See [BODY_SURFACE.md](BODY_SURFACE.md).

## Third-party models

| Model | Purpose | Size | Licence |
|---|---|---|---|
| MediaPipe Pose Landmarker (Full) | 33 body landmarks | ~9 MB | Apache-2.0 |
| MediaPipe Selfie Segmenter | Body silhouette | ~250 KB | Apache-2.0 |

Both run as WebAssembly in the browser. No model is trained by this project;
no model weights are modified or redistributed. Assets are fetched into
`frontend/public/models/` and are git-ignored.

## Routing and the shape of a session

Two routes. `/` asks seven questions — name, body model, height, garment,
fit, photographs, review — in the order the answers depend on each other:
the body model decides which garment types exist and what proportions a height
is turned into, so it is asked before either. `/app` is the workspace.

Arriving at `/app` without answers redirects to the questions rather than
showing a page built on defaults nobody saw. The redirect **replaces** rather
than pushes; without that, Back from onboarding returns to `/app`, is
redirected again, and traps the user in a loop they cannot leave.

Onboarding does not accumulate answers and submit them at the end. Each step
writes to the profile store as it is answered, because the store already knows
how to rescale estimates when the height changes and what to discard when the
body model does — and routing the answers around it would mean
reimplementing both somewhere with less reason to be careful.

---

## State, and what is deliberately not stored

| | Where it lives | Survives a reload |
|---|---|---|
| Photographs | Browser memory, during the capture | No |
| The user's name | Browser memory | No |
| Measurements | Browser memory; sent per request | No |
| Garment and fit choices | Browser memory | No |
| Catalogue | Server, SQLite | Yes |

**Nothing about a person is persisted anywhere.** Not on the server, not in
`localStorage`, not in a cookie. The body profile is sent with each request,
analysed, and discarded; the name is never sent at all, because
`BodyProfileInput` has no field that could carry it.

A reload therefore starts again. That is a real usability cost and it is
accepted deliberately: there is nowhere to keep a name and a set of body
measurements that would not also be somewhere to lose them.

The end-to-end suite asserts this against a real browser rather than against
the store — watching every request for the name while it is visible on
screen, and checking that `localStorage`, `sessionStorage` and cookies are all
empty at the end.

---

## Loading

Three libraries dominate the bundle and none is needed to answer a question:
three.js draws the body, MediaPipe measures a photograph, zxing reads a
barcode. Loading all three before the first screen meant onboarding — seven
text questions — pulling down a WebGL renderer and a pose model it never
uses.

All three are behind `React.lazy`, so the initial download is 214 kB gzipped
rather than 532 kB. The barcode scanner goes further and waits for a click,
since it is 126 kB on its own and most people pick from the catalogue.

---

## Two palettes, and why

In the **workspace**, colour means fit. Green, amber and red are reserved for
verdicts and the accent is deliberately blue, so a coloured element there
always carries a meaning about a garment. That restraint is load-bearing: a
decorative green panel on a page full of fit colours is a lie.

The **welcome and onboarding** screens show no verdicts, so nothing there can
be mistaken for one. They use violet, rose and cyan - none of which appears in
the fit scale - on a warmer, more violet ground. Somebody who has seen both
can tell which mode they are in before reading a word, which matters, because
only one of the two has to be read carefully.

`scripts/check-contrast.mjs` holds both palettes to WCAG AA against the
backgrounds each is actually drawn on, and fails the build if a token belongs
to neither palette nor the decorative list - so a new colour cannot be added
and silently never checked.

---

## Upper and lower body

`GarmentRegion` splits garment classes into `UPPER` and `LOWER`, and it is not
cosmetic: it decides which dimensions are considered at all. A trouser has no
chest and a shirt has no inseam, and a system that scored both against every
dimension would spend most of its output explaining what it could not compare.

The region also drives the interface. The measurement panel leads with the
half of the body the chosen garment is scored against, and the type-it-in form
offers a trouser's fields for a trouser and a shirt's for a shirt - offering a
chest field on a pair of jeans would invite somebody to measure something that
is never compared and then wonder why it changed nothing.

---

## What this system does not do

- It does not simulate cloth physics. The garment shell is geometric, and
  the clearance field is a distance between two surfaces — not a strain, a
  pressure, or a contact force.
- It does not generate photorealistic try-on imagery.
- It does not train any neural network.
- It does not claim validated measurement accuracy. Until a study against
  tape measurements is run, every measurement is presented as an estimate
  with a computed confidence and an editable value.
