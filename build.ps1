# CamFilter Pro - Windows Executable Build Script

# PyInstaller is the most reliable method
# Run this after installing: pip install pyinstaller

# Build Command:
pyinstaller --onefile `
    --windowed `
    --name "CamFilterPro" `
    --icon=icon.ico `
    --add-data "assets;assets" `
    main.py

# Expected output: dist/CamFilterPro.exe (100-150 MB)
# Users don't need Python installed to run it
