"""Optional MGI grader (MobileNetV3 + torch).

Torch/torchvision are optional extras::

    pip install "dentagate[grader]"

Without them the gate still works; :func:`grade_probs` returns ``None`` and
:func:`dentagate.check` omits the ``grade`` block.
"""
from __future__ import annotations

import threading
from pathlib import Path

import numpy as np

_MODEL = None
_SIZE = 160
_TRIED = False
_LOCK = threading.Lock()

NUM_GRADES = 5
_MEAN = [0.485, 0.456, 0.406]
_STD = [0.229, 0.224, 0.225]

_HERE = Path(__file__).resolve().parent
DEFAULT_CHECKPOINT = _HERE / "assets" / "grader.pt"


def torch_available() -> bool:
    try:
        import torch  # noqa: F401
        import torchvision  # noqa: F401
        return True
    except Exception:
        return False


def _build_model(arch: str, pretrained: bool = False):
    from torch import nn
    from torchvision import models

    if arch == "mobilenet_v3_small":
        m = models.mobilenet_v3_small(weights=None)
    elif arch == "mobilenet_v3_large":
        m = models.mobilenet_v3_large(weights=None)
    else:
        raise ValueError(f"unsupported architecture: {arch}")
    m.classifier[-1] = nn.Linear(m.classifier[-1].in_features, NUM_GRADES)
    return m


def load(checkpoint: str | Path | None = None, *, size: int | None = None):
    """Load the grader once. Returns the model, or ``None`` when unavailable."""
    global _MODEL, _SIZE, _TRIED
    with _LOCK:
        if _MODEL is not None:
            return _MODEL
        if _TRIED and checkpoint is None:
            return None
        _TRIED = True
        ckpt_path = Path(checkpoint) if checkpoint else DEFAULT_CHECKPOINT
        if not ckpt_path.exists() or not torch_available():
            return None
        import torch

        try:
            try:
                ck = torch.load(ckpt_path, map_location="cpu", weights_only=False)
            except TypeError:  # older torch without weights_only
                ck = torch.load(ckpt_path, map_location="cpu")
            model = _build_model(ck["arch"], pretrained=False)
            model.load_state_dict(ck["state_dict"])
            model.eval()
            _MODEL = model
            _SIZE = int(size or ck.get("img_size", 160))
        except Exception:
            _MODEL = None
            raise
        return _MODEL


def predict_probs(model, x_uint8):
    """``x_uint8``: N x 3 x H x W uint8 tensor -> softmax probabilities."""
    import torch

    mean = torch.tensor(_MEAN).view(1, 3, 1, 1) * 255.0
    std = torch.tensor(_STD).view(1, 3, 1, 1) * 255.0
    with torch.no_grad():
        x = (x_uint8.float() - mean) / std
        return torch.softmax(model(x), dim=1).numpy()


def grade_probs(bgr512: np.ndarray, checkpoint: str | Path | None = None) -> np.ndarray | None:
    """Predict 5 MGI class probabilities for a 512x512 BGR image."""
    model = load(checkpoint)
    if model is None:
        return None
    import cv2
    import torch
    from PIL import Image

    rgb = cv2.cvtColor(bgr512, cv2.COLOR_BGR2RGB)
    im = Image.fromarray(rgb).resize((_SIZE, _SIZE), Image.BICUBIC)
    x = torch.from_numpy(np.asarray(im, dtype=np.uint8).copy()).permute(2, 0, 1).unsqueeze(0)
    return predict_probs(model, x)[0]


def grade(bgr512: np.ndarray, checkpoint: str | Path | None = None):
    """Return ``(mgi, confidence, probs)`` or ``None`` when the grader is unavailable."""
    probs = grade_probs(bgr512, checkpoint)
    if probs is None:
        return None
    k = int(np.argmax(probs))
    return k, float(probs[k]), [float(x) for x in probs]
