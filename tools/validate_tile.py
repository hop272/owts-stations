#!/usr/bin/env python3
"""Validate Open World Train Sim editable tiles and tiles/index.json.

Mirrors the game's tile loader (godot/tiles/tile_plugin.gd and tile_store.gd)
so a pull request check catches problems before a player sees them. Standard
library only.

Usage:
  validate_tile.py <tile folder or tile zip> [...]
  validate_tile.py --index tiles/index.json [--tiles-dir tiles]
  validate_tile.py --all [--index tiles/index.json] [--tiles-dir tiles]

Exit code 0 when everything is valid, 1 with plain-word errors otherwise.
"""
import hashlib
import json
import os
import re
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_station  # noqa: E402

SCHEMA_VERSION = 1
MODEL_MAX = 64 * 1024 * 1024
PREVIEW_MAX = 4 * 1024 * 1024
ZIP_MAX = 128 * 1024 * 1024
ZIP_MAX_TOTAL = 384 * 1024 * 1024
ZIP_MAX_FILES = 512
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
ALLOWED_FIELDS = {"schema", "id", "name", "author", "version", "licence", "game_version",
                  "world_position", "entries", "stations", "description", "preview", "credits"}
ALLOWED_KINDS = {"station", "buildings", "roads", "track_detail", "ground"}
GLB_KINDS = {"buildings", "roads", "track_detail", "ground"}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_intlike(v):
    return validate_station._is_intlike(v)


def _plain_name(d, key, default, errors, suffix):
    if key not in d:
        return default
    v = d[key]
    if not isinstance(v, str):
        errors.append("%s: must be a file name string" % key)
        return ""
    if v == "" or "/" in v or "\\" in v or ".." in v:
        errors.append("%s: must be a plain file name inside the tile folder (got '%s')" % (key, v))
        return ""
    if not v.lower().endswith(suffix):
        errors.append("%s: must end with %s" % (key, suffix))
        return ""
    return v


def _safe_folder(d, key, errors):
    if key not in d:
        errors.append("%s: missing (folder holding the station plugin)" % key)
        return ""
    v = d[key]
    if not isinstance(v, str):
        errors.append("%s: must be a folder name string" % key)
        return ""
    s = v.strip()
    if s == "" or s.startswith("/") or "\\" in s or ".." in s:
        errors.append("%s: must be a safe relative folder inside the tile (got '%s')" % (key, s))
        return ""
    return s.rstrip("/")


def validate_manifest(data):
    errors = []
    if not isinstance(data, dict):
        return ["tile.json: the top level must be a JSON object"]
    d = data
    for k in d:
        if k not in ALLOWED_FIELDS:
            errors.append("tile.json: unknown field '%s'" % k)
    if "schema" not in d:
        errors.append("schema: missing (must be %d)" % SCHEMA_VERSION)
    elif not _is_intlike(d["schema"]) or int(d["schema"]) != SCHEMA_VERSION:
        errors.append("schema: must be %d" % SCHEMA_VERSION)
    for key in ("id", "name", "author", "version", "licence", "game_version"):
        if key not in d:
            errors.append("%s: missing" % key)
        elif not isinstance(d[key], str) or d[key].strip() == "":
            errors.append("%s: must not be empty" % key)
    if isinstance(d.get("id"), str) and d["id"].strip() and not ID_RE.match(d["id"].strip()):
        errors.append("id: '%s' must be a lower-case id (a-z, 0-9, '.', '_', '-'; 2 to 64 characters)" % d["id"])
    if isinstance(d.get("version"), str) and d["version"].strip() and not SEMVER_RE.match(d["version"].strip()):
        errors.append("version: '%s' must be X.Y.Z (for example 1.0.0)" % d["version"])
    if isinstance(d.get("game_version"), str) and d["game_version"].strip():
        ok, msg = validate_station.check_version_requirement(d["game_version"], "1.0.0")
        if msg.startswith("game_version"):
            errors.append("game_version: %s" % msg)
    if "description" in d and not isinstance(d["description"], str):
        errors.append("description: must be a string")
    if "stations" in d:
        if not isinstance(d["stations"], list):
            errors.append("stations: must be a list of station names")
        else:
            for i, s in enumerate(d["stations"]):
                if not isinstance(s, str) or s.strip() == "":
                    errors.append("stations[%d]: must be a non-empty station name" % i)
    if "world_position" not in d:
        errors.append("world_position: missing (x, y, z in game metres)")
    elif not isinstance(d["world_position"], dict):
        errors.append("world_position: must be an object with x, y and z")
    else:
        wp = d["world_position"]
        for k in wp:
            if k not in ("x", "y", "z"):
                errors.append("world_position.%s: unknown field" % k)
        for axis in ("x", "y", "z"):
            if axis not in wp:
                errors.append("world_position.%s: missing" % axis)
            elif not _is_num(wp[axis]):
                errors.append("world_position.%s: must be a number" % axis)
    if "entries" not in d:
        errors.append("entries: missing (at least one of station, buildings, roads, track_detail, ground)")
    elif not isinstance(d["entries"], list):
        errors.append("entries: must be a list")
    else:
        if len(d["entries"]) == 0:
            errors.append("entries: must list at least one entry")
        seen = set()
        for i, e in enumerate(d["entries"]):
            p = "entries[%d]" % i
            if not isinstance(e, dict):
                errors.append("%s: must be an object" % p)
                continue
            for k in e:
                if k not in ("kind", "file", "dir"):
                    errors.append("%s: unknown field '%s'" % (p, k))
            kind = e.get("kind")
            if not isinstance(kind, str) or kind.strip() == "":
                errors.append("%s.kind: missing" % p)
                kind = ""
            else:
                kind = kind.strip()
                if kind not in ALLOWED_KINDS:
                    errors.append("%s.kind: '%s' is not one of station, buildings, roads, track_detail, ground" % (p, kind))
            if kind in ALLOWED_KINDS:
                if kind in seen:
                    errors.append("%s.kind: duplicate entry for '%s' (one entry per kind)" % (p, kind))
                seen.add(kind)
                if kind == "station":
                    if "file" in e:
                        errors.append("%s.file: a station entry uses 'dir' (a station plugin folder), not 'file'" % p)
                    _safe_folder(e, "dir", errors)
                else:
                    if "dir" in e:
                        errors.append("%s.dir: only a station entry uses 'dir'; this entry needs 'file'" % p)
                    _plain_name(e, "file", "", errors, ".glb")
    _plain_name(d, "preview", "preview.png", errors, ".png")
    _plain_name(d, "credits", "credits.txt", errors, ".txt")
    return errors


