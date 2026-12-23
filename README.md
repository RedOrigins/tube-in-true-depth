# Tube in true depth

Fly freely around the whole London Underground in 3D, at its real positions and platform depths.
Runs entirely in the browser: no server, build step or API keys.

![Flying above central London](docs/above.png)
![Flying below central London](docs/below.png)

## Run it
Open `index.html`, or serve the folder with any static host (GitHub Pages works as it is).
three.js and the fonts load from public CDNs, so the first visit needs a connection.

## Controls
| | |
|---|---|
| Click, then mouse | Look around (Esc frees the mouse) |
| W A S D or arrows | Move, always level |
| Space / Shift | Up / down |
| Double-tap W | Sprint |
| Scroll | Flying speed |
| Click a station | Glide to it |
| Click a tunnel | Highlight its line; click open space to clear |
| M / H | Map / hide everything but the view |

On a touchscreen: use the pad to move, drag to look, tap a station or tunnel.

## Files
- `index.html`, `style.css`: page and interface
- `world.js`: builds the scene (sky, ground, river, tunnels, stations, landmarks) and its shaders
- `fly.js`: flying, aiming, labels, maps, settings
- `data.js`: generated data; do not edit by hand
- `tools/build_data.py`: regenerates `data.js` and cross-checks platform levels
- `tests/smoke.js`: browser test, run with `node tests/smoke.js` (needs Playwright and Chromium)

## Rebuild the data
```bash
git clone --depth 1 https://github.com/martincantcode/london3d
```
```bash
git clone --depth 1 https://github.com/vwillcox/tube-time-machine
```
```bash
python3 tools/build_data.py london3d/data tube-time-machine/data/network.json data.js
```
Needs Python 3.8+ and numpy.

## What is measured and what is not
- **Measured:** routes (OpenStreetMap), platform levels (TfL FOI-0493-2223), ground (OS Terrain 50, 100 m grid).
- **Interpolated:** tunnel level between platforms.
- **Pinned to the ground:** open-air and shallow stations, which can sit a few metres off TfL's figure.
- **Drawn:** linings, lights and landmarks. Distant tunnels are thickened so they stay visible.
- **Missing:** Elizabeth line, DLR, Overground and trams.

See [ATTRIBUTION.md](ATTRIBUTION.md) before publishing or reusing.
