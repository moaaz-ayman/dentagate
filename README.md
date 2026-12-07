# Dentagate

Dentagate is a **pre-diagnostic quality gate for intraoral photos**, with optional
MGI (gingivitis) grading. It rejects photos that are too blurry, badly lit,
badly framed, or that are not intraoral at all (portraits, ID photos, cartoons,
screenshots) before a grade is shown.

- **Gate only** needs `numpy`, `opencv-python-headless` and `pillow`.
- **Grading** additionally needs `torch` + `torchvision` (`pip install "dentagate[grader]"`).
- Ships with a calibrated YuNet face detector and a MobileNetV3-large MGI model.

> Research prototype. Not a medical device. Results are not a diagnosis.

## Install

Straight from GitHub or GitLab (same commit history, pick either host):

```bash
# gate only
pip install "git+https://github.com/moaaz-ayman/dentagate.git"
pip install "git+https://gitlab.com/dentagate/dentagate.git"

# gate + MGI grading (installs torch)
pip install "dentagate[grader] @ git+https://github.com/moaaz-ayman/dentagate.git"
pip install "dentagate[grader] @ git+https://gitlab.com/dentagate/dentagate.git"
```

Add `@v0.1.1` after `.git` to pin the release, e.g.
`pip install "git+https://github.com/moaaz-ayman/dentagate.git@v0.1.1"`.
`git` must be installed for `git+https` URLs.

From a source checkout:

```bash
pip install .                       # gate only
pip install ".[grader]"             # gate + MGI grading (installs torch)
```

Or install the prebuilt wheel:

```bash
pip install dist/dentagate-0.1.1-py3-none-any.whl
pip install "dist/dentagate-0.1.1-py3-none-any.whl[grader]"
```

Once published to PyPI the same commands are `pip install dentagate` and
`pip install "dentagate[grader]"`.

## Python API

```python
import dentagate

result = dentagate.check("photo.jpg")
print(result["accepted"])          # True / False
print(result["reasons"])           # e.g. ["blur", "lighting"]
print(result["message"])           # human-readable reason

if result["accepted"]:
    g = result["grade"]
    print(g["mgi"], g["label"], round(g["confidence"], 2))
    print(g["advice"])
```

Gate only (no torch required):

```python
ok, reasons, feats = dentagate.gate("photo.jpg")
```

`check()` also accepts raw bytes (e.g. an HTTP upload) or a BGR `numpy` array:

```python
result = dentagate.check_bytes(raw_bytes)
```

### Advice table

```python
import dentagate

dentagate.advice_for(2)   # {"mgi": 2, "label": "Mild (whole unit)", "advice": "...", ...}
dentagate.all_advice()    # all five grades + note
```

## CLI

```bash
dentagate check photo.jpg
dentagate check photos/*.jpg --json
dentagate gate photo.jpg            # exit code 0 = accepted, 1 = rejected
dentagate advice
dentagate selftest                  # check bundled assets
dentagate widget --out ./public     # copy dentagate.js
```

Example output:

```
photo.jpg:
ACCEPTED
  MGI 2 · Mild (whole unit)  (confidence 0.71)
  Inflammation along most of the gum line. Brush for two minutes twice a day ...
  General guidance for a research prototype, not a diagnosis.
```

## HTTP API

`POST /api/check` accepts either `multipart/form-data` with a `file` field or raw
image bytes, and returns:

```json
{
  "accepted": true,
  "reasons": [],
  "message": "",
  "features": {"sharp": 210.4, "bright": 118.2, "clip": 0.01, "offset": 0.05, "...": 0},
  "thresholds": {"sharp_min": 40.0, "dark_min": 60.0, "clip_max": 0.08, "offset_max": 0.12},
  "grade": {
    "mgi": 2,
    "label": "Mild (whole unit)",
    "advice": "Inflammation along most of the gum line. ...",
    "advice_note": "General guidance for a research prototype, not a diagnosis.",
    "confidence": 0.71,
    "probs": [0.02, 0.11, 0.71, 0.14, 0.02]
  }
}
```

Rejected photos return `accepted: false`, one or more `reasons`
(`no_teeth`, `blur`, `lighting`, `alignment`), a `message`, and `grade: null`.

`GET /api/advice` returns all five grades and their advice.

Minimal server:

```python
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
import dentagate

app = FastAPI()

@app.post("/api/check")
async def api_check(request: Request):
    raw = await request.body()
    try:
        return JSONResponse(dentagate.check_bytes(raw))
    except ValueError:
        return JSONResponse({"error": "could not read the image"}, status_code=400)
```

## Embed on any website

