# Project Status

**Last updated:** 2026-10-27
**Release:** 2 — complete, on branch `feat/release-2`

---

## Release 2 at a glance

Ten phases, each committed with every gate green. What changed, and why it
mattered:

| Phase | What it did | The thing worth knowing |
|---|---|---|
| 1 | Male and female bodies through the whole domain | Two sets of modelling assumptions, side by side in the same files, so one study can correct both |
| 2 | Catalogue rebuilt as per-gender lines | Generated, so "the cut label describes the actual ease" is true by construction rather than by hand |
| 3 | Heatmap coloured by the fit bands | The headline defect: the 3D body was coloured by absolute distance while the engine scored against bands, so a good knit was painted as a warning |
| 4 | Height rescaling, ideal garment targets, two-tier validation | The engine inverted — a garment built from the targets scores exactly 100, asserted at both band edges |
| 5 | Sub-pixel silhouette, female levels, a gate that acts | Quality was scored and ignored: a capture with a zeroed component still returned girths with confidence 0.0 |
| 6 | Guided onboarding, routing, top bar | Where the women's path finally became reachable from the interface |
| 7 | Type in a garment you own; a tie-break rule | Neighbouring sizes routinely both score 100, and the winner was whichever arrived first |
| 8 | Code splitting, contrast, responsive | Initial download 532 kB → 214 kB gzipped; two real WCAG AA failures fixed |
| 9 | End-to-end verification and documentation | 20 Playwright tests across both body types at two widths |

Work after Release 2, on `master`:

| | What it did | The thing worth knowing |
|---|---|---|
| Garment source | Measuring one you own, as a peer of the catalogue | It drives the verdict, the 3D shell and the heatmap, and still reaches no database |
| Lower body | Trousers, jeans, shorts and joggers end to end | A trouser is supported by the waist, not hung from the shoulders, so the waistband is critical and the ease is an order of magnitude smaller |
| Capture | Mirror-ensemble pose, and separable legs | The legs could not be measured at all before: below the crotch the body's midline is the gap between them |
| Interface | A welcome screen, and two palettes | Colour means fit in the workspace, so the warmth went where no verdict can be confused by it |

### Where it stands

| | |
|---|---|
| Backend tests | 509 |
| Frontend tests | 194 |
| End-to-end tests | 13 (desktop 1440px, mobile 390px) |
| ruff / mypy (strict) / oxlint / tsc (strict) | clean |
| Colour contrast | every token meets WCAG AA |
| Initial download | 217 kB gzipped |
| Catalogue | 72 products, 3 brands, upper and lower body |
| Validation against real bodies | **none** |

That last row is not an oversight and it is not going to be quietly filled in.
No accuracy figure appears anywhere in the system or its interface, because
none has been measured. [docs/VALIDATION.md](docs/VALIDATION.md) describes the
study that would produce one.

### Known gaps

- The catalogue is synthetic. Provenance weight `SYNTHETIC_DEMO` = 0.0, so the
  system reports 0% garment-data confidence on its own data.
- The women's modelling constants are drafting convention, not survey data.
- `pose_landmarker_heavy` is available and uncompared against `full`.
- The 3D view draws no trouser shell; the legs are plain cylinders.
- Leg depth is assumed with no fallback, because the legs overlap in profile.
- Neck girth is not estimated; collar fit is skipped with a stated reason.
- Nothing is persisted, so a reload starts again.

---

## Completed

### Phase 0 — Project foundation ✅

| Item | Detail |
|---|---|
| Repository | `git` initialised, `.gitignore`, `.gitattributes` (LF normalisation), `.editorconfig` |
| Python | 3.11.9 pinned (`.python-version`); venv at `backend/.venv` |
| Node | 24.18.0; pinned via `.nvmrc` |
| Backend | FastAPI 0.141.1, Pydantic 2.13.5, SQLAlchemy 2.0.52, NumPy 2.4.6 |
| Frontend | React 19.2, Vite 8.2, TypeScript 6.0 (**strict**), Tailwind 4.3 |
| 3D | three 0.185, @react-three/fiber 9.7, drei 10.7 |
| CV | @mediapipe/tasks-vision 1.0.1 (browser WASM) |
| Scanning | @zxing/browser 0.2.1 |
| Config | Settings via `pydantic-settings`, repo-root-anchored paths |
| Logging | Single `configure_logging` entry point |
| API | `/api/health` reporting interpreter + platform + architecture |
| Dev scripts | Cross-platform Node helpers (`setup`, `dev`, `py`, `venv`) |
| Lock file | `backend/requirements.lock.txt` (40 pinned packages) |

