# Project Vitruvian

**Garment–body compatibility through a unified cross-section measurement model.**

Vitruvian estimates a person's body dimensions from two photographs, represents
both the body and the garment as a stack of anatomical cross-sections, and
compares them geometrically to answer a question size charts cannot:

> *Will this shirt actually fit me — and if not, which size or brand will?*

The design principle is that the body model, the 3D visualisation, and the fit
calculation are **three views of one geometry**, not three separate subsystems.
The ellipse fitted to your chest to estimate its circumference *is* the ring
rendered in 3D *is* the ring the garment's chest is measured against.

---

## Status

**Feature-complete and tested; not validated against real bodies.** Those are
two different things, and the distinction is the point of this project.

What that means concretely: 466 backend tests and 88 frontend tests pass, an
end-to-end suite walks both body types from the first question to a
recommendation in a real browser at two screen widths, and every number the
system shows can be traced to the rule that produced it. What it does *not*
mean is that any measurement has been checked against a tape on a real person.
**No accuracy figure is claimed anywhere**, because none has been earned —
see [docs/VALIDATION.md](docs/VALIDATION.md) for the study that would earn one.

See [PROJECT_STATUS.md](PROJECT_STATUS.md) for the feature-by-feature state.
The processing-pipeline panel in the running app is generated from the same
source of truth, so the UI cannot claim a capability the codebase does not
have.

![The welcome screen](docs/screenshots/welcome-1440.png)

![The workspace at 1440px](docs/screenshots/workspace-male-1440.png)

The two screens look like different places on purpose. In the workspace,
colour carries fit verdicts and has to be read carefully; the welcome and
onboarding screens show no verdicts, so nothing there can be mistaken for one
and they can afford to be warm. `scripts/check-contrast.mjs` holds both
palettes to WCAG AA against the backgrounds each is actually drawn on.

---

## Requirements

| Tool | Version | Notes |
|---|---|---|
| Python | **3.11** | Pinned in `.python-version`. macOS system Python 3.9 is **not** supported. |
| Node.js | **20+** (24 recommended) | Pinned in `.nvmrc`. |

Install Python 3.11 if needed:

```bash
# Windows
winget install Python.Python.3.11
```

```bash
# macOS
brew install python@3.11
```

## Setup

One command, identical on Windows and macOS:

```bash
npm run setup
```

This creates the backend virtual environment, installs backend and frontend
dependencies, and creates `.env` from `.env.example`.

## Running

```bash
npm run dev
```

| Service | URL |
|---|---|
| Frontend | http://127.0.0.1:5173 |
| API | http://127.0.0.1:8000 |
| API docs (OpenAPI) | http://127.0.0.1:8000/docs |

The Vite dev server proxies `/api` to the backend, so the browser sees a single
origin and CORS is not involved in development.

**The backend does not auto-reload.** Uvicorn's reloader on this setup detects a
change, logs `Reloading...`, and then never starts the replacement worker - so
the old process carries on serving old code, silently. Restart the backend to
pick up changes. `npm run dev:backend:watch` opts back in if you want it.

`/api/health` reports `uptime_seconds` for the same reason: a server that has
been up longer than your last edit is serving the previous version.

## Checks

```bash
npm run check
```

Runs lint, type-check, colour contrast and tests across both halves of the
project. Individually:

| Command | What it does |
|---|---|
| `npm run test` | pytest + vitest (466 + 88) |
| `npm run lint` | ruff + oxlint |
| `npm run typecheck` | mypy (strict) + tsc (strict) |
| `npm run check:contrast` | every colour token against WCAG AA |
| `npm run test:e2e` | Playwright, both body types, 1440px and 390px |
| `npm run screenshots` | rewrite `docs/screenshots/` from the running app |

`npm run test:e2e` needs the backend running (`npm run dev`); it starts the
frontend itself if one is not already up. `npm run benchmark` times the
endpoints that do real work and states its own method.

---

