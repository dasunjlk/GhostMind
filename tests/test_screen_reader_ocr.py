"""Tests for OCR 2x Lanczos upscale preprocessing (Issue #64)."""
from __future__ import annotations

from PIL import Image

from core.screen_reader import _preprocess_for_ocr, _upscale_for_ocr


def test_upscale_for_ocr_doubles_normal_image():
    img = Image.new("RGB", (800, 600), color=(255, 255, 255))
    out = _upscale_for_ocr(img)
    assert out.size == (1600, 1200)


def test_upscale_for_ocr_skips_large_monitors():
    img = Image.new("RGB", (5120, 1440), color=(255, 255, 255))
    out = _upscale_for_ocr(img)
    assert out.size == (5120, 1440)


def test_preprocess_for_ocr_preserves_upscaled_dimensions():
    img = Image.new("RGB", (400, 300), color=(240, 240, 240))
    out = _preprocess_for_ocr(img)
    assert out.size == (800, 600)