def _check_glb(label, data, errors):
    if data is None:
        errors.append("%s: file missing in the tile folder" % label)
    elif len(data) == 0:
        errors.append("%s: file is empty (0 bytes)" % label)
    elif len(data) > MODEL_MAX:
        errors.append("%s: file is too large (%d bytes; limit %d)" % (label, len(data), MODEL_MAX))
    else:
        msg = validate_station._check_glb(data[:12])
        if msg:
            errors.append("%s: %s" % (label, msg))


def _read_tree(folder):
    files = {}
    for root, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(names):
            if name.startswith("."):
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, folder).replace(os.sep, "/")
            with open(full, "rb") as f:
                files[rel] = f.read()
    return files


def _validate_files(d, files):
    errors = []
    preview = d.get("preview", "preview.png")
    credits_name = d.get("credits", "credits.txt")
    pv = files.get(preview)
    if pv is None:
        errors.append("%s: file missing in the tile folder" % preview)
    elif len(pv) == 0:
        errors.append("%s: file is empty (0 bytes)" % preview)
    elif len(pv) > PREVIEW_MAX:
        errors.append("%s: file is too large (%d bytes; limit %d)" % (preview, len(pv), PREVIEW_MAX))
    elif pv[:8] != b"\x89PNG\r\n\x1a\n":
        errors.append("%s: not a PNG picture" % preview)
    cr = files.get(credits_name)
    if cr is None:
        errors.append("%s: file missing in the tile folder" % credits_name)
    elif cr.decode("utf-8", errors="replace").strip() == "":
        errors.append("%s: file is empty; say where the tile content and textures came from" % credits_name)
    for i, e in enumerate(d.get("entries", [])):
        kind = e.get("kind")
        if kind == "station":
            sub = str(e.get("dir", "")).strip("/")
            prefix = sub + "/"
            sfiles = {k[len(prefix):]: v for k, v in files.items() if k.startswith(prefix)}
            if "station.json" not in sfiles:
                errors.append("station (%s): station.json: missing" % sub)
                continue
            try:
                sd = json.loads(sfiles["station.json"].decode("utf-8"))
            except (UnicodeDecodeError, json.JSONDecodeError) as ex:
                errors.append("station (%s): station.json: not valid JSON (%s)" % (sub, ex))
                continue
            serrs = validate_station.validate_manifest(sd)
            if serrs:
                errors.extend("station (%s): %s" % (sub, x) for x in serrs)
                continue
            names = {"model": sd.get("model", "station.glb"), "preview": sd.get("preview", "preview.png"),
                     "credits": sd.get("credits", "credits.txt")}
            sizes = {k: len(sfiles[name]) if name in sfiles else None for k, name in names.items()}
            heads = {k: (sfiles[names[k]][:64] if names[k] in sfiles else b"") for k in names}
            ct = sfiles.get(names["credits"])
            ctext = None if ct is None else ct.decode("utf-8", errors="replace")
            ferrs = validate_station._check_files(names, sizes, heads, ctext)
            errors.extend("station (%s): %s" % (sub, x) for x in ferrs)
        elif kind in GLB_KINDS:
            name = str(e.get("file", ""))
            _check_glb(name, files.get(name), errors)
    return errors