**Verified working:** frontend at `127.0.0.1:5173` renders and reaches the
backend through the Vite proxy; `/api/health` returns live runtime data.

**Quality gates green:**
- pytest — 8 passed
- ruff — clean
- mypy (strict) — clean, 11 source files
- tsc (strict) + vite build — clean, 258 kB / 81 kB gzipped

### Phase 1 — Fit engine ✅

Pure domain logic, no framework imports, fully testable from numbers.

| Module | Responsibility |
|---|---|
| `domain/enums.py` | 11 body sites, 9 garment dimensions, garment class, sleeve style, provenance |
| `domain/values.py` | Validated scalars — NaN, infinity and negatives rejected at construction |
| `domain/body.py` | `BodyMeasurement` (source + confidence), frozen `BodyProfile` |
| `domain/garment.py` | `Fabric`, `GarmentMeasurement` (provenance required), `GarmentSize`, `Garment` |
| `fit/config.py` | Dimension pairings, ease bands per garment class and fit intent, each with a written rationale |
| `fit/material.py` | Stretch capability and the relief actually applied |
| `fit/scoring.py` | Plateau scoring curve, classification, verdict capping |
| `fit/trace.py` | `FitDimensionResult`, `ConfidenceBreakdown`, `SizeFitResult` |
| `fit/engine.py` | Orchestration, shoulder veto, confidence assembly |

**Verified:** 40 tests passing, ruff clean, strict mypy clean across 21 files.
`backend/scripts/demo_fit.py` prints a full analysis for inspection.

Reference body (100 cm chest, 46 cm shoulder) against the reference shirt:

```
SIZE   SCORE      VERDICT   LIMITING DIMENSION
L      100.0    excellent   -
XL      92.0         good   Shoulder +4.0 cm
M       86.9   acceptable   Chest +11.0 cm
S       60.5   acceptable   Chest +5.0 cm
```

### Phase 4 — Measurement engine ✅

| Module | Responsibility |
|---|---|
| `schemas/capture.py` | Browser contract — landmarks, silhouette profile, dimensions. No field can carry an image. |
| `measurement/geometry.py` | Scale calibration, Ramanujan ellipse perimeter, shape-coefficient solving |
| `measurement/anatomy.py` | Landmark names, body levels, shoulder conversion |
| `measurement/quality.py` | Five observable quality components, weighted geometric combination |
| `measurement/engine.py` | Orchestration, degradation without a side view |

Round-trip verified: a synthetic body of known dimensions is rendered to a
silhouette and recovered to within 0.5%.

### Phase 5 — Cross-section body model ✅

`bodymodel/cross_section.py` — the representation the system is built around.
Measurement, 3D visualisation and fit all read the same object.

### Phase 6 — 3D body, heatmap and interface ✅

React app verified live in the browser: measurement entry with source badges →
3D cross-section avatar → garment selection → fit analysis with full trace →
heatmap on the body → cross-brand table.

### Phase 3 — Browser capture ✅

MediaPipe pose + segmentation running as WebAssembly in the browser. Models
load in under a second from the app's own origin. Photographs are decoded,
measured and discarded locally.

Silhouette extraction measures the run of foreground containing the body's
midline, not the full mask extent — 12 vitest tests over hand-built masks
cover the arm-isolation behaviour, which is the crux of the algorithm.

**Verified:** models load; extraction logic tested against synthetic masks.
**Not verified:** end-to-end against a real photograph. That needs a subject.

### Phase 7 — Barcode, demo profiles, documentation ✅

- Barcode lookup by camera or typed number, resolving to product + size
- Five constructed demonstration bodies. Reference → L, Broad shoulders → XL
  on an identical 100 cm chest, Long torso → XL on identical girths,
  Smaller frame → S
- Six documents, 1,083 lines: architecture, measurement model, fit engine,
  novelty, limitations, garment protocol

### Phase 8 — Comparison, measured sections, dev reliability ✅

- **Size comparison matrix**: every size against every dimension in one grid.
  The per-size panel answers "how does L fit?"; this answers "why L and not
  XL?" by putting the columns side by side.
- **Measured cross-sections** survive the round trip. A captured body is
  rendered with the depth actually measured rather than an assumed ratio, and
  a user correction rescales the measured shape instead of replacing it.
- **Dev-server reliability**: auto-reload made opt-in after it was caught
  twice serving stale code silently; `/api/health` now reports uptime.

