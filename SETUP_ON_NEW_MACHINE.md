# Running this project on a new machine

Follow these in order. Each step has a **check** — if the check passes, move
on. If it fails, the fix is at the bottom.

Total time: about 15 minutes, most of it downloads.

---

## Phase 1 — Before you leave the old machine

### 1.1 Copy the archive somewhere you can reach

Take **`project-vitruvian-full.zip`** (27 MB, includes the git history).

Put it on a USB drive, Google Drive, or email it to yourself. Any of these is
fine — it is a single file.

> **Check:** you can see the file from a second device.

### 1.2 Nothing else is needed

You do **not** need GitHub, an account, or a network share. The archive
contains the source, the documentation, the presentation, the built interface,
the seeded database, and the full commit history.

---

## Phase 2 — On the new machine

### 2.1 Install Python 3.11 or 3.12

This is the **only** hard requirement.

```bash
winget install Python.Python.3.11        # Windows
```
```bash
brew install python@3.11                 # macOS
```

> **Check:** `py -3.11 --version` (Windows) or `python3.11 --version` (macOS)
> prints a 3.11.x version.

**Not 3.13 or 3.14.** The scientific packages this project uses do not have
reliable prebuilt wheels for those yet, and installation will fail.

### 2.2 Install Node.js 20+ — only if you will edit code

Skip this if you only want to *run* the project.

```bash
winget install OpenJS.NodeJS.LTS         # Windows
brew install node                        # macOS
```

> **Check:** `node --version` prints v20 or higher.

### 2.3 Unzip

Put it somewhere with a short, simple path. Avoid `Downloads` — some systems
clear it.

```
Windows :  C:\dev\project-vitruvian
macOS   :  ~/dev/project-vitruvian
```

> **Check:** you can see `start.py` and `HANDOFF.md` in that folder.

### 2.4 Run it

Open a terminal **in that folder** and run:

```bash
python start.py
```

If that says the wrong Python version:

```bash
py -3.11 start.py            # Windows
python3.11 start.py          # macOS
```

The first run creates an environment and installs dependencies. It takes one
to two minutes and needs internet. Every run afterwards starts in seconds and
needs no network.

> **Check:** the browser opens at **http://127.0.0.1:8000** and you see a 3D
> body on the right and panels on the left.

### 2.5 Confirm it actually works

In the running app:

1. Under **Demonstration bodies**, click **Reference**
2. Choose **Classic Oxford Shirt** from the catalogue
3. It should recommend **Size L**
4. Now click **Broad shoulders** — it should change to **Size XL**

> **Check:** the recommendation changed from L to XL. If it did, the whole
> chain works: body model → fit engine → recommendation → interface.

### 2.6 Optional — confirm the tests still pass

Only if you installed Node:

```bash
npm run setup      # one time, installs dev dependencies
npm run check      # lint + type-check + tests, both halves
```

> **Check:** `126 passed` for the backend and `12 passed` for the frontend.

---

## Phase 3 — Start the new Claude session

### 3.1 Point it at the folder

Open Claude on the new machine and give it access to the project folder.

### 3.2 Paste this as your first message

Copy everything between the lines, then add your task at the end.

---

I'm continuing a B.Tech final-year project called **Project Vitruvian** — a
garment-body fit system for men's shirts. The repository is already built and
working; I am **not** starting from scratch.

**Before doing anything, read `HANDOFF.md` at the repository root, then
`PROJECT_STATUS.md`.** Between them they cover what is built, what is
deliberately excluded, the decisions already made, and the gotchas.

Key things to know up front:

- It runs with `python start.py` and needs Python 3.11 or 3.12 only.
- 126 backend tests and 12 frontend specs must stay passing. Run `npm run check`.
- The project holds itself to strict academic honesty: **no accuracy figures
  are claimed anywhere**, estimates are never presented as measurements, and
  the demonstration catalogue is fictional and labelled as such. Please keep
  all of that.
- The backend does **not** auto-reload — restart it to see changes. This is
  deliberate; the reloader silently serves stale code.
- Do not add SMPL-X, diffusion models, cloth physics or photorealistic
  try-on. These were explicitly excluded and the reasons are in `HANDOFF.md`.

My immediate task is: **[write what you want done here]**

---

### 3.3 Check it understood

Ask it: *"summarise what this project is and what its current status is."*

> **Check:** it mentions cross-sections, the fit engine, and that measurement
> accuracy is **not validated**. If it does not mention the unvalidated
> status, tell it to read `HANDOFF.md` again before continuing.

---

## If something goes wrong

| Problem | Fix |
|---|---|
| `Python 3.x found, but this project needs 3.11 or 3.12` | Install 3.11, then run `py -3.11 start.py` |
| Port 8000 already in use | Close whatever is using it, or change `PORT` at the top of `start.py` |
| Page loads but is blank | Look at the terminal. If it says *serving the API only*, `frontend/dist` did not extract — unzip again |
| Dependency install fails | Check internet. Then delete `backend/.venv` and run `python start.py` again |
| Changes to backend code do nothing | Expected — the backend does not auto-reload. Stop it with Ctrl+C and start it again |
| `npm run dev` has no 3D or camera | Run `npm run fetch:models` — the MediaPipe files are not in the archive |
| Tests fail after the move | Run `npm run setup` first; the dev dependencies are not in the archive |

---

## What you still owe the project

None of these are code, and none can be done by an assistant:

1. **Two photographs** — front and side, arms held slightly away from your
   body, whole body in frame, plain background. Plus your exact height in cm.
   *The capture pipeline has never processed a real photograph.*
2. **Tape-measure 2–3 real shirts** — see `docs/GARMENT_MEASUREMENT_PROTOCOL.md`
3. **Tape-measure your own chest, waist and shoulder** — calibrates the two
   constants most likely to be wrong

These are listed in `HANDOFF.md` §5 so the next session picks them up.
