# CamFilter Pro

A Windows desktop app that applies real-time filters to your webcam and sends the result to Zoom, Teams, Discord or any other app as a virtual camera.

![CamFilter Pro showing the cinematic preset on a test scene](screenshot.png)

## Features

- **Adjustments:** brightness, contrast, saturation, and local contrast enhancement (the "HDR" switch)
- **Color grades:** cinematic teal/orange, warm, cool, and black-and-white noir
- **Effects:** vignette and sharpening
- **Digital zoom:** up to 3x, with pan
- **Camera switching:** returns to the previous camera if the new one fails to open
- **Virtual camera output:** through OBS Virtual Camera

## Getting started

You need Windows and Python 3.12. To use **Broadcast**, also install [OBS Studio](https://obsproject.com/), which provides the virtual camera driver.

```powershell
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

To use it in a call, turn on **Broadcast**, then choose **OBS Virtual Camera** as the camera in your video app.

## How it works

| File | Role |
|------|------|
| `main.py` | [Flet](https://flet.dev/) interface; controls set attributes on the engine |
| `camera_engine.py` | Background thread that captures, filters and broadcasts each frame |
| `filters.py` | OpenCV and NumPy filters, each taking a frame and returning a frame |

Capture runs on its own thread, so slow frames never block the interface. The preview is downscaled to 640 px wide, while the virtual camera gets the full resolution.

## Tests

```powershell
pip install pytest
pytest
```

## Build an executable

```powershell
pip install pyinstaller
pyinstaller CamFilterPro.spec
```

This creates `dist\CamFilterPro.exe` (about 105 MB), which runs without Python installed.
