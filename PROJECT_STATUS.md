# Project Status

**Last updated:** 2026-09-07 23:55 IST
**Milestone:** progress demonstration — 2026-09-09 11:30 IST
**Code freeze:** 2026-09-09 08:00 IST (rehearsal only after this point)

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

---

## In progress

**Phase 3 — Browser capture.** MediaPipe pose + segmentation in the browser,
feeding the capture contract. Manual measurement entry already covers this path
end to end, so this adds the photo route rather than unblocking anything.

---

## Not started

Barcode/QR scanning (P1) · what-if size comparison (P1) · demo profiles (P1) ·
personal calibration loop (P2) · validation study (P2).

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
| `StarletteDeprecationWarning`: `httpx` with `TestClient` is deprecated in favour of `httpx2` | Low | Tests pass. Migrate when convenient; not on the critical path. |
| Disk space: ~7.5 GB free on the Windows machine | Medium | Sufficient for now. Worth clearing before the model assets land. |
| Repo lives under `Downloads/` | Low | Works fine; relocating is a `git clone` away. |

---

## Waiting on the user

| # | Need | When |
|---|---|---|
| 1 | Front + side photographs for tuning the measurement pipeline against a real body | Phase 3 (~Tue morning) |
| 2 | Tape measurements of 2–3 real shirts, and own chest/waist | Phase 2–4 (~Tue midday). A measurement protocol will be provided. |

Neither blocks development — both phases are built against synthetic fixtures
first, and the real data refines rather than unblocks them.
