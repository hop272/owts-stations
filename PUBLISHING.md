# Publishing owts-stations

Steps for the maintainer (Struan). Nothing here has been created on GitHub by
the station plugin job: this folder is ready to push.

## 1. Create the repository

1. On GitHub create a **public** repository `hop272/owts-stations` (no README,
   no licence file, no .gitignore).
2. Push the contents of `stations-repo/` from the game repository to the
   `main` branch of the new repository:

   ```sh
   cd /path/to/open-world-train-sim/stations-repo
   git init -b main
   git add .
   git commit -m "Station plugin index and example station"
   git remote add origin https://github.com/hop272/owts-stations.git
   git push -u origin main
   ```

3. The game's default index URL is already
   `https://raw.githubusercontent.com/hop272/owts-stations/main/index.json`.
   If the repository has a different owner or name, change `DEFAULT_INDEX_URL`
   in `godot/station_plugins/station_store.gd` (one line; players can also add
   another index URL in Options > Stations).

## 2. Release the example station zip

`index.json` already lists `stirling-test` 1.0.0 with the release URL
`https://github.com/hop272/owts-stations/releases/download/v1.0.0/stirling-test-1.0.0.zip`,
its sha256 and size. The zip is not in git: build it and upload it as a
release asset.

```sh
cd stations-repo
python3 tools/package_station.py stations/stirling-test /tmp/out \
  --zip-url-base https://github.com/hop272/owts-stations/releases/download/v1.0.0
```

Create the release `v1.0.0` on the new repository and upload
`/tmp/out/stirling-test-1.0.0.zip`. The printed `sha256` and `size` must match
the entry in `index.json` (the zip is built deterministically, so rebuilding
the folder gives the same hash).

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
