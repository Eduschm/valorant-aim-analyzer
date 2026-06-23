"""Tests for Detector (YOLO) — requires ultralytics/torch import, excluded from gate tests."""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..', '..'))

from unittest.mock import patch, MagicMock

import config


def test_detector_uses_fallback_when_model_missing(tmp_path, monkeypatch):
    """When MODEL_PATH doesn't exist, _fallback=True is set."""
    monkeypatch.setattr(config, "MODEL_PATH", str(tmp_path / "nonexistent.pt"))
    monkeypatch.setattr(config, "FALLBACK_MODEL", "yolov8n.pt")

    with patch("services.cv.src.detector.YOLO") as MockYOLO:
        MockYOLO.return_value = MagicMock()
        from importlib import reload
        import services.cv.src.detector as det_mod
        reload(det_mod)
        d = det_mod.Detector()
        assert d._fallback is True
