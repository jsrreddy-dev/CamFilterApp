# Building CamFilter Pro for Windows

## Option 1: Flet Build (Recommended)

Flet has native packaging support. Run:

```powershell
flet build windows
```

This creates a standalone `.exe` in the `build/windows` folder.

### Customization (Optional)

Create a `pyproject.toml` file in your project root:

```toml
[tool.flet]
name = "CamFilter Pro"
description = "Professional Webcam Enhancement Suite"
version = "1.0.0"
```

## Option 2: PyInstaller (If Flet Build Fails)

1. Install PyInstaller:

```powershell
pip install pyinstaller
```

2. Build:

```powershell
pyinstaller --onefile --windowed --name "CamFilterPro" main.py
```

The `.exe` will be in `dist/CamFilterPro.exe`.

## Important Notes

- **First Time**: Building may take 5-10 minutes
- **Size**: Expect 80-150 MB (includes Python runtime + OpenCV)
- **Virtual Camera**: Users must install OBS Studio separately for broadcast feature
- **Testing**: Test the `.exe` before sharing - run it on a clean PC without Python

## Distribution

Share just the `.exe` file. Users don't need Python installed!
