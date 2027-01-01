#!/usr/bin/env python3
"""Validate Open World Train Sim station plugins and index.json.

The same rules as the game's loader (godot/station_plugins/station_plugin.gd
and station_store.gd) so a pull request check catches problems before a player
sees them. Standard library only, no extra packages needed.

Usage:
  validate_station.py <station folder or plugin zip> [...]
  validate_station.py --index index.json [--stations-dir stations]
  validate_station.py --all [--index index.json] [--stations-dir stations]

Exit code 0 when everything is valid, 1 with plain-word errors otherwise.
"""
import hashlib
import json
import os
import re
import sys
import zipfile

SCHEMA_VERSION = 1
MODEL_MAX = 64 * 1024 * 1024
PREVIEW_MAX = 4 * 1024 * 1024
ZIP_MAX = 64 * 1024 * 1024
ZIP_MAX_TOTAL = 256 * 1024 * 1024
ZIP_MAX_FILES = 128
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,63}$")
SEMVER_RE = re.compile(r"^[0-9]+\.[0-9]+\.[0-9]+$")
REQ_TOKEN_RE = re.compile(r"^([<>=]{1,2})?([0-9]+\.[0-9]+\.[0-9]+)$")
ALLOWED_FIELDS = {"schema", "id", "name", "author", "version", "licence", "game_version", "stations", "placement", "model", "preview", "credits", "description"}
ALLOWED_PLACEMENT = {"platform", "along_m", "offset_m", "height_m", "follow_track", "rotation_deg", "edge_offset_m"}
RANGES = {"offset_m": (-20.0, 200.0), "along_m": (-1000.0, 1000.0), "height_m": (-50.0, 100.0), "rotation_deg": (-360.0, 360.0)}


def _is_num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _is_intlike(v):
    return _is_num(v) and float(v) == int(float(v))


def _plain_name(d, key, default, errors, suffix):
    if key not in d:
        return default
    v = d[key]
    if not isinstance(v, str):
        errors.append("%s: must be a file name string" % key)
        return ""
    if v == "" or "/" in v or "\\" in v or ".." in v:
        errors.append("%s: must be a plain file name inside the plugin folder (got '%s')" % (key, v))
        return ""
    if not v.lower().endswith(suffix):
        errors.append("%s: must end with %s" % (key, suffix))
        return ""
    return v


def check_version_requirement(req, game):
    if not SEMVER_RE.match(game):
        return False, "game version '%s' is not X.Y.Z" % game
    if not isinstance(req, str) or req.strip() == "":
        return False, "game_version is empty"
    g = tuple(int(x) for x in game.split("."))
    for tok in req.replace(",", " ").split():
        m = REQ_TOKEN_RE.match(tok)
        if not m:
            return False, "game_version '%s' has a bad version '%s' (use e.g. >=0.6.0)" % (req, tok)
        op = m.group(1) or "="
        pv = tuple(int(x) for x in m.group(2).split("."))
        ok = {">=": g >= pv, "<=": g <= pv, ">": g > pv, "<": g < pv, "=": g == pv, "==": g == pv}[op]
        if not ok:
            return False, "needs game version %s" % req
    return True, ""


