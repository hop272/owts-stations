# Editable tiles (owts-stations)

An editable tile is one 500 m chunk along a route, the same streaming tile unit the game already uses. When a route loads, the game looks in the tile index for tiles whose `world_position` is near that route, downloads only the needed tile zip, caches it in the user's data folder and draws its entries instead of the generated map layers for that 500 m chunk. Everywhere else, and for every layer a tile does not supply, the normal generated content from map data keeps working. No location special cases live in the engine.

The game repository holds the loader, format docs and schemas. This repository holds the tile content, index, schemas, tools and validation workflow.

## What is in a tile zip

A tile zip holds files at its top level (or inside one top-level folder):

| File | Purpose |
| --- | --- |
| `tile.json` | Manifest: id, name, author, version, licence, game version, world position, entries, station names, description |
| `preview.png` | One PNG preview picture (at most 4 MiB) |
| `credits.txt` | Where the content and textures came from (must not be empty) |
| `station/` | Optional station plugin folder (`station.json`, `station.glb`, `preview.png`, `credits.txt`) for a `station` entry |
| `*.glb` | Optional binary glTF 2.0 entry models for `buildings`, `roads`, `track_detail`, `ground` (each at most 64 MiB) |

Zip limits: 128 MiB compressed, 384 MiB unpacked, 512 files, safe relative paths only.

### tile.json

Required fields: `schema` (1), `id` (lower-case, 2 to 64 characters), `name`, `author`, `version` (`X.Y.Z`), `licence`, `game_version`, `world_position`, `entries`. Optional: `stations`, `description`, `preview`, `credits`.

`world_position` is the tile anchor in game metres: `x` east, `y` up, `z` south. The game assigns the tile to the 500 m streaming tile containing that point (nearest point on the route). Non-station entry GLB models are placed with their origin at `world_position`; a station entry keeps its platform placement from its own `station.json`, so no typed coordinates are used for station placement.

### entries

`entries` has at least one object, at most one per kind:

| `kind` | Field | Generated layers skipped in that 500 m tile |
| --- | --- | --- |
| `station` | `dir` (station plugin folder, e.g. `station`) | Loads the station plugin folder in the existing station plugin format and places it by station name and platform from map data. Station name boards stay. Normal OSM station buildings are skipped like a station plugin when the tile is installed before the route loads. |
| `buildings` | `file` (`.glb`) | Scenery buildings, walls/barriers and structures. |
| `roads` | `file` (`.glb`) | Road approaches, ramps, crossing decks and scenery roads. |
| `track_detail` | `file` (`.glb`) | Rails, sleepers, ballast, steelwork, buffer stops, platforms, safety lines, footbridges and subways. Station name boards stay. |
| `ground` | `file` (`.glb`) | Ground surface and ground shell. |

Every kind not listed in `entries` keeps the generated map content for that tile. A tile with only a `station` entry therefore replaces the station model and leaves the generated ground, roads, buildings and track around it.

The station folder inside a tile is exactly a station plugin: `station.json` with `id`, `name`, `author`, `version`, `licence`, `game_version`, `stations`, `placement` (`platform`, `offset_m`, optional `along_m`, `height_m`, `follow_track`, `rotation_deg`), `model`, `preview`, `credits`. See `schema/station.schema.json` and `STATION_PLUGINS.md` in the game repository.

## Index file

`tiles/index.json` is read from:

`https://raw.githubusercontent.com/hop272/owts-stations/main/tiles/index.json`

Each entry has `id`, `name`, `author`, `version`, `licence`, `game_version`, `stations` (optional), `description`, `world_position`, `zip`, `sha256`, `size` and optional `preview`. `zip` points at a GitHub release asset; the game checks its SHA-256 before unpacking. `preview` is served from this repository. The game caches the index reply, so an offline repeat route still uses the last index and installed tiles.