Serve `dentagate.js` (or use the gate host's `/widget.js`) and mount it:

```html
<script src="https://YOUR-GATE-HOST/widget.js"></script>
<div id="dentagate"></div>
<script>
  Dentagate.mount("#dentagate", {
    apiBase: "https://YOUR-GATE-HOST",
    // Provide a Firebase ID token for the gate API:
    getToken: async () => await firebase.auth().currentUser.getIdToken()
  });
</script>
```

No token plumbing? Use iframe mode — the gate host's `/embed` page handles
sign-in and the check inside the frame:

```html
<script src="https://YOUR-GATE-HOST/widget.js"></script>
<div id="dentagate"></div>
<script>
  Dentagate.embed("#dentagate", { src: "https://YOUR-GATE-HOST/embed", height: 720 });
</script>
```

Both modes render the same verdict card: accepted/rejected, reason chips, MGI
grade with per-class confidence bars, and the grade-specific advice.

## Use only the gate (no MGI grading)

If your project already has its own model or pipeline, install the gate without
the grader extra and stop at `gate()`:

```python
import dentagate

def my_pipeline(image):                     # path, bytes, or BGR ndarray
    ok, reasons, feats = dentagate.gate(image)
    if not ok:
        return {
            "ok": False,
            "reasons": reasons,
            "message": " ".join(dentagate.REASON_TEXT.get(r, r) for r in reasons),
        }
    return {"ok": True, "result": my_main_code(image)}   # your main code
```

`gate()` never imports torch and takes a few milliseconds.

FastAPI example — gate first, then pass the same bytes to your own model:

```python
from fastapi import FastAPI, UploadFile
from fastapi.responses import JSONResponse
import dentagate

app = FastAPI()

@app.post("/analyze")
async def analyze(file: UploadFile):
    raw = await file.read()
    ok, reasons, _ = dentagate.gate(raw)
    if not ok:
        return JSONResponse({"accepted": False, "reasons": reasons}, status_code=422)
    return {"accepted": True, "result": my_main_code(raw)}
```

### Gate-only HTTP endpoint

The bundled server exposes `POST /api/gate` with the same auth as `/api/check`
(Bearer token or browser session cookie). It returns only the verdict and
never runs the grader:

```json
{"accepted": true, "reasons": [], "message": "", "features": {"sharp": 210.4, "...": 0}}
```

### JavaScript

```js
const verdict = await Dentagate.gate(file, { apiBase: "https://YOUR-GATE-HOST" });
if (verdict.accepted) {
  const fd = new FormData();
  fd.append("file", file);
  await fetch("/my-model", { method: "POST", body: fd });
}
```

Or let the widget forward accepted files automatically:

```js
Dentagate.mount("#dentagate", {
  apiBase: "https://YOUR-GATE-HOST",
  onAccepted: async (file, verdict) => {
    const fd = new FormData();
    fd.append("file", file);
    await fetch("/my-model", { method: "POST", body: fd });
  }
});
```

## What the gate measures

| Feature | Meaning | Typical rejection |
| --- | --- | --- |
| `sharp` | Laplacian variance | blurry |
| `bright`, `clip` | mean brightness, blown-out share | too dark / glare |
| `offset` | oral-region centroid distance from centre | badly framed |
| `tissue_ratio`, `teeth_ratio` | gum/teeth colour coverage | no mouth in frame |
| `colorfulness`, `cyan_ratio` | cartoon/screenshot cues | cartoons, screenshots |
| `face` | largest frontal face / image width | portraits, ID photos |

Thresholds live in `src/dentagate/assets/thresholds.json` and can be overridden:

```python
thr = dentagate.load_thresholds("my_thresholds.json")
ok, reasons, feats = dentagate.gate("photo.jpg", thr)
```

## Limits

- The gate checks **image quality**, not disease. It does not confirm that a
  photo shows gingivitis.
- Rotation and extreme perspective are not detected directly.
- The MGI model was trained on research data; it is biased toward the middle
  grades and is not a clinical diagnosis.
- Uploads are centre-cropped to a square; 1024–1600 px long edge works best.
- 10 MB per photo is the recommended server limit.

## Package layout

```
src/dentagate/
  __init__.py        public API
  core.py            features, gate, check
  grader.py          optional MobileNetV3 MGI model
  advice.py          MGI labels and guidance
  cli.py             dentagate command
  assets/            thresholds.json, YuNet ONNX, grader.pt
  widget/dentagate.js  embeddable widget
```

## License

MIT. The bundled face detector is OpenCV Zoo's YuNet
(`face_detection_yunet_2023mar.onnx`).
