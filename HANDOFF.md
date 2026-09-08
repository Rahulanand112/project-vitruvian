# Handoff — read this first

You are picking up **Project Vitruvian** on a new machine, or with a new
assistant that has no memory of how it was built. This file carries the
context that is not obvious from the code.

**Last updated:** 2026-09-08 · 20 commits · demo milestone 2026-09-09 11:30 IST

---

## 1. What this is, in four sentences

A garment fitting system for men's shirts. It estimates body measurements from
two photographs, represents **both the body and the garment** as a stack of
elliptical cross-sections, compares them geometrically, and explains the
result.

The one idea everything rests on: **measurement, 3D visualisation and fit
reasoning all read the same object**, so the picture and the numbers cannot
disagree.

---

## 2. Current state — verified, not remembered

```
126 backend tests (pytest)  +  12 frontend specs (vitest)   all passing
ruff · mypy strict · oxlint · tsc strict                     all clean
10 API endpoints
Runs with:  python start.py   →   http://127.0.0.1:8000
```

| Area | Status |
|---|---|
| Fit engine, recommendation, cross-brand | ✅ complete, heavily tested |
| 3D cross-section body + heatmap | ✅ complete |
| Measurement engine | ✅ complete, round-trip tested on synthetic data |
| Browser capture (MediaPipe) | ⚠️ **built but never run on a real photograph** |
| Garment catalogue | ⚠️ four **fictional** brands, labelled `SYNTHETIC_DEMO` |
| Measurement accuracy | ❌ **no validation study — no figure is claimed anywhere** |
| Documentation + 36-slide deck | ✅ complete |

---

## 3. Decisions already made — please don't re-litigate these

Each of these was chosen for a reason and reversing it would cost days.

| Decision | Why |
|---|---|
| **CV runs in the browser, not Python** | Photos never leave the device; also avoids `mediapipe`/`opencv` pip wheels, the least portable packages across Windows and Apple Silicon |
| **No SMPL-X, no diffusion, no cloth physics** | Explicitly out of scope. The avatar is generated from measurements; there are no 3D assets and no trained models |
| **Python 3.11, not 3.14** | 3.14 lacks reliable scientific wheels on Windows x64 *and* macOS ARM64 |
| **Vite, not Next.js** | SSR gives nothing on localhost and fights React Three Fiber + MediaPipe, both browser-only |
| **Neck girth is not estimated** | A horizontal silhouette scan cannot separate neck from shoulders — it came out ~10 cm too large and scored collar fit at zero on every size |
| **Stretch is relief, not inflation** | Fabric stretch only helps a *tight* dimension, capped at the bottom of the ideal band. Applying it unconditionally made well-fitting knits read as oversized |
| **Shoulder can veto a size** | Without it, ease-based scoring always picks the largest size |
| **Fictional brand names** | Putting invented measurements under a real brand would misrepresent that company's sizing |

---

## 4. Gotchas that will waste your time

1. **The backend does not auto-reload — on purpose.** Uvicorn's reloader here
   logs `Reloading...` and then never starts the replacement worker, so the
   old process silently serves old code. This cost hours twice.
   **Restart the backend to see changes.** `/api/health` reports
   `uptime_seconds` so a stale server is visible.

2. **A repo path containing a space** (`mini project`) works, but quote paths
   in every shell command.

3. **`npm run package` excludes `node_modules` by directory *name*, not path** —
   there is one at the root and one under `frontend/`.

4. **Windows disk was at ~97% full.** `node_modules` + venv need ~1.5–2 GB.

---

## 5. What the project still needs — in priority order

**Only the first three matter. None of them is code.**