def validate_manifest(data):
    errors = []
    if not isinstance(data, dict):
        return ["station.json: the top level must be a JSON object"]
    d = data
    for k in d:
        if k not in ALLOWED_FIELDS:
            errors.append("station.json: unknown field '%s'" % k)
    if "schema" not in d:
        errors.append("schema: missing (must be %d)" % SCHEMA_VERSION)
    elif not _is_intlike(d["schema"]) or int(d["schema"]) != SCHEMA_VERSION:
        errors.append("schema: must be %d" % SCHEMA_VERSION)
    for key in ("id", "name", "author", "version", "licence", "game_version"):
        if key not in d:
            errors.append("%s: missing" % key)
        elif not isinstance(d[key], str) or d[key].strip() == "":
            errors.append("%s: must not be empty" % key)
    if isinstance(d.get("id"), str) and d["id"].strip() and not ID_RE.match(d["id"]):
        errors.append("id: '%s' must be a lower-case id (a-z, 0-9, '.', '_', '-'; 2 to 64 characters)" % d["id"])
    if isinstance(d.get("version"), str) and d["version"].strip() and not SEMVER_RE.match(d["version"].strip()):
        errors.append("version: '%s' must be X.Y.Z (for example 1.0.0)" % d["version"])
    if isinstance(d.get("game_version"), str) and d["game_version"].strip():
        ok, msg = check_version_requirement(d["game_version"], "1.0.0")
        if msg.startswith("game_version"):
            errors.append("game_version: %s" % msg)
    if "stations" not in d:
        errors.append("stations: missing (list the station names it covers)")
    elif not isinstance(d["stations"], list):
        errors.append("stations: must be a list of station names")
    else:
        if len(d["stations"]) == 0:
            errors.append("stations: must list at least one station name")
        for i, s in enumerate(d["stations"]):
            if not isinstance(s, str) or s.strip() == "":
                errors.append("stations[%d]: must be a non-empty station name" % i)
    if "description" in d and not isinstance(d["description"], str):
        errors.append("description: must be a string")
    if "placement" not in d:
        errors.append("placement: missing (platform, offset_m, rotation follows the track)")
    elif not isinstance(d["placement"], dict):
        errors.append("placement: must be an object")
    else:
        pl = d["placement"]
        for k in pl:
            if k not in ALLOWED_PLACEMENT:
                errors.append("placement.%s: unknown field" % k)
        if "platform" not in pl:
            errors.append('placement.platform: missing (platform index 0.., or "longest")')
        elif isinstance(pl["platform"], str):
            if pl["platform"] != "longest":
                errors.append('placement.platform: must be a platform index (0, 1, ...) or "longest"')
        elif _is_intlike(pl["platform"]):
            if int(pl["platform"]) < 0:
                errors.append("placement.platform: must be 0 or more")
        else:
            errors.append('placement.platform: must be a platform index (0, 1, ...) or "longest"')
        for key, (lo, hi) in RANGES.items():
            if key not in pl:
                continue
            if not _is_num(pl[key]):
                errors.append("placement.%s: must be a number" % key)
            elif not (lo <= float(pl[key]) <= hi):
                errors.append("placement.%s: must be between %s and %s" % (key, lo, hi))
        if "follow_track" in pl and not isinstance(pl["follow_track"], bool):
            errors.append("placement.follow_track: must be true or false")
        if "offset_m" not in pl:
            errors.append("placement.offset_m: missing (metres out from the platform back edge)")
    _plain_name(d, "model", "station.glb", errors, ".glb")
    _plain_name(d, "preview", "preview.png", errors, ".png")
    _plain_name(d, "credits", "credits.txt", errors, ".txt")
    return errors


def _check_glb(head):
    if len(head) < 12 or head[:4] != b"glTF":
        return "not a binary glTF (.glb) file (bad magic)"
    ver = int.from_bytes(head[4:8], "little")
    if ver != 2:
        return "glTF version %d is not supported (need 2)" % ver
    return ""


def _check_files(names, sizes, heads, credits_text):
    errors = []
    for kind in ("model", "preview", "credits"):
        name = names[kind]
        size = sizes[kind]
        if size is None:
            errors.append("%s: file missing in the plugin folder" % name)
        elif size == 0 and kind != "credits":
            errors.append("%s: file is empty (0 bytes)" % name)
        elif kind == "credits" and (credits_text is None or credits_text.strip() == ""):
            errors.append("%s: file is empty; say where the model and textures came from" % name)
    if any(sizes[k] is None for k in ("model", "preview")):
        return errors
    if sizes["model"] > MODEL_MAX:
        errors.append("%s: file is too large (%d bytes; limit %d)" % (names["model"], sizes["model"], MODEL_MAX))
    else:
        m = _check_glb(heads["model"])
        if m:
            errors.append("%s: %s" % (names["model"], m))
    if sizes["preview"] > PREVIEW_MAX:
        errors.append("%s: file is too large (%d bytes; limit %d)" % (names["preview"], sizes["preview"], PREVIEW_MAX))
    elif heads["preview"][:8] != b"\x89PNG\r\n\x1a\n":
        errors.append("%s: not a PNG picture" % names["preview"])
    return errors


