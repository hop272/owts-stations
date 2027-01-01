#!/usr/bin/env python3
"""Package an editable tile folder into the release zip the game downloads.

Builds a deterministic zip (fixed file timestamps, sorted names, files at the
zip top level) and prints the tiles/index.json entry with sha256 and size.

Usage:
  package_tile.py <tile_folder> <out_dir> [--zip-url-base URL] [--preview-base URL]

  --zip-url-base URL   prefix for the zip field, for example
                       https://github.com/hop272/owts-stations/releases/download/v1.2.0
                       (the file name <id>-tile-<version>.zip is appended).
  --preview-base URL   prefix for the preview field (default tiles/<id>).
"""
import hashlib
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_tile  # noqa: E402

FIXED_TIME = (2027, 1, 1, 0, 0, 0)


def _files(folder):
    names = []
    for root, dirs, files in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(files):
            if name.startswith("."):
                continue
            full = os.path.join(root, name)
            rel = os.path.relpath(full, folder).replace(os.sep, "/")
            names.append(rel)
    names.sort()
    return names


def make_zip(folder, out_dir):
    errs, manifest = validate_tile.validate_folder(folder)
    if errs:
        raise SystemExit("invalid tile %s:\n  %s" % (folder, "\n  ".join(errs)))
    tid = manifest["id"]
    ver = manifest["version"]
    zip_name = "%s-tile-%s.zip" % (tid, ver)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, zip_name)
    names = _files(folder)
    with zipfile.ZipFile(out_path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for name in names:
            src = os.path.join(folder, name)
            with open(src, "rb") as f:
                data = f.read()
            zi = zipfile.ZipInfo(name, date_time=FIXED_TIME)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.create_system = 3
            zi.external_attr = 0o644 << 16
            z.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    raw = open(out_path, "rb").read()
    errs2, _ = validate_tile.validate_zip(out_path)
    if errs2:
        raise SystemExit("packaged tile zip failed validation:\n  " + "\n  ".join(errs2))
    return out_path, zip_name, manifest, hashlib.sha256(raw).hexdigest(), len(raw)


def make_entry(manifest, zip_field, sha256, size, preview_rel_prefix):
    return {
        "id": manifest["id"],
        "name": manifest["name"],
        "author": manifest["author"],
        "version": manifest["version"],
        "licence": manifest["licence"],
        "game_version": manifest["game_version"],
        "stations": manifest.get("stations", []),
        "description": manifest.get("description", ""),
        "world_position": manifest["world_position"],
        "zip": zip_field,
        "sha256": sha256,
        "size": size,
        "preview": "%s/%s/%s" % (preview_rel_prefix, manifest["id"], manifest.get("preview", "preview.png")),
    }


def main(argv):
    args = argv[1:]
    if len(args) < 2:
        print(__doc__)
        return 2
    folder, out_dir = args[0], args[1]
    zip_url_base = ""
    preview_base = ""
    i = 2
    while i < len(args):
        if args[i] == "--zip-url-base":
            zip_url_base = args[i + 1].rstrip("/")
            i += 2
        elif args[i] == "--preview-base":
            preview_base = args[i + 1].rstrip("/")
            i += 2
        else:
            print("unknown option %s" % args[i])
            return 2
    out_path, zip_name, manifest, sha, size = make_zip(folder, out_dir)
    zip_field = (zip_url_base + "/" + zip_name) if zip_url_base else zip_name
    entry = make_entry(manifest, zip_field, sha, size, preview_base if preview_base else "tiles")
    print("[package_tile] %s (%d bytes, sha256 %s)" % (out_path, size, sha))
    print(json.dumps(entry, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