## Architecture

```
BROWSER                                    all image data stays here
  camera / file input
    → MediaPipe Pose Landmarker (WASM)
    → MediaPipe segmentation → silhouette widths
  ══════ only derived scalars cross this boundary ══════
    → React Three Fiber: cross-section body, garment shell, fit heatmap

BACKEND (FastAPI)
  measurement/    scale calibration → elliptical girth model → confidence
  bodymodel/      measurements → cross-section stack
  garment/        catalogue, provenance, fabric properties
  fit/            ease → material adjustment → scoring → FitTrace
  recommendation/ size ranking, cross-brand equivalence

SQLite (via SQLAlchemy)
```

**Why computer vision runs in the browser.** Pose and segmentation inference
happen client-side as WebAssembly. Body photographs are never uploaded and never
stored — privacy becomes a property of the architecture rather than a policy.
It also keeps the backend free of the `mediapipe` and `opencv` packages, which
are the least portable part of the Python ecosystem across Windows and Apple
Silicon.

### Documentation

| Document | Covers |
|---|---|
| [ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, the client-side CV decision, configuration, model licences |
| [MEASUREMENT_MODEL.md](docs/MEASUREMENT_MODEL.md) | Calibration, silhouette extraction, elliptical girth, confidence, validation status |
| [FIT_ENGINE.md](docs/FIT_ENGINE.md) | Pairing, ease bands, material model, scoring, the shoulder veto, cross-brand |
| [BODY_SURFACE.md](docs/BODY_SURFACE.md) | Superelliptical sections, the garment shell, the clearance field, rendering |
| [SMPL_INVESTIGATION.md](docs/SMPL_INVESTIGATION.md) | Whether to adopt SMPL-X: licensing, compute, and why the answer is no |
| [ADVANCEMENT_REPORT.md](docs/ADVANCEMENT_REPORT.md) | The 3D upgrade: what changed, defects fixed, tests, benchmarks, next steps |
| [VALIDATION.md](docs/VALIDATION.md) | How accuracy would be measured, and why no figure is quoted yet |
| [NOVELTY.md](docs/NOVELTY.md) | What is and is not claimed, comparison with existing systems, references |
| [LIMITATIONS.md](docs/LIMITATIONS.md) | What is unvalidated, unvalidated constants, scope, future work |
| [GARMENT_MEASUREMENT_PROTOCOL.md](docs/GARMENT_MEASUREMENT_PROTOCOL.md) | How to tape-measure a real shirt into the catalogue |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | What is built, in progress, and blocked |
| [HANDOFF.md](HANDOFF.md) | **Start here** when picking the project up on a new machine or with a new assistant |

---

## Two-machine development

The project is developed on a Windows x64 laptop and an Apple Silicon MacBook
from one repository. Portability is enforced rather than assumed:

- Paths are resolved from the repository root, never from the working directory
- Both dev servers bind `127.0.0.1` explicitly (Vite otherwise binds IPv6-only
  on Windows, which the two platforms resolve differently)
- `.gitattributes` normalises line endings
- Node helper scripts replace shell scripts, so `npm run` works in PowerShell,
  cmd and zsh alike
- `/api/health` reports the interpreter, platform and architecture actually
  serving the request

---

## Honesty policy

This is an academic prototype and its credibility depends on not overstating
what it does.

- Body measurements are **estimates** from a documented geometric model, not
  physical measurements. Every measurement carries its source
  (`ESTIMATED` / `USER_CONFIRMED` / `TAPE_MEASURED`) and a computed confidence.
- Every garment dimension carries provenance (official size chart, physically
  measured, or user entered) and is labelled as such in the interface.
- The garment shell is a geometric approximation. **No cloth physics is
  simulated** and none is claimed.
- No accuracy figure is stated anywhere until a real validation study has been
  run against tape measurements.

## Licence

Academic project. Third-party model licences are recorded in
`docs/ARCHITECTURE.md`.
