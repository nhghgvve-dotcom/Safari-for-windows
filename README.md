# Safari for Windows — Browser Prototype

An independent Windows browser project with a Safari-inspired interface.

> **Important:** This is not Apple's Safari and is not affiliated with Apple. The current runnable GUI prototype uses **PyQt6-WebEngine (Chromium)**. It does not contain Apple's proprietary Safari application or Safari's WebKit browser engine.

## Current application

The Python prototype is in [`safari_windows.py`](safari_windows.py).

- Frameless window with macOS-style traffic-light controls
- Safari-inspired unified address/search field
- Google search fallback
- Back, forward, reload, and multiple tabs
- Page titles and favicons
- Favorites sidebar
- Custom Favorites start page
- Light/dark appearance toggle (initial appearance follows the Qt application palette)
- Download save dialog
- Ctrl+T, Ctrl+W, Ctrl+L, Ctrl+R, and F5 shortcuts

The Privacy Report area is an explanatory placeholder. It does not claim to provide Safari's proprietary tracking report or equivalent tracker protection.

## Run from source

Requires 64-bit Windows and Python 3.10 or newer.

```powershell
py -m pip install -r requirements.txt
py safari_windows.py
```

## Build a Windows executable with GitHub Actions

The workflow [Build Safari for Windows](.github/workflows/build-safari-windows.yml) runs on pushes affecting the application or can be started manually from the **Actions** tab using **Run workflow**.

When the workflow succeeds:

1. Open the repository's **Actions** tab.
2. Select the latest **Build Safari for Windows** run.
3. Download the `SafariForWindows-Windows` artifact.
4. Extract the ZIP and launch `SafariForWindows.exe`.

The first launch may take a little longer while Qt WebEngine initializes. The artifact is a portable build folder packaged as a ZIP, not an installer.

## Engine direction

This PyQt6 prototype is a practical GUI milestone, but Qt WebEngine is Chromium-based. It is **not** the WebKit/Safari-engine port originally explored in this repository. The separate upstream WebKit work remains in the WebKit preparation script and Windows build documentation. A future WebKit-backed browser would require a working, supported Windows WebKit embedding solution.

## Repository contents

- `safari_windows.py` — PyQt6 browser application
- `requirements.txt` — Python dependencies
- `.github/workflows/build-safari-windows.yml` — Windows executable build
- `scripts/prepare-webkit.ps1` — prepares an upstream WebKit checkout
- [Windows WebKit build guide](docs/BUILDING-WINDOWS.md)

## License

The repository's license applies only to original project code. PyQt6, Qt WebEngine, Chromium, and WebKit have their own licenses and notices. Do not copy Apple's proprietary Safari code or assets.