def validate_folder(folder):
    """Validate a plugin folder. Returns (errors, manifest dict or {})."""
    path = os.path.join(folder, "station.json")
    if not os.path.isfile(path):
        return ["station.json: missing in %s" % folder], {}
    try:
        with open(path, "r", encoding="utf-8") as f:
            raw = f.read()
        data = json.loads(raw)
    except json.JSONDecodeError as e:
        return ["station.json: not valid JSON at line %d: %s" % (e.lineno, e.msg)], {}
    except OSError as e:
        return ["station.json: cannot read: %s" % e], {}
    errors = validate_manifest(data)
    if errors:
        return errors, {}
    d = data
    names = {
        "model": d.get("model", "station.glb"),
        "preview": d.get("preview", "preview.png"),
        "credits": d.get("credits", "credits.txt"),
    }
    sizes = {}
    heads = {}
    for kind, name in names.items():
        p = os.path.join(folder, name)
        if not os.path.isfile(p):
            sizes[kind] = None
            heads[kind] = b""
            continue
        sizes[kind] = os.path.getsize(p)
        with open(p, "rb") as f:
            heads[kind] = f.read(64)
    credits_text = None
    cp = os.path.join(folder, names["credits"])
    if os.path.isfile(cp):
        with open(cp, "r", encoding="utf-8", errors="replace") as f:
            credits_text = f.read()
    errs = _check_files(names, sizes, heads, credits_text)
    return errs, ({} if errs else d)


def _entry_safe(name):
    n = name.replace("\\", "/")
    if not n or n.startswith("/") or ".." in n:
        return False
    parts = n.split("/")
    return ":" not in parts[0]


