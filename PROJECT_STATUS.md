# Project Status

**Last updated:** 2026-09-07 20:35 IST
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

---

## In progress

**Phase 1 — Fit engine.** Pure-Python domain logic: dimension pairing, ease
calculation, material stretch adjustment, per-dimension scoring, shoulder veto,
aggregate scoring, and the `FitTrace` structure that drives all explanation UI.
Built and tested headless before any UI is attached.

---

## Not started

Phases 2–12: garment catalogue · body capture · measurement engine · 3D
cross-section body · recommendation · cross-brand · heatmap · explanation UI ·
barcode · polish · docs.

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
