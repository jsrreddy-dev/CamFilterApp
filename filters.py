"""Real-time image filters. Every function takes and returns a BGR uint8 frame."""
from functools import lru_cache

import cv2
import numpy as np

# Cinematic grade: lift blue / cut red in shadows (teal), the reverse in highlights (orange).
_RAMP = np.arange(256)
_TINT = 20 - 40 * _RAMP / 255
_BLUE_LUT = np.clip(_RAMP + _TINT, 0, 255).astype(np.uint8)
_RED_LUT = np.clip(_RAMP - _TINT, 0, 255).astype(np.uint8)


def apply_brightness_contrast(frame, brightness=1.0, contrast=1.0):
    if brightness == 1.0 and contrast == 1.0:
        return frame
    # addWeighted clamps negatives to 0; convertScaleAbs would mirror them into grey.
    return cv2.addWeighted(frame, contrast, frame, 0, (brightness - 1.0) * 100)


def apply_hdr(frame):
    """Boost local contrast with CLAHE on the lightness channel (cv2.detailEnhance is too slow for video)."""
    l, a, b = cv2.split(cv2.cvtColor(frame, cv2.COLOR_BGR2LAB))
    l = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8)).apply(l)
    return cv2.cvtColor(cv2.merge((l, a, b)), cv2.COLOR_LAB2BGR)


def apply_saturation(frame, saturation=1.0):
    if saturation == 1.0:
        return frame
    h, s, v = cv2.split(cv2.cvtColor(frame, cv2.COLOR_BGR2HSV))
    s = cv2.convertScaleAbs(s, alpha=saturation)
    return cv2.cvtColor(cv2.merge((h, s, v)), cv2.COLOR_HSV2BGR)


def apply_sharpness(frame, intensity=0.0):
    """Unsharp mask: add back the difference between the frame and its blur."""
    if intensity <= 0.0:
        return frame
    blurred = cv2.GaussianBlur(frame, (0, 0), 1.0 + intensity)
    return cv2.addWeighted(frame, 1.0 + intensity, blurred, -intensity, 0)


@lru_cache(maxsize=4)
def _vignette_mask(rows, cols, intensity):
    kernel = cv2.getGaussianKernel(rows, rows / 2.5) @ cv2.getGaussianKernel(cols, cols / 2.5).T
    mask = 1.0 - intensity + intensity * kernel / kernel.max()
    return cv2.merge([(mask * 255).astype(np.uint8)] * 3)


def apply_vignette(frame, intensity=0.0):
    if intensity <= 0.0:
        return frame
    rows, cols = frame.shape[:2]
    return cv2.multiply(frame, _vignette_mask(rows, cols, intensity), scale=1 / 255)


def apply_color_preset(frame, preset="none"):
    if preset == "cinematic":
        b, g, r = cv2.split(frame)
        return apply_saturation(cv2.merge((cv2.LUT(b, _BLUE_LUT), g, cv2.LUT(r, _RED_LUT))), 0.9)
    if preset == "warm":
        b, g, r = cv2.split(frame)
        return cv2.merge((cv2.subtract(b, 20), cv2.add(g, 10), cv2.add(r, 30)))
    if preset == "cool":
        b, g, r = cv2.split(frame)
        return cv2.merge((cv2.add(b, 30), g, cv2.subtract(r, 10)))
    if preset == "bw_noir":
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        gray = cv2.addWeighted(gray, 1.2, gray, 0, -10)
        return cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR)
    return frame


def apply_zoom(frame, zoom_level=1.0, pan_x=0.0, pan_y=0.0):
    """Crop and upscale. Pan runs from -1.0 (left/top) to 1.0 (right/bottom)."""
    if zoom_level <= 1.0:
        return frame
    h, w = frame.shape[:2]
    new_w, new_h = int(w / zoom_level), int(h / zoom_level)
    x = int((w - new_w) * (pan_x + 1) / 2)
    y = int((h - new_h) * (pan_y + 1) / 2)
    zoomed = cv2.resize(frame[y:y + new_h, x:x + new_w], (w, h), interpolation=cv2.INTER_LANCZOS4)
    # Light unsharp mask to recover detail lost in the upscale
    return cv2.addWeighted(zoomed, 1.5, cv2.GaussianBlur(zoomed, (0, 0), 2.0), -0.5, 0)
