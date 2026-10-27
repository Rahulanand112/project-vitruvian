/**
 * Re-capture the frontend test fixtures from the real backend.
 *
 *   npm run fixtures          (from the repo root)
 *
 * The component tests render against responses this produced rather than
 * against payloads somebody typed. A hand-written fixture is a fixture that
 * slowly stops resembling what the server sends - a field is added, a nested
 * shape changes, and the tests keep passing against a response that no longer
 * exists anywhere. Regenerating is the only way to keep them honest, so it is
 * one command.
 *
 * Runs the backend in-process through its own test client; no server needs to
 * be up, and nothing is written to the application database.
 */
import { spawn } from 'node:child_process'
import { dirname, join, resolve } from 'node:path'
import { fileURLToPath } from 'node:url'

const REPO_ROOT = resolve(dirname(fileURLToPath(import.meta.url)), '..')

const PYTHON_SOURCE = String.raw`
import json, pathlib, logging, sys
logging.disable(logging.INFO)
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)
out = pathlib.Path(sys.argv[1])
out.mkdir(parents=True, exist_ok=True)

PROFILE = {
    "label": "Reference body", "height_cm": 175.0, "body_type": "male",
    "fit_intent": "regular",
    "measurements": [
        {"site": s, "value_cm": v, "source": "estimated", "confidence": 0.8,
         "method": "captured fixture"}
        for s, v in [("chest_girth", 100.0), ("waist_girth", 88.0),
                     ("hip_girth", 98.0), ("shoulder_width", 46.0),
                     ("neck_girth", 39.0), ("sleeve_length", 62.0),
                     ("outseam_to_hip", 55.0), ("upper_arm_girth", 32.0)]
    ],
}

def write(name, payload):
    (out / name).write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"  {name}")

def ok(response):
    if response.status_code != 200:
        raise SystemExit(f"{response.request.url}: {response.status_code}\n{response.text[:300]}")
    return response.json()

products = ok(client.get("/api/catalogue/products",
                         params={"body_type": "male", "garment_type": "tshirt"}))
if not products:
    raise SystemExit("the catalogue is empty - run backend/scripts/seed_db.py first")
product_id = products[0]["id"]

write("products.json", products)
write("analysis.json", ok(client.post("/api/fit/analyse",
      json={"profile": PROFILE, "product_id": product_id})))
write("idealGarment.json", ok(client.post("/api/fit/ideal-garment",
      json={"profile": PROFILE, "garment_type": "tshirt"})))
write("measurementRanges.json", ok(client.get("/api/body/measurement-ranges",
      params={"body_type": "male"})))
surface = ok(client.post("/api/bodymodel/surface",
      json={"profile": PROFILE, "product_id": product_id, "size_label": "M"}))
write("heatmap.json", surface["heatmap"])
`

const target = join(REPO_ROOT, 'frontend', 'src', 'test', 'fixtures')

console.log('Capturing fixtures from the backend\n')

const child = spawn(
  process.execPath,
  [join(REPO_ROOT, 'scripts', 'py.mjs'), '-c', PYTHON_SOURCE, target],
  { cwd: REPO_ROOT, stdio: 'inherit' },
)

child.on('exit', (code) => {
  if (code === 0) console.log('\nDone. Review the diff before committing.')
  process.exit(code ?? 1)
})
