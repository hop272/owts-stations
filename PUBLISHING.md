# Publishing owts-stations

How the content is published. The public repository
`https://github.com/hop272/owts-stations` is the source of truth: it holds the
station plugins (`stations/<id>/`, `index.json`), the editable tiles
(`tiles/<id>/`, `tiles/index.json`), the schemas (`schema/`), the tools
(`tools/`) and the validate workflow. There is no `stations-repo/` in the game
repository; the game repository holds only the loader, format docs and schema
copies. Do not push content from the game repository.

Current releases:

- `v1.0.0`: `stirling-test-1.0.0.zip` (example station plugin)
- `v1.1.0`: `stirling-1.0.0.zip` (first detailed Stirling station plugin)
- `v1.2.0`: `stirling-1.1.0.zip` (hanging canopy name signs removed) and
  `stirling-tile-1.0.0.zip` (Stirling editable tile)

## 1. Updating the repository

Work in `https://github.com/hop272/owts-stations`. `main` is protected: push a
branch and open a pull request; the workflow validates every station and tile
and checks that rebuilt station and tile zips match the indexes. Keep `schema/` in sync with
the game repository copies `godot/station_plugins/*.schema.json`,
`godot/station_plugins/index.schema.json` and `godot/tiles/*.schema.json`.

The game's default index URLs are:

- stations: `https://raw.githubusercontent.com/hop272/owts-stations/main/index.json`
- tiles: `https://raw.githubusercontent.com/hop272/owts-stations/main/tiles/index.json`

If the repository has a different owner or name, change `DEFAULT_INDEX_URL` in
`godot/station_plugins/station_store.gd` and `godot/tiles/tile_store.gd`
(one line each; players can also add another station index URL in Options >
Stations).

## 2. Release a station plugin zip

`index.json` lists each station plugin with its release URL, `sha256` and
`size`, for example `stirling` 1.1.0 at
`https://github.com/hop272/owts-stations/releases/download/v1.2.0/stirling-1.1.0.zip`.
Zips are not in git: build them and upload them as release assets.

```sh
cd owts-stations
python3 tools/package_station.py stations/stirling /tmp/out \
  --zip-url-base https://github.com/hop272/owts-stations/releases/download/v1.2.0
```

Release `v1.0.0` holds `stirling-test-1.0.0.zip` (8532 bytes, sha256
`cf15b7d79edc169abce7505797184fed97c7833b25ccc135bad73f966f70e4cc`).
Release `v1.1.0` holds `stirling-1.0.0.zip` (2611255 bytes, sha256
`d91111ac5408a3be6e672892ae3b22494e2c78dae81de5ea7dde13688d6c6800`).
Release `v1.2.0` holds `stirling-1.1.0.zip` (2611272 bytes, sha256
`20543440719d760321d3bb8332116805fd9a43a2846a5882a9f121ad54a523ee`).

For a new station or version, create the matching release tag and upload the
zip printed by the command. The printed `sha256` and `size` must match the
entry in `index.json` (the zip is built deterministically, so rebuilding the
folder gives the same hash). A new `version` makes the game show an Update
button for players who already have the plugin.

## 3. Release an editable tile zip

Tiles are documented in `TILES.md`. `tiles/index.json` lists each tile with its
`world_position`, release URL, `sha256` and `size`. Build a tile zip:

```sh
python3 tools/package_tile.py tiles/stirling /tmp/out \
  --zip-url-base https://github.com/hop272/owts-stations/releases/download/v1.2.0
```

Release `v1.2.0` holds `stirling-tile-1.0.0.zip` (4467536 bytes, sha256
`850c58f69db60ea5c3be5a250aa715154d7c56b1cd39e099f7ed5da78372a7c5`). Paste the
printed JSON entry into `tiles/index.json`, upload the zip to the release, and
run `python3 tools/validate_tile.py --all` before pushing the branch. Bump the
tile version (`1.0.0` -> `1.0.1` for fixes, `1.1.0` for new content) when the
tile changes so installed copies update.

## 4. Adding or updating a station plugin

1. Put the plugin folder in `stations/<id>/` and run
   `python3 tools/validate_station.py --all`.
2. Run `package_station.py` with the new release tag (`v1.1.0`, `v1.2.0`, ...)
   and paste its JSON into `index.json`. A new `version` makes the game show an
   Update button for players who already have the plugin.
3. Create the release and upload the zip asset. Never commit zips, big models
   or big previews to git history.
4. Push a branch and open a pull request (`main` is protected). The workflow
   validates the folders, both indexes and the rebuilt zip hashes.

Station index URLs can also be added by players in Options > Stations > Add
URL and are stored in `<user data>/stations/state.json`. `file://` URLs and
plain folder paths work for offline testing.

## 5. What the game checks on the player's machine

- `index.json` / `tiles/index.json` schema, entry fields and game version
  (`>=0.6.0`).
- Zip hash (SHA-256) before unpacking; a wrong hash is refused and the file
  deleted.
- Station files: `station.json` fields and the files in the zip (GLB magic and
  version 2, PNG signature, non-empty credits, plain file names, safe zip
  paths, size caps).
- Tile files: `tile.json` fields, one entry per kind, safe relative station
  folder, GLB magic and version 2 for entry models, PNG preview, non-empty
  credits, safe zip paths and size caps. The station folder inside a tile uses
  the same station plugin checks.
- Installed files go to `<user data>/stations/plugins/<id>/` and
  `<user data>/tiles/installed/<id>/`. Index replies, downloads and previews
  are cached under `<user data>/stations/cache/` and
  `<user data>/tiles/cache/`. Tiles are downloaded only for the route that
  needs them, and reuse the installed copy on repeat routes. The `stations`
  folder is kept within 256 MB (`OW_STATION_CACHE_MB`); cached tile downloads
  are bounded by `OW_TILE_CACHE_MB` (default 256 MB) and installed tiles are
  kept for reuse.

## 6. User data location on Linux

`$LINUX_TRAINSIM_OPENWORLD_DIR/stations/` and
`$LINUX_TRAINSIM_OPENWORLD_DIR/tiles/` when that variable is set, otherwise
`$XDG_DATA_HOME/linux-trainsim/openworld/stations/` and `.../tiles/`
(`~/.local/share/...`). Players can drop a plugin or tile folder there by hand;
the game reads it too.
