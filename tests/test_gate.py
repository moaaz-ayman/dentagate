"""Structural tests for the dentagate package (no network, no torch required)."""
from __future__ import annotations

import numpy as np

import dentagate


def test_thresholds_are_calibrated():
    thr = dentagate.load_thresholds()
    assert thr["sharp_min"] > 0
    assert 0 < thr["dark_min"] < 255
    assert thr["offset_max"] > 0


def test_features_keys():
    img = np.full((512, 512, 3), 140, dtype=np.uint8)
    f = dentagate.features(img)
    for key in ("sharp", "bright", "clip", "offset", "tissue_ratio", "teeth_ratio",
                "cyan_ratio", "colorfulness", "face"):
        assert key in f
        assert isinstance(f[key], float)


def test_uniform_grey_is_rejected():
    img = np.full((512, 512, 3), 128, dtype=np.uint8)
    ok, reasons, _ = dentagate.gate(img)
    assert not ok
    assert "no_teeth" in reasons


def test_dark_image_is_rejected():
    img = np.full((512, 512, 3), 8, dtype=np.uint8)
    ok, reasons, _ = dentagate.gate(img)
    assert not ok
    assert "lighting" in reasons or "no_teeth" in reasons


def test_check_contract_rejected():
    img = np.full((400, 600, 3), 30, dtype=np.uint8)
    res = dentagate.check(img, grade=False)
    assert set(res) == {"accepted", "reasons", "message", "features", "thresholds", "grade"}
    assert res["accepted"] is False
    assert res["grade"] is None
    assert isinstance(res["message"], str) and res["message"]


def test_check_accepts_bytes_and_path(tmp_path):
    import cv2

    img = np.full((512, 512, 3), 120, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    p = tmp_path / "photo.jpg"
    p.write_bytes(buf.tobytes())

    from_path = dentagate.check(str(p), grade=False)
    from_bytes = dentagate.check_bytes(buf.tobytes(), grade=False)
    assert from_path["accepted"] == from_bytes["accepted"]


def test_advice_table():
    assert len(dentagate.GRADE_ADVICE) == 5
    assert len(dentagate.GRADE_LABELS) == 5
    a = dentagate.advice_for(9)  # clamped
    assert a["mgi"] == 4
    payload = dentagate.all_advice()
    assert len(payload["advice"]) == 5
    assert payload["note"] == dentagate.ADVICE_NOTE


def test_center_square():
    img = np.zeros((100, 300, 3), dtype=np.uint8)
    out = dentagate.center_square(img, 64)
    assert out.shape == (64, 64, 3)


def test_cli_gate_and_check(tmp_path, capsys):
    """Regression: ``dentagate gate`` used to crash on missing args.thresholds."""
    import cv2
    from pathlib import Path

    from dentagate.cli import main

    img = np.full((512, 512, 3), 128, dtype=np.uint8)
    ok, buf = cv2.imencode(".jpg", img)
    assert ok
    p = tmp_path / "grey.jpg"
    p.write_bytes(buf.tobytes())

    assert main(["gate", str(p)]) == 1
    assert "REJECTED" in capsys.readouterr().out

    assert main(["gate", str(p), "--json"]) == 1
    assert '"accepted": false' in capsys.readouterr().out

    thr_path = Path(dentagate.__file__).parent / "assets" / "thresholds.json"
    assert main(["gate", str(p), "--thresholds", str(thr_path), "-v"]) == 1
    out = capsys.readouterr().out
    assert "features:" in out

    assert main(["check", str(p), "--no-grade"]) == 1
    assert main(["selftest"]) == 0