def validate_zip(zip_path):
    """Validate a plugin zip without unpacking it to disk. Returns (errors, manifest)."""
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
            if not _entry_safe(i.filename):
                return ["%s: unsafe path in zip: %s" % (os.path.basename(zip_path), i.filename)], {}
        prefix = ""
        if not any(i.filename == "station.json" for i in infos):
            tops = [i.filename.split("/")[0] + "/" for i in infos if i.filename.count("/") == 1 and i.filename.endswith("/station.json")]
            if len(tops) != 1:
                return ["%s: station.json missing at the zip top level" % os.path.basename(zip_path)], {}
            prefix = tops[0]
        files = {}
        total = 0
        for i in infos:
            if prefix and not i.filename.startswith(prefix):
                continue
            rel = i.filename[len(prefix):]
            if not rel or "/" in rel:
                continue
            data = z.read(i)
            total += len(data)
            if total > ZIP_MAX_TOTAL:
                return ["%s: unpacked zip is too large (limit %d bytes)" % (os.path.basename(zip_path), ZIP_MAX_TOTAL)], {}
            files[rel] = data
        if "station.json" not in files:
            return ["%s: station.json missing at the zip top level" % os.path.basename(zip_path)], {}
        try:
            data = json.loads(files["station.json"].decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as e:
            return ["station.json: not valid JSON (%s)" % e], {}
        errors = validate_manifest(data)
        if errors:
            return errors, {}
        d = data
        names = {"model": d.get("model", "station.glb"), "preview": d.get("preview", "preview.png"), "credits": d.get("credits", "credits.txt")}
        sizes, heads = {}, {}
        for kind, name in names.items():
            b = files.get(name)
            sizes[kind] = None if b is None else len(b)
            heads[kind] = b[:64] if b else b""
        ct = files.get(names["credits"])
        credits_text = None if ct is None else ct.decode("utf-8", errors="replace")
        errs = _check_files(names, sizes, heads, credits_text)
        return errs, ({} if errs else d)


def validate_index(index_path, stations_dir=None):
    errors = []
    if not os.path.isfile(index_path):
        return ["index.json: missing"]
    try:
        with open(index_path, "r", encoding="utf-8") as f:
            d = json.load(f)
    except json.JSONDecodeError as e:
        return ["index.json: not valid JSON at line %d: %s" % (e.lineno, e.msg)]
    if not isinstance(d, dict):
        return ["index.json: the top level must be a JSON object"]
    for k in d:
        if k not in ("schema", "name", "updated", "description", "plugins"):
            errors.append("index.json: unknown field '%s'" % k)
    if not _is_intlike(d.get("schema")) or int(d.get("schema", 0)) != 1:
        errors.append("schema: must be 1")
    if not isinstance(d.get("plugins"), list):
        errors.append("plugins: must be a list")
        return errors
    seen = set()
    for i, e in enumerate(d["plugins"]):
        p = "plugins[%d]" % i
        if not isinstance(e, dict):
            errors.append("%s: must be an object" % p)
            continue
        allowed = {"id", "name", "author", "version", "licence", "game_version", "stations", "description", "zip", "sha256", "size", "preview"}
        for k in e:
            if k not in allowed:
                errors.append("%s: unknown field '%s'" % (p, k))
        for key in ("id", "name", "author", "version", "licence", "game_version", "zip", "sha256"):
            if key not in e:
                errors.append("%s.%s: missing" % (p, key))
            elif not isinstance(e[key], str) or e[key].strip() == "":
                errors.append("%s.%s: must not be empty" % (p, key))
        pid = e.get("id") if isinstance(e.get("id"), str) else ""
        if pid and not ID_RE.match(pid):
            errors.append("%s.id: '%s' is not a lower-case id" % (p, pid))
        if pid:
            if pid in seen:
                errors.append("%s.id: duplicate id '%s'" % (p, pid))
            seen.add(pid)
        ver = e.get("version") if isinstance(e.get("version"), str) else ""
        if ver and not SEMVER_RE.match(ver):
            errors.append("%s.version: '%s' must be X.Y.Z" % (p, ver))
        gv = e.get("game_version") if isinstance(e.get("game_version"), str) else ""
        if gv:
            ok, msg = check_version_requirement(gv, "1.0.0")
            if msg.startswith("game_version"):
                errors.append("%s.game_version: bad requirement '%s'" % (p, gv))
        sha = e.get("sha256") if isinstance(e.get("sha256"), str) else ""
        if sha and not re.match(r"^[0-9a-fA-F]{64}$", sha):
            errors.append("%s.sha256: must be 64 hex characters" % p)
        st = e.get("stations")
        if not isinstance(st, list) or len(st) == 0 or any(not isinstance(s, str) or s.strip() == "" for s in st):
            errors.append("%s.stations: must be a non-empty list of station names" % p)
        if "size" in e and (not _is_intlike(e["size"]) or int(e["size"]) < 0):
            errors.append("%s.size: must be a byte count (0 or more)" % p)
        if "preview" in e and not isinstance(e["preview"], str):
            errors.append("%s.preview: must be a URL or path string" % p)
        if "description" in e and not isinstance(e["description"], str):
            errors.append("%s.description: must be a string" % p)
        if stations_dir and pid and not any(str(x).startswith("%s." % p) for x in errors):
            folder = os.path.join(stations_dir, pid)
            ferrs, manifest = validate_folder(folder)
            if ferrs:
                errors.extend("%s (folder stations/%s): %s" % (p, pid, x) for x in ferrs)
            else:
                if manifest.get("id") != pid:
                    errors.append("%s.id: folder stations/%s has id '%s'" % (p, pid, manifest.get("id")))
                if manifest.get("version") != ver:
                    errors.append("%s.version: folder stations/%s has version '%s', index says '%s'" % (p, pid, manifest.get("version"), ver))
                if manifest.get("stations") != st:
                    errors.append("%s.stations: stations in stations/%s/station.json differ from the index" % (p, pid))
                zrel = e.get("zip", "")
                if isinstance(zrel, str) and not zrel.startswith("http") and not os.path.isabs(zrel):
                    zpath = os.path.join(os.path.dirname(os.path.abspath(index_path)), zrel)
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
    index_path = None
    stations_dir = None
    targets = []
    do_all = False
    i = 0
    while i < len(args):
        a = args[i]
        if a == "--index":
            index_path = args[i + 1]
            i += 2
        elif a == "--stations-dir":
            stations_dir = args[i + 1]
            i += 2
        elif a == "--all":
            do_all = True
            i += 1
        else:
            targets.append(a)
            i += 1
    ok = True
    if do_all:
        if stations_dir is None and os.path.isdir("stations"):
            stations_dir = "stations"
        if index_path is None and os.path.isfile("index.json"):
            index_path = "index.json"
        if stations_dir:
            for name in sorted(os.listdir(stations_dir)):
                d = os.path.join(stations_dir, name)
                if os.path.isdir(d):
                    targets.append(d)
    for t in targets:
        if os.path.isdir(t):
            errs, m = validate_folder(t)
        else:
            errs, m = validate_zip(t)
        if errs:
            ok = False
            print("FAIL %s" % t)
            for e in errs:
                print("  - %s" % e)
        else:
            print("OK   %s (%s %s, stations: %s)" % (t, m.get("id"), m.get("version"), ", ".join(m.get("stations", []))))
    if index_path:
        errs = validate_index(index_path, stations_dir)
        if errs:
            ok = False
            print("FAIL %s" % index_path)
            for e in errs:
                print("  - %s" % e)
        else:
            print("OK   %s" % index_path)
    # The same workflow step also validates editable tiles when tiles/index.json
    # exists, including rebuilt deterministic zip hashes and sizes.
    tile_index = "tiles/index.json"
    tiles_dir = "tiles"
    if do_all and os.path.isfile(tile_index) and os.path.isdir(tiles_dir):
        try:
            import validate_tile
            import package_tile
        except Exception as ex:
            ok = False
            print("FAIL tile validators: %s" % ex)
        else:
            errs = validate_tile.validate_index(tile_index, tiles_dir)
            if errs:
                ok = False
                print("FAIL %s" % tile_index)
                for e in errs:
                    print("  - %s" % e)
            else:
                print("OK   %s" % tile_index)
            try:
                tidx = json.load(open(tile_index, encoding="utf-8"))
            except Exception:
                tidx = {"tiles": []}
            for e in tidx.get("tiles", []):
                folder = os.path.join(tiles_dir, e.get("id", ""))
                if not os.path.isdir(folder):
                    ok = False
                    print("FAIL tile folder %s missing" % folder)
                    continue
                try:
                    out_path, zip_name, manifest, sha, size = package_tile.make_zip(folder, "/tmp/owts-validate")
                except SystemExit as ex:
                    ok = False
                    print("FAIL tile %s: %s" % (e.get("id"), ex))
                    continue
                if sha.lower() != str(e.get("sha256", "")).lower():
                    ok = False
                    print("FAIL tile %s: rebuilt zip sha256 %s != index %s" % (e.get("id"), sha, e.get("sha256")))
                elif size != int(e.get("size", -1)):
                    ok = False
                    print("FAIL tile %s: rebuilt zip size %d != index %s" % (e.get("id"), size, e.get("size")))
                else:
                    print("OK   tile %s: zip %s %d bytes sha256 %s" % (e.get("id"), zip_name, size, sha))
    print("VALID" if ok else "INVALID")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
