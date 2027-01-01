#!/usr/bin/env python3
"""Package a station plugin folder into the release zip the game downloads.

Builds a deterministic zip (fixed file timestamps, sorted names, files at the
zip top level) and prints the index.json entry with sha256 and size, ready to
paste into index.json.

Usage:
  package_station.py <station_folder> <out_dir> [--zip-url-base URL]
                     [--repo-base URL]

  --zip-url-base URL   prefix for the zip field, for example
                       https://github.com/hop272/owts-stations/releases/download/v1.0.0
                       (the file name <id>-<version>.zip is appended).
  --repo-base URL      prefix for the preview field (default stations/<id>).
"""
import hashlib
import json
import os
import sys
import zipfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import validate_station  # noqa: E402

FIXED_TIME = (2027, 1, 1, 0, 0, 0)


def make_zip(folder, out_dir):
    errs, manifest = validate_station.validate_folder(folder)
    if errs:
        raise SystemExit("invalid plugin %s:\n  %s" % (folder, "\n  ".join(errs)))
    pid = manifest["id"]
    ver = manifest["version"]
    zip_name = "%s-%s.zip" % (pid, ver)
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, zip_name)
    names = sorted({"station.json", manifest.get("model", "station.glb"), manifest.get("preview", "preview.png"), manifest.get("credits", "credits.txt")})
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
    errs2, _ = validate_station.validate_zip(out_path)
    if errs2:
        raise SystemExit("packaged zip failed validation:\n  " + "\n  ".join(errs2))
    return out_path, zip_name, manifest, hashlib.sha256(raw).hexdigest(), len(raw)


def make_entry(manifest, zip_field, sha256, size, repo_base, preview_rel_prefix):
    return {
        "id": manifest["id"],
        "name": manifest["name"],
        "author": manifest["author"],
        "version": manifest["version"],
        "licence": manifest["licence"],
        "game_version": manifest["game_version"],
        "stations": manifest["stations"],
        "description": manifest.get("description", ""),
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
    repo_base = ""
    i = 2
    while i < len(args):
        if args[i] == "--zip-url-base":
            zip_url_base = args[i + 1].rstrip("/")
            i += 2
        elif args[i] == "--repo-base":
            repo_base = args[i + 1].rstrip("/")
            i += 2
        else:
            print("unknown option %s" % args[i])
            return 2
    out_path, zip_name, manifest, sha, size = make_zip(folder, out_dir)
    zip_field = (zip_url_base + "/" + zip_name) if zip_url_base else zip_name
    preview_prefix = (repo_base + "/stations") if repo_base else "stations"
    entry = make_entry(manifest, zip_field, sha, size, repo_base, preview_prefix)
    print("[package_station] %s (%d bytes, sha256 %s)" % (out_path, size, sha))
    print(json.dumps(entry, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
