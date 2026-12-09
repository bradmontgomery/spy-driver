# spy-driver

A simple Spy Hunter style driving game built with pygame.

## Setup

Requires [uv](https://docs.astral.sh/uv/). Python 3.13 is pinned in `.python-version`.

```bash
uv sync
```

## Run

```bash
uv run spy-driver
```

Controls: arrow keys to drive, space to shoot, R to restart, M to mute.

- Avoid or destory the red, blue vehicles and black walls.
- Pickup up green blocks for more life.

## Releases

Publishing a GitHub release runs `.github/workflows/release.yml`, which uses
PyInstaller to build a standalone Windows `.exe` and a macOS `.dmg` (Apple
Silicon) and attaches both to the release. The builds are unsigned, so Windows
SmartScreen and macOS Gatekeeper will warn on first launch (on macOS,
right-click the app and choose Open).

To build locally: `uv run pyinstaller --windowed --name "Spy Driver" --paths src --add-data "src/spy_driver/assets:spy_driver/assets" src/spy_driver/__main__.py`