On a route load the game keeps only catalog tiles whose `world_position` is within 600 m of the route, maps each to its 500 m stream tile index, and downloads only tiles that are not installed for that version. Installed tiles stay under `<user data>/tiles/installed/<id>/`; downloaded zips, hash checked, stay under `<user data>/tiles/cache/downloads/`; the cached index is under `<user data>/tiles/cache/indexes/`. `OW_TILE_INDEX_URL` overrides the index URL for testing, `OW_TILES_OFF=1` switches tiles off for tests, and `OW_TILE_CACHE_MB` bounds the cached downloads (default 256 MB).

## Schemas

- `schema/tile.schema.json`: `tile.json` manifest.
- `schema/tiles_index.schema.json`: `tiles/index.json` index.
- `schema/station.schema.json` and `schema/index.schema.json`: station plugin format, unchanged.

The game repository keeps copies at `godot/tiles/tile.schema.json`, `godot/tiles/index.schema.json` and `godot/station_plugins/`.

## Tools

Python 3 standard library only, run from the repository root:

```sh
# Validate one tile folder or tile zip
python3 tools/validate_tile.py tiles/stirling

# Validate the tile index and every tile folder
python3 tools/validate_tile.py --all --index tiles/index.json --tiles-dir tiles

# Validate station plugins and index.json
python3 tools/validate_station.py --all --index index.json --stations-dir stations
```

Package a tile for release (deterministic zip, prints the `tiles/index.json` entry):

```sh
python3 tools/package_tile.py tiles/stirling /tmp/out \
  --zip-url-base https://github.com/hop272/owts-stations/releases/download/v1.2.0
```

The printed file is `stirling-tile-1.0.0.zip` (`<id>-tile-<version>.zip`). Upload it to the matching GitHub release and paste the printed JSON into `tiles/index.json`.

## Validate workflow

`.github/workflows/validate.yml` runs on pull requests and pushes to `main`:

1. Runs `validate_station.py --all --index index.json --stations-dir stations`: validates `index.json`, every station folder, then `tiles/index.json`, every tile folder, and rebuilds each tile zip deterministically to check its `sha256` and `size`.
2. Rebuilds the station packages deterministically and checks that each rebuilt zip matches the `sha256` and `size` in `index.json`.

A tile change is ready when that workflow passes and the release assets are uploaded. If a tile zip is not uploaded yet, keep the old release asset until the new one exists; never commit tile zips or big models to git history.

## Stirling tile (1.1.0)

The Stirling tile (`tiles/stirling/`, version 1.1.0) authors all five tile entries for the 500 m route tile at Stirling:

- `station`: the detailed Stirling station model (station plugin version 1.1.0, hanging canopy name signs removed, game name boards stay) placed by station name and platform.
- `buildings`: OSM-footprint buildings with roof shapes, window rows, doors, shopfronts and chimneys (the station model range is excluded), boundary walls, forecourt walls, stone piers and iron railings.
- `roads`: street surfaces, forecourt and parking surfaces, kerbs and visible markings.
- `track_detail`: mapped railway tracks with rails, sleepers and ballast, platform slabs, sides and copings, safety lines, buffer stops and platform furniture; the tile includes every track and platform it overrides.
- `ground`: terrain grid, platform tops, forecourt, footways and pavements.

Together the four layer entries clear the generated ground, buildings, roads and track detail (override mask 15). Signals, trees, bushes, grass tufts and water stay generated by the game. Details that could not be verified from map data or the free reference photos stay generated or are left out; the tile adds no invented parked cars, signs or lineside equipment. The station model and tile layers use OpenStreetMap data (ODbL), the CC0 OWTS Station Kit parts and textures, ambientCG CC0 textures and original procedural textures; see `tiles/stirling/credits.txt`.

Release `v1.3.0` holds `stirling-tile-1.1.0.zip`. Release `v1.2.0` holds `stirling-1.1.0.zip` (station plugin) and `stirling-tile-1.0.0.zip` (old station-only tile).
