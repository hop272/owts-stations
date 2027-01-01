#!/usr/bin/env python3
"""Check that rebuilt station and tile zips match index.json and tiles/index.json."""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import package_station  # noqa: E402
import package_tile  # noqa: E402


def check_index(index_path, folder_root, package_mod, label):
    ok = True
    idx = json.load(open(index_path, encoding="utf-8"))
    key = "plugins" if label == "station" else "tiles"
    for e in idx[key]:
        folder = os.path.join(folder_root, e["id"])
        if not os.path.isdir(folder):
            print("FAIL: missing %s folder %s" % (label, folder))
            ok = False
            continue
        out_path, zip_name, manifest, sha, size = package_mod.make_zip(folder, "/tmp/owts-pkg")
        if sha.lower() != e["sha256"].lower():
            print("FAIL %s %s: rebuilt zip sha256 %s != index %s" % (label, e["id"], sha, e["sha256"]))
            ok = False
        elif size != int(e.get("size", -1)):
            print("FAIL %s %s: rebuilt zip size %d != index %s" % (label, e["id"], size, e.get("size")))
            ok = False
        else:
            print("OK %s %s: zip %s %d bytes sha256 %s" % (label, e["id"], zip_name, size, sha))
    return ok


def main():
    ok = check_index("index.json", "stations", package_station, "station")
    ok = check_index("tiles/index.json", "tiles", package_tile, "tile") and ok
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