| # | Task | Who | Why it matters |
|---|---|---|---|
| 1 | **Two photographs** — front + side, arms held slightly away from the body, whole body in frame, plain background, plus your exact height in cm | you | The capture pipeline has never processed a real photo. This is the only untested link in the system. |
| 2 | **Tape-measure 2–3 real shirts** — see `docs/GARMENT_MEASUREMENT_PROTOCOL.md` | you | Moves garment-data confidence from 0% to 100% |
| 3 | **Tape-measure your own chest, waist, shoulder** | you | Calibrates the two unvalidated constants (see §6) |
| 4 | Validation study against tape measurements | later | The biggest gap between a demo and a final-year project |
| 5 | Real brand size charts (transcribed, with source URLs) | later | The provenance system already supports this |

---

## 6. The two numbers most likely to be wrong

Both are **modelling assumptions, not measured values**, and both are
documented in `docs/MEASUREMENT_MODEL.md` §6:

```
tailor_shoulder = (landmark_span + 5 cm) × 1.08
                                   ▲        ▲
                     acromion offset    back curvature
```

The shoulder can veto a size, so an error here changes every recommendation.
**One tape measurement of the shoulder is the highest-value calibration
available.** The depth-to-width fallback ratios (chest 0.72, waist 0.78,
hip 0.75) are the second.

---

## 7. Where to read next

| File | Read it when |
|---|---|
| `RUN_ME_FIRST.md` | Getting it running |
| `PROJECT_STATUS.md` | You want the current build state |
| `docs/ARCHITECTURE.md` | Understanding the layers |
| `docs/FIT_ENGINE.md` | Touching anything about fit or scoring |
| `docs/MEASUREMENT_MODEL.md` | Touching capture, calibration or geometry |
| `docs/LIMITATIONS.md` | Before claiming anything about accuracy |
| `docs/NOVELTY.md` | Writing the report — says what is *not* claimed |
| `docs/DEMO_SCRIPT.md` | Before the demonstration |

---

## 8. Rules this project holds itself to

Please keep these. They are why the work is defensible.

- **Never state an accuracy figure.** No validation study has been run.
- **Never present an estimate as a measurement.** Every value carries its
  source (`estimated` / `user_confirmed` / `tape_measured`) and a confidence.
- **Never put invented measurements under a real brand name.**
- **Never claim cloth physics.** The garment shell is geometric.
- **Cite, don't claim.** The silhouette-ellipse method (Aslam et al., IET
  Computer Vision 2017) and ease-based fit evaluation (*Textiles*, 2026) are
  established work that this project reuses.

---

## 9. Opening prompt for a new assistant session

Paste this at the start of a fresh conversation:

> I'm continuing a B.Tech final-year project called **Project Vitruvian** — a
> garment-body fit system for men's shirts. The repository is already built and
> working; I am not starting from scratch.
>
> **Before doing anything, read `HANDOFF.md` at the repository root, then
> `PROJECT_STATUS.md`.** Between them they cover what is built, what is
> deliberately excluded, the decisions already made, and the gotchas.
>
> Key things to know up front:
> - It runs with `python start.py` (needs Python 3.11 or 3.12 only).
> - 126 backend tests and 12 frontend specs must stay passing.
> - The project holds itself to strict academic honesty: no accuracy figures
>   are claimed, estimates are never presented as measurements, and the demo
>   catalogue is fictional and labelled as such. Please keep that.
> - The backend does **not** auto-reload — restart it to see changes.
>
> My immediate task is: **[describe what you want done]**

---

## 10. If you are moving machines

> Step-by-step, with checks at each stage: **`SETUP_ON_NEW_MACHINE.md`**

```bash
# on the new machine
git clone <your repo>          # or unzip the archive
cd project-vitruvian
python start.py                # first run installs everything
```

For development you also need Node 20+:

```bash
npm run setup          # backend venv + frontend dependencies
npm run fetch:models   # MediaPipe assets (~44 MB, git-ignored)
npm run dev            # backend :8000 + Vite :5173
npm run check          # lint + types + tests, both halves
```

The MediaPipe model files are **not** in git and **not** in the archive — they
are re-downloaded by `npm run fetch:models`. The prebuilt `frontend/dist` in
the archive already contains a copy, which is why `python start.py` works
without them.
