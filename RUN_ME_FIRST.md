# Project Vitruvian — how to run it

**Garment–body compatibility through a unified cross-section measurement model.**

---

## One command

```bash
python start.py
```

Then open **http://127.0.0.1:8000** — it opens by itself if it can.

The first run creates a virtual environment and installs dependencies, which
takes a minute or two and needs an internet connection. Every run after that
starts in a couple of seconds and needs no network at all.

---

## What you need

| | |
|---|---|
| **Python 3.11 or 3.12** | The only requirement. |
| Internet | First run only, to install dependencies. |

**Node.js is not required to run this.** The interface is already built and
included, and the backend serves it. Node is only needed if you want to modify
the frontend — see *Developing* below.

If `python` on your machine is a different version:

```bash
py -3.11 start.py        # Windows
python3.11 start.py      # macOS / Linux
```

Install Python 3.11 if you need it:

```bash
winget install Python.Python.3.11     # Windows
brew install python@3.11              # macOS
```

---

## What you should see

The interface opens with a 3D body and a catalogue of garments. Nothing needs
configuring; the database ships seeded.

A two-minute tour that shows what the system actually does:

1. Under **Demonstration bodies**, click **Reference**, then choose
   **Classic Oxford Shirt**. It recommends **L**.
2. Now click **Broad shoulders**. Same 100 cm chest — only the shoulders
   differ. The recommendation moves to **XL**.

   *That is the whole point of the project: two bodies with an identical chest
   measurement needing different sizes, which a size chart cannot express.*
3. Expand any row under **Fit analysis** to see the actual calculation.
4. Scroll to **The same body, across brands** — one body, different size
   letters, with no conversion table anywhere in the system.
5. Try the barcode `8901234500028` under **Scan a garment**.

The full walkthrough is in [`docs/DEMO_SCRIPT.md`](docs/DEMO_SCRIPT.md).

---

## Honest notes

- **Measurements are estimates**, from a documented geometric model. Every one
  carries its source and a confidence, and none is presented as a physical
  measurement. No accuracy figure is claimed anywhere, because no validation
  study has been run.
- **The catalogue is demonstration data.** The four brands are fictional. Real
  brand names are not used with invented measurements, because that would
  misrepresent a real company's sizing. This is why the interface reports low
  garment-data confidence — it is being truthful, not broken.
- **The garment shell is geometric.** No cloth physics is simulated and none is
  claimed.
- **Photographs never leave your device.** Pose detection and segmentation run
  in your browser; only derived numbers reach the backend. The request schema
  has no field capable of carrying an image.

---

## Developing

Requires **Node.js 20+** as well.

```bash
npm run setup          # backend venv + frontend dependencies
npm run fetch:models   # MediaPipe assets, excluded from this archive
npm run dev            # backend on :8000, Vite on :5173
```

| Command | What it does |
|---|---|
| `npm run check` | lint + type-check + tests, both halves |
| `npm run test` | pytest (126 tests) + vitest (12) |
| `npm run package` | rebuild this archive |
| `npm run package -- --with-history` | rebuild it **with the git history**, for moving machines without a remote |

> **The backend does not auto-reload.** Uvicorn's reloader on this project
> detects a change, logs `Reloading...`, and then never starts the replacement
> worker — so the old process carries on serving old code, silently. Restart it
> to pick up changes. `/api/health` reports `uptime_seconds` so a stale server
> is visible rather than invisible.

---

## Documentation

| Document | Covers |
|---|---|
| [README.md](README.md) | Overview and architecture |
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | Layers, the client-side CV decision, licences |
| [docs/MEASUREMENT_MODEL.md](docs/MEASUREMENT_MODEL.md) | Calibration, silhouette extraction, elliptical girth, confidence |
| [docs/FIT_ENGINE.md](docs/FIT_ENGINE.md) | Ease bands, material model, scoring, the shoulder veto |
| [docs/NOVELTY.md](docs/NOVELTY.md) | What is and is not claimed, with citations |
| [docs/LIMITATIONS.md](docs/LIMITATIONS.md) | What is unvalidated, and future work |
| [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) | Walkthrough for a demonstration |
| [PROJECT_STATUS.md](PROJECT_STATUS.md) | What is built, and what is not |

---

## If something goes wrong

| Symptom | Fix |
|---|---|
| `Python 3.x was found, but this project needs 3.11 or 3.12` | Install 3.11 and run `py -3.11 start.py` |
| Port 8000 already in use | Stop the other process, or edit `PORT` in `start.py` |
| Blank page | Check the terminal — if it says *serving the API only*, `frontend/dist` is missing from the archive |
| Dependency install fails | Check your connection; delete `backend/.venv` and run again |
