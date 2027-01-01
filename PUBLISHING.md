# Publishing owts-stations

How the content is published. The public repository
`https://github.com/hop272/owts-stations` is live: `main` holds the contents
of `stations-repo/` (plus `schema/` copies) and release `v1.0.0` holds
`stirling-test-1.0.0.zip`.

## 1. Updating the repository

Push changes from `stations-repo/` in the game repository to the `main`
branch of `https://github.com/hop272/owts-stations`, and keep `schema/` in
sync with `godot/station_plugins/*.schema.json`. The game's default index URL
is `https://raw.githubusercontent.com/hop272/owts-stations/main/index.json`.
If the repository has a different owner or name, change `DEFAULT_INDEX_URL`
in `godot/station_plugins/station_store.gd` (one line; players can also add
another index URL in Options > Stations).

## 2. Release the example station zip

`index.json` lists `stirling-test` 1.0.0 with the release URL
`https://github.com/hop272/owts-stations/releases/download/v1.0.0/stirling-test-1.0.0.zip`,
its sha256 and size. The zip is not in git: build it and upload it as a
release asset.

```sh
cd stations-repo
python3 tools/package_station.py stations/stirling-test /tmp/out \
  --zip-url-base https://github.com/hop272/owts-stations/releases/download/v1.0.0
```

Release `v1.0.0` already holds `/tmp/out/stirling-test-1.0.0.zip` (8532 bytes,
sha256 `cf15b7d79edc169abce7505797184fed97c7833b25ccc135bad73f966f70e4cc`).
For a new station or version, create the matching release tag and upload the
zip printed by the command. The printed `sha256` and `size` must match the
entry in `index.json` (the zip is built deterministically, so rebuilding the
folder gives the same hash).

## 3. Adding or updating a station plugin

1. Put the plugin folder in `stations/<id>/` and run
   `python3 tools/validate_station.py --all`.
2. Run `package_station.py` with the new release tag (`v1.1.0`, `v1.2.0`, ...)
   and paste its JSON into `index.json`. A new `version` makes the game show an
   Update button for players who already have the plugin.
3. Create the release and upload the zip asset. Never commit zips, big models
   or big previews to git history.
4. Push to `main` (or open a pull request; `.github/workflows/validate.yml`
   runs the validator and checks the example zip hash).

The index can also live under a different branch or folder; the URL is the only
thing the game needs. Extra index URLs can be typed by players in
Options > Stations > Add URL and are stored in their user data folder
(`<user data>/stations/state.json`). `file://` URLs and plain folder paths work
for offline testing.

## 4. What the game checks on the player's machine

- `index.json` schema, entry fields and game version (`>=0.6.0`).
- Zip hash (SHA-256) before unpacking; a wrong hash is refused and the file
  deleted.
- `station.json` fields and the files in the zip (GLB magic/version, PNG
  signature, non-empty credits, plain file names, safe zip paths, size caps).
- Installed files go to `<user data>/stations/plugins/<id>/`. Index replies,
  downloads and previews are cached under `<user data>/stations/cache/`. The
  whole `stations` folder is kept within 256 MB (`OW_STATION_CACHE_MB`): old
  downloads and previews are dropped first, then installed plugins that are
  switched off; switched-on plugins are never evicted.

## 5. User data location on Linux

`$LINUX_TRAINSIM_OPENWORLD_DIR/stations/` when that variable is set, otherwise
`$XDG_DATA_HOME/linux-trainsim/openworld/stations/` (`~/.local/share/...`).
Players can drop a plugin folder or zip there by hand; the game reads it too.

## 6. Using the shared station kit in a plugin

The shared kit is in this repository at `assets/` (see `assets/README.md`):
CC0 textures, low-poly GLB parts and a starter Blender file. The game still
downloads **one zip per plugin**, and a plugin still has one model file
(`station.glb`). The kit is not a separate download and there is no shared
runtime path. Each plugin must carry the kit files it uses in its own zip.

To use the kit in a station plugin:

1. Copy the parts and textures the station needs from `assets/` into your own
   plugin working folder, for example `stations/<id>/kit/` in your checkout.
   Keep only what the station uses so the plugin zip stays small.
2. Build your station model from those copies. Open
   `assets/starter/station_kit_starter.blend` (parts and materials already
   linked), or import/append the needed GLBs from `assets/parts/`. Keep the
   `assets/textures/` folder next to the starter file if you use the `.blend`
   so its relative texture paths resolve.
3. Export one `station.glb` for the plugin with the textures embedded
   (glTF Binary, images embedded). The GLBs in `assets/parts/` already embed
   their textures, so importing them into your station scene keeps them
   self-contained.
4. Put the four plugin files at the top level of the plugin folder:
   `station.json`, `station.glb`, `preview.png`, `credits.txt`. The game reads
   only these files (one model, at most 64 MiB); zips are limited to 128 files
   and 256 MiB unpacked. Extra working folders such as `kit/` are not needed
   in the published zip, because everything used by the model is already in
   `station.glb`.
5. Credit the kit and the texture sources in `credits.txt`. Add a short block
   such as:

   ```text
   Station parts and textures: OWTS Station Kit
   (https://github.com/hop272/owts-stations/tree/main/assets), CC0-1.0.
   Kit textures from ambientCG (CC0-1.0): Bricks085, Rock051, Bricks112B,
   RoofingTiles013A, Concrete034, PaintedMetal012, PavingStones128, Planks040
   (https://ambientcg.com). Glass, name board and number board textures are
   original CC0 work from the kit. See assets/CREDITS.md for per-file sources.
   ```

   Change the list to the texture sets your plugin actually uses. Replace the
   placeholder name board text and platform number before publishing.

Do not change `index.json` or the plugin format to publish the kit. The kit
files stay in `assets/` in this repository and are copied into each plugin
that uses them.

## 7. Publishing a full editable tile (example: Stirling 1.1.0)

A full tile authors the route area, not only a station. `tiles/stirling/` is the worked example. Its `tile.json` has five entries: `station` (folder in the station plugin format) and four GLB layer files `buildings.glb`, `roads.glb`, `track_detail.glb` and `ground.glb`. Each layer file carries its own embedded textures, so the tile zip stays a single download and the game needs no shared asset path.

Layer rules:

1. `ground` replaces generated ground and ground shells; include the terrain and every surface that must sit on it (platform tops, forecourt, pavements).
2. `buildings` replaces generated scenery buildings, walls, barriers and structures; include real building footprints, boundary walls, railings and piers.
3. `roads` replaces generated roads, ramps, decks and scenery roads; include only real road, forecourt and parking surfaces with kerbs and markings you can verify.
4. `track_detail` replaces generated rails, ballast, sleepers, steel, buffers, platforms, safety lines, footbridges and subways for the whole tile. Include **every** track and platform in the tile area, not only the main line, or they disappear.
5. Leave verifiable gaps out and let the game draw its generated signals, trees, bushes, grass and water. Do not add parked cars, signs or equipment that map data and free reference photos do not show.

Publishing steps:

1. Validate: `python3 tools/validate_tile.py --all` and `python3 tools/validate_station.py --all`.
2. Package: `python3 tools/package_tile.py tiles/stirling /tmp/out --zip-url-base https://github.com/hop272/owts-stations/releases/download/<tag> --preview-base https://raw.githubusercontent.com/hop272/owts-stations/<branch>/tiles` and copy the printed entry into `tiles/index.json` (version, description, zip, sha256, size, preview).
3. Upload `<id>-tile-<version>.zip` to a GitHub release with that tag. Never commit tile zips or GLB models to git history.
4. If the branch is not yet on `main`, point the release and index preview URL at the branch during proof, then merge and re-cut the release from `main` and restore the `main` preview URL.
5. Prove in the game with a fresh user folder, the real online index URL, download, install, all five entries drawn and override mask 15 reported. Delete proof frames and temporary files afterwards; the game repository must hold no tile content.

