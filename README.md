# owts-stations

Station plugins for Open World Train Sim: the list, previews and station files, downloaded on demand in the game.

This repository holds the **stations content** for Open World Train Sim, kept
apart from the game repository:

- `index.json`: the list the game reads from one fixed URL
  (`https://raw.githubusercontent.com/hop272/owts-stations/main/index.json`).
- `stations/<id>/`: one folder per station plugin with `station.json`,
  `station.glb`, `preview.png` and `credits.txt`.
- `tiles/<id>/`: editable 500 m route tiles (manifest `tile.json`, optional `station/` plugin folder and authored layer files `buildings.glb`, `roads.glb`, `track_detail.glb`, `ground.glb`). The Stirling tile at `tiles/stirling/` (version 1.1.0, release `v1.3.0`, zip `stirling-tile-1.1.0.zip`) authors all five entries: the station model, OSM-footprint buildings and walls, roads and forecourt, track detail with platforms and buffer stops, and the tile ground. Generated signals, trees, bushes, grass and water stay in the game; see [`TILES.md`](TILES.md) and [`PUBLISHING.md`](PUBLISHING.md) section 7.
- `assets/`: shared CC0 station kit: textures, ready-made GLB parts
  (bench, lamp post, litter bin, planters, fence, railing, platform coping,
  canopy frame, name and number boards) and a starter Blender file. See
  [`assets/README.md`](assets/README.md) and [`assets/CREDITS.md`](assets/CREDITS.md).
- `previews/`: optional extra preview pictures (index entries may point at
  `stations/<id>/preview.png` or here).
- `schema/`: JSON Schema files for `station.json` and `index.json`.
- `tools/`: `validate_station.py` and `package_station.py` (Python 3 standard
  library only).
- `.github/workflows/validate.yml`: pull-request check that validates every
  station folder and `index.json`.

The game repository holds only the game: the loader, the Stations menu tab and
the download code. No station models are bundled with the game. The game never
depends on a second game repository, only on `index.json` and the zips it lists.

## What a station plugin is

A station plugin is a folder (or a zip of its files) with:

| File | Purpose |
| --- | --- |
| `station.json` | Manifest: id, name, author, version, licence, stations covered by name, game version needed, placement rule |
| `station.glb` | Binary glTF 2.0 model, origin at its ground contact point |
| `preview.png` | One PNG preview picture for the catalogue card |
| `credits.txt` | Where the model and textures came from (must not be empty) |

Station files are downloaded only on demand: when the player presses Install
in Options > Stations, or when a route loads that needs a station covered by a
plugin the player has switched on (that download runs in the background and
never blocks the route). Otherwise the game draws the normal station it draws
from the map.

Plugins are placed **by station name** using the station data the game builds
from the map. No coordinates are typed into `station.json`; the placement rule
names a platform and offsets from the platform edge and track direction. See
`schema/station.schema.json` and `STATION_PLUGINS.md` in the game repository.

## Model frame and placement

- Origin: ground contact point at platform top level, +Y up, +Z along the
  direction of travel, +X to the left of travel (right handed).
- `placement.platform`: platform index (`0`, `1`, ...) or `"longest"`.
- `placement.offset_m`: metres outward from the platform back edge along the
  platform side. Distance from the platform's carrier track centre =
  platform edge + platform width + `offset_m`.
- `placement.along_m`: shift along the platform, positive in the direction of
  travel from the platform midpoint.
- `placement.height_m`: height above the platform top.
- `placement.follow_track`: true (default) turns model +Z along the track and, with engine support, bends the model along the platform carrier track curve over its placed length so platform edges stay parallel to curved rails with a constant gap. Long model triangles are split along the track before the bend.
- `placement.rotation_deg`: extra turn clockwise seen from above (for example
  `180` to face a platform on the other side of the track).

The plugin model replaces the normal OSM station building(s) within 150 m of
each covered station. Platforms, safety lines, station name boards and
footbridges stay in both modes. If the plugin is switched off, missing or not
compatible with the running game version, the normal station is drawn.

## Adding a station plugin

1. Copy `stations/stirling-test/` to `stations/<your-id>/` and edit
   `station.json` (lower-case id, author, licence, version X.Y.Z, station
   names as on the map, placement rule), `station.glb`, `preview.png` and
   `credits.txt`.
2. Validate: `python3 tools/validate_station.py --all`.
3. Package: `python3 tools/package_station.py stations/<your-id> /tmp/out
   --zip-url-base https://github.com/hop272/owts-stations/releases/download/v1.0.0`
   (use your release tag) and paste the printed JSON entry into `index.json`.
4. Create a GitHub release with that tag and upload the zip printed by
   `package_station.py` (`<id>-<version>.zip`). Big files stay in releases, not
   in git history.
5. Open a pull request. The workflow validates the folder, `index.json`, and
   that a freshly built zip matches the `sha256` and `size` in `index.json`.

Only publish models for real places with a clear licence and credit the
sources in `credits.txt`. Do not upload models copied from other games or
sites without permission.

## Licence

The example station model in `stations/stirling-test/` is CC0-1.0. Each plugin
state its own licence in `station.json`; by contributing you agree to publish
it under that licence.
