# Tube in true depth

Fly freely around the whole London Underground and the Elizabeth line in 3D, at its real positions and platform depths.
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
- `world.js`: builds the scene (sky, ground, river, tunnels, stations) and its shaders
- `city.js`: draws the city above ground from `surface/s1.js` to `s8.js`, one file per section of the map, and main-line tracks from `surface/rails.js`
- `detail.js`: street-level detail near the camera (roofs, roads, trees, street furniture, cars) from `detail/*.js`, loaded and thrown away as you fly
- `fly.js`: flying, aiming, labels, maps, settings
- `data.js`: generated data; do not edit by hand
- `tools/elizabeth.py`: works out the Elizabeth line's tracks, stations and estimated depths
- `tools/build_data.py`: regenerates `data.js` and cross-checks platform levels
- `tools/terrain.py`: repairs the ground grid: false pits, holes in the land, level sites
- `tools/fetch_overture.py`, `tools/surface.py`: download and build the city; landmarks are refined in `tools/sections/`
- `tools/rails.py`: main-line tracks for the whole map, laid on the station models' decks and the Thames railway bridges (run it after changing a station's `join`)
- `tools/detail.py`: packs the street-level detail into `detail/` (run it after `tools/surface.py`, whose blocks the roofs sit on)
- `tests/smoke.js`: browser test, run with `node tests/smoke.js` (needs Playwright and Chromium)

## Rebuild the data
```bash
git clone --depth 1 https://github.com/martincantcode/london3d
```
```bash
git clone --depth 1 https://github.com/vwillcox/tube-time-machine
```
```bash
python3 tools/fetch_overture.py overture
```
```bash
python3 tools/elizabeth.py overture london3d/data elizabeth.json
```
```bash
python3 tools/build_data.py london3d/data tube-time-machine/data/network.json data.js elizabeth.json
```
Then rebuild the city (one command per section, 1 to 8):
```bash
python3 tools/surface.py 4 overture
python3 tools/rails.py overture
```
Then the street-level detail (`roofs` once per section, 1 to 8, and `pack` last):
```bash
mkdir -p work && python3 tools/detail.py streets overture work
```
```bash
for n in 1 2 3 4 5 6 7 8; do python3 tools/detail.py roofs $n overture work; done
```
```bash
python3 tools/detail.py pack work
```
Needs Python 3.8+ with numpy, pyarrow, shapely 2.1+, pyproj and pillow.

## What is measured and what is not
- **Measured:** routes (OpenStreetMap), platform levels (TfL FOI-0493-2223), ground (OS Terrain 50, 100 m grid).
- **Interpolated:** tunnel level between platforms.
- **Pinned to the ground:** open-air and shallow stations, which can sit a few metres off TfL's figure.
- **City:** real building outlines from Overture Maps, true to scale while the ground follows the height stretch. Where no height is recorded it is estimated, and small neighbours are merged into blocks. Colours and windows are invented, and some landmarks and bridge details are drawn by hand.
- **Street level:** roads, crossings, walls, fences, hedges, trees and street furniture stand where OpenStreetMap has them. House roofs sit on real house outlines, but their shape, chimneys and dormers are guessed. Sports pitches are mapped, simplified to rectangles. Parked cars, traffic, people, back gardens, rooftop plant and the street lamps that nobody has mapped are placed by rule.
- **Drawn:** linings and lights. Distant tunnels are thickened so they stay visible.
- **Viaducts:** where the source lets open-air track dip into a valley or a river, it is held up at 1 in 40 or less and drawn on brick arches; those heights are estimates.
- **Elizabeth line:** track positions are mapped, but depths are published estimates (sources in `tools/elizabeth.py`), joined by straight slopes to each tunnel mouth.
- **Missing:** DLR, Overground and trams.

See [ATTRIBUTION.md](ATTRIBUTION.md) before publishing or reusing.