def validate_folder(folder):
    """Validate a tile folder. Returns (errors, manifest dict or {})."""
    path = os.path.join(folder, "tile.json")
    if not os.path.isfile(path):
        return ["tile.json: missing in %s" % folder], {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        return ["tile.json: not valid JSON at line %d: %s" % (e.lineno, e.msg)], {}
    except OSError as e:
        return ["tile.json: cannot read: %s" % e], {}
    errors = validate_manifest(data)
    if errors:
        return errors, {}
    errors = _validate_files(data, _read_tree(folder))
    return errors, ({} if errors else data)


def validate_zip(zip_path):
    """Validate a tile zip without unpacking it to disk. Returns (errors, manifest)."""
    if not os.path.isfile(zip_path):
        return ["%s: zip file is missing" % zip_path], {}
    if os.path.getsize(zip_path) > ZIP_MAX:
        return ["%s: zip is too large (%d bytes; limit %d)" % (os.path.basename(zip_path), os.path.getsize(zip_path), ZIP_MAX)], {}
    try:
        z = zipfile.ZipFile(zip_path, "r")
    except (zipfile.BadZipFile, OSError) as e:
        return ["%s: not a valid zip file (%s)" % (os.path.basename(zip_path), e)], {}
    with z:
        infos = [i for i in z.infolist() if not i.filename.endswith("/")]
        if len(infos) > ZIP_MAX_FILES:
            return ["%s: too many files in the zip (%d; limit %d)" % (os.path.basename(zip_path), len(infos), ZIP_MAX_FILES)], {}
        for i in infos:
            if not validate_station._entry_safe(i.filename):
                return ["%s: unsafe path in zip: %s" % (os.path.basename(zip_path), i.filename)], {}
        prefix = ""
        if not any(i.filename == "tile.json" for i in infos):
            tops = [i.filename.split("/")[0] + "/" for i in infos if i.filename.count("/") == 1 and i.filename.endswith("/tile.json")]
            if len(tops) != 1:
                return ["%s: tile.json missing at the zip top level" % os.path.basename(zip_path)], {}
            prefix = tops[0]
        files = {}
        total = 0
        for i in infos:
            if prefix and not i.filename.startswith(prefix):
                continue
            rel = i.filename[len(prefix):]
            if not rel:
                continue
            data = z.read(i)
            total += len(data)
            if total > ZIP_MAX_TOTAL:
                return ["%s: unpacked zip is too large (limit %d bytes)" % (os.path.basename(zip_path), ZIP_MAX_TOTAL)], {}
            files[rel] = data
        if "tile.json" not in files:
            return ["%s: tile.json missing at the zip top level" % os.path.basename(zip_path)], {}
        try:
            data = json.loads(files["tile.json"].decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            return ["tile.json: not valid JSON (%s)" % e], {}
        errors = validate_manifest(data)
        if errors:
            return errors, {}
        errors = _validate_files(data, files)
        return errors, ({} if errors else data)


def validate_index(index_path, tiles_dir=None):
    errors = []
    if not os.path.isfile(index_path):
        return ["%s: missing" % index_path]
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            d = json.load(f)
    except json.JSONDecodeError as e:
        return ["%s: not valid JSON at line %d: %s" % (index_path, e.lineno, e.msg)]
    if not isinstance(d, dict):
        return ["%s: the top level must be a JSON object" % index_path]
    for k in d:
        if k not in ("schema", "name", "updated", "description", "tiles"):
            errors.append("%s: unknown field '%s'" % (index_path, k))
    if not _is_intlike(d.get("schema")) or int(d.get("schema", 0)) != 1:
        errors.append("schema: must be 1")
    if not isinstance(d.get("tiles"), list):
        errors.append("tiles: must be a list")
        return errors
    seen = set()
    for i, e in enumerate(d["tiles"]):
        p = "tiles[%d]" % i
        if not isinstance(e, dict):
            errors.append("%s: must be an object" % p)
            continue
        allowed = {"id", "name", "author", "version", "licence", "game_version", "stations",
                   "description", "world_position", "zip", "sha256", "size", "preview"}
        for k in e:
            if k not in allowed:
                errors.append("%s: unknown field '%s'" % (p, k))
        for key in ("id", "name", "author", "version", "licence", "game_version", "zip", "sha256"):
            if key not in e:
                errors.append("%s.%s: missing" % (p, key))
            elif not isinstance(e[key], str) or e[key].strip() == "":
                errors.append("%s.%s: must not be empty" % (p, key))
        tid = e.get("id") if isinstance(e.get("id"), str) else ""
        if tid and not ID_RE.match(tid):
            errors.append("%s.id: '%s' is not a lower-case id" % (p, tid))
        if tid:
            if tid in seen:
                errors.append("%s.id: duplicate id '%s'" % (p, tid))
            seen.add(tid)
        ver = e.get("version") if isinstance(e.get("version"), str) else ""
        if ver and not SEMVER_RE.match(ver):
            errors.append("%s.version: '%s' must be X.Y.Z" % (p, ver))
        gv = e.get("game_version") if isinstance(e.get("game_version"), str) else ""
        if gv:
            ok, msg = validate_station.check_version_requirement(gv, "1.0.0")
            if msg.startswith("game_version"):
                errors.append("%s.game_version: bad requirement '%s'" % (p, gv))
        sha = e.get("sha256") if isinstance(e.get("sha256"), str) else ""
        if sha and not re.match(r"^[0-9a-fA-F]{64}$", sha):
            errors.append("%s.sha256: must be 64 hex characters" % p)
        if "stations" in e:
            st = e["stations"]
            if not isinstance(st, list) or any(not isinstance(s, str) or s.strip() == "" for s in st):
                errors.append("%s.stations: must be a list of non-empty station names" % p)
        if "size" in e and (not _is_intlike(e["size"]) or int(e["size"]) < 0):
            errors.append("%s.size: must be a byte count (0 or more)" % p)
        if "preview" in e and not isinstance(e["preview"], str):
            errors.append("%s.preview: must be a URL or path string" % p)
        if "description" in e and not isinstance(e["description"], str):
            errors.append("%s.description: must be a string" % p)
        wp = e.get("world_position")
        if not isinstance(wp, dict):
            errors.append("%s.world_position: must be an object with x, y and z" % p)
        else:
            for axis in ("x", "y", "z"):
                if axis not in wp or not _is_num(wp[axis]):
                    errors.append("%s.world_position.%s: must be a number" % (p, axis))
        if tiles_dir and tid and not any(str(x).startswith("%s." % p) for x in errors):
            folder = os.path.join(tiles_dir, tid)
            ferrs, manifest = validate_folder(folder)
            if ferrs:
                errors.extend("%s (folder %s): %s" % (p, tid, x) for x in ferrs)
            else:
                if manifest.get("id") != tid:
                    errors.append("%s.id: folder %s has id '%s'" % (p, tid, manifest.get("id")))
                if manifest.get("version") != ver:
                    errors.append("%s.version: folder %s has version '%s', index says '%s'" % (p, tid, manifest.get("version"), ver))
                zrel = e.get("zip", "")
                if isinstance(zrel, str) and not zrel.startswith("http") and zrel.startswith("tiles/"):
                    zpath = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(index_path))), zrel)
                    if os.path.isfile(zpath):
                        h = hashlib.sha256(open(zpath, "rb").read()).hexdigest()
                        if h.lower() != sha.lower():
                            errors.append("%s.sha256: local zip %s has sha256 %s" % (p, zrel, h))
                        if "size" in e and os.path.getsize(zpath) != int(e["size"]):
                            errors.append("%s.size: local zip %s is %d bytes" % (p, zrel, os.path.getsize(zpath)))
                        zerrs, _ = validate_zip(zpath)
                        errors.extend("%s (zip %s): %s" % (p, zrel, x) for x in zerrs)
    return errors