### Phase 9 — Personal calibration loop ✅

One tape measurement corrects several estimates. The discrepancy between the
elliptical model and a real tape reading is a property of the person, not of
the site they measured, so the solved coefficient is applied across the stack.

```
Uncalibrated chest : 99.6 cm    Tape: 103.5 cm    k = 1.0388
Chest 99.6 -> 103.5   Waist 88.6 -> 92.0   Hip 96.8 -> 100.5
```

Width and depth are left alone — they came from the silhouette and were not
what was wrong. Calibrating twice converges rather than compounding.

### Phase 10 — Two-garment comparison and distribution ✅

- **Compare two garments**: both scored against the same body by the same
  engine, laid dimension against dimension. Completes the P1 list.
- **Single-command distribution.** The backend now serves the built frontend
  when `frontend/dist` is present, so the packaged project runs with
  `python start.py` and needs only Python 3.11/3.12 — no Node, no build step.
- `npm run package` produces `dist/project-vitruvian.zip` (18.8 MB),
  verified by extracting to a clean directory and running it from scratch.

---

## In progress

Nothing blocking. Remaining work is real-data validation.

---

## Not started

Two-garment side-by-side comparison (P1) · validation study against tape
measurements (P2) · accounts, female proportions, lower-body garments (P3).

---

## Technical decisions

| Decision | Rationale |
|---|---|
| **CV in the browser, not the backend** | Images never leave the device; removes `mediapipe`/`opencv` — the least portable Python packages across Windows and Apple Silicon |
| **Vite, not Next.js** | No SSR benefit on localhost; SSR actively complicates R3F and MediaPipe, both browser-only |
| **Python 3.11, not 3.14** | 3.14 lacks reliable binary wheels for the scientific stack on Windows x64 *and* macOS ARM64 |
| **Cross-section body model, not a rigged human mesh** | Zero asset dependency; the avatar *is* the measurement model made visible; guarantees the 3D view and the numeric fit agree |
| **Blue accent colour** | Green/amber/red reserved exclusively for fit semantics, so colour in the UI always means something about fit |
| **Explicit IPv4 binding** | Vite binds IPv6-only on Windows; macOS prefers IPv4 — the two machines would disagree about reachability |
| **`ValueError` → HTTP 422** | Domain engines raise `ValueError` for physically impossible input; that is a client error, not a server fault |
| **Woven and knit scored separately** | A knit borrows ease from its own stretch and is cut far closer; one set of ease targets would oversize every t-shirt by up to two sizes |
| **Stretch as relief, not inflation** | Fabric stretch is a capability. Adding it unconditionally made well-fitting knits read as oversized |
| **Verdict capped by worst dimension** | A weighted average called a shirt with a genuinely too-tight chest "excellent" |
| **Shoulder as a hard constraint** | Ease-based scoring rewards room, so without a veto the largest size always wins |

---

## Known issues

| Issue | Severity | Notes |
|---|---|---|
| **Uvicorn `--reload` hangs on this setup** | **Resolved** | Detects a change, logs `Reloading...`, never starts the replacement worker — the old process keeps serving old code silently. Auto-reload is now opt-in (`npm run dev:backend:watch`) and `/api/health` reports `uptime_seconds` so staleness is visible. |
| Capture path untested against a real photograph | **Open** | Models load, extraction is tested against synthetic masks, geometry round-trips to 0.5%. Needs a real subject. |
| `StarletteDeprecationWarning`: `httpx` with `TestClient` is deprecated in favour of `httpx2` | Low | Tests pass. Migrate when convenient; not on the critical path. |
| Disk space: ~7.5 GB free on the Windows machine | Medium | Sufficient for now. Worth clearing before the model assets land. |
| Repo lives under `Downloads/` | Low | Works fine; relocating is a `git clone` away. |

---

## Waiting on the user

| # | Need | Why it matters |
|---|---|---|
| 1 | Front + side photographs | The only untested link. Everything else is verified; the capture path has run against synthetic masks but never a real photo. |
| 2 | Tape measurements of 2–3 real shirts | Turns the catalogue from `SYNTHETIC_DEMO` to `PHYSICALLY_MEASURED`, and lifts garment-data confidence off zero. See `docs/GARMENT_MEASUREMENT_PROTOCOL.md`. |
| 3 | One tape measurement of shoulder width | The highest-impact calibration available — the shoulder can veto a size, so its two correction constants matter more than any other. |

None block development. The system is demonstrable today with manual entry and
demo profiles; real data makes it defensible rather than merely working.
