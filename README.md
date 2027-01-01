# owts-stations

Station plugins and editable tiles for Open World Train Sim: the indexes, previews and content files, downloaded on demand in the game.

This repository holds the **stations content** for Open World Train Sim, kept
apart from the game repository:

- `index.json`: the station plugin list the game reads from one fixed URL
  (`https://raw.githubusercontent.com/hop272/owts-stations/main/index.json`).
- `stations/<id>/`: one folder per station plugin with `station.json`,
  `station.glb`, `preview.png` and `credits.txt`.
- `tiles/index.json` and `tiles/<id>/`: editable 500 m route tiles. Each tile
  folder holds `tile.json`, `preview.png`, `credits.txt` and optional entry
  files (`station/` in the station plugin format, or `buildings.glb`,
  `roads.glb`, `track_detail.glb`, `ground.glb`). The game reads the tile list
  from `https://raw.githubusercontent.com/hop272/owts-stations/main/tiles/index.json`.
  See `TILES.md` for the full format.
- `schema/`: JSON Schema files for `station.json`, `index.json`, `tile.json`
  and `tiles/index.json`.
- `tools/`: `validate_station.py`, `package_station.py`, `validate_tile.py`,
  `package_tile.py` and `check_zips.py` (Python 3 standard library only).
- `.github/workflows/validate.yml`: pull-request check that validates every
  station folder, every tile folder, both indexes and the rebuilt zip hashes.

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
- `placement.follow_track`: true (default) turns model +Z along the track.
- `placement.rotation_deg`: extra turn clockwise seen from above (for example
  `180` to face a platform on the other side of the track).

The plugin model replaces the normal OSM station building(s) within 150 m of
each covered station. Platforms, safety lines, station name boards and
footbridges stay in both modes. If the plugin is switched off, missing or not
compatible with the running game version, the normal station is drawn.

## Editable tiles

A tile is one 500 m chunk along the route, downloaded on demand like a station
plugin when a route needs it and cached in the user's data folder. A tile's
`tile.json` lists entries for `station`, `buildings`, `roads`, `track_detail`
and `ground`; the game draws those entries instead of the generated map layers
for that chunk, and keeps generated content for layers without an entry. A
station entry is a normal station plugin folder inside the tile, so the station
plugin format keeps working unchanged. See `TILES.md` for the zip layout, the
index, schemas, tools and release workflow.

The Stirling tile in `tiles/stirling/` (version 1.0.0) holds the Stirling
station model (station plugin version 1.1.0, canopy name signs removed) and
uses generated content for the other layers.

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