def main(argv):
    args = argv[1:]
    if not args:
        print(__doc__)
        return 2
    index_path = "tiles/index.json"
    tiles_dir = "tiles"
    mode = "folders"
    paths = []
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--all":
            mode = "all"
            i += 1
        elif a == "--index":
            index_path = args[i + 1]
            mode = "index"
            i += 2
        elif a == "--tiles-dir":
            tiles_dir = args[i + 1]
            i += 2
        else:
            paths.append(a)
            i += 1
    ok = True
    if mode == "all" or mode == "index":
        errs = validate_index(index_path, tiles_dir if mode == "all" else None)
        if errs:
            ok = False
            print("index %s: FAIL" % index_path)
            for e in errs:
                print("  " + e)
        else:
            print("OK index %s" % index_path)
    if mode == "all":
        if os.path.isdir(tiles_dir):
            for name in sorted(os.listdir(tiles_dir)):
                p = os.path.join(tiles_dir, name)
                if os.path.isdir(p) and os.path.isfile(os.path.join(p, "tile.json")):
                    paths.append(p)
    for p in paths:
        if os.path.isdir(p):
            errs, m = validate_folder(p)
        else:
            errs, m = validate_zip(p)
        if errs:
            ok = False
            print("tile %s: FAIL" % p)
            for e in errs:
                print("  " + e)
        else:
            print("OK tile %s %s %s" % (m.get("id"), m.get("version"), p))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
