#!/usr/bin/env python3
"""Mirror Minecraft version manifests for use as a pinned nix input."""

import hashlib
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MANIFEST_URL = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"
VERSIONS = DATA / "versions"
HEADERS = {"User-Agent": "minecraft-manifests/1.0"}


def fetch(url: str) -> bytes:
    for attempt in range(3):
        try:
            request = urllib.request.Request(url, headers=HEADERS)
            with urllib.request.urlopen(request, timeout=60) as response:
                return response.read()
        except OSError:
            if attempt == 2:
                raise
            time.sleep(attempt + 1)
    raise AssertionError("unreachable")


def sha1(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def write_if_changed(path: Path, data: bytes) -> bool:
    if path.exists() and path.read_bytes() == data:
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return True


def dump(obj) -> bytes:
    # sorted keys keep diffs minimal if Mojang reorders fields
    return (
        json.dumps(obj, indent=2, ensure_ascii=False, sort_keys=True) + "\n"
    ).encode()


def sync_version(entry: dict, previous: dict) -> bool:
    path = VERSIONS / f"{entry['id']}.json"
    if path.exists() and previous.get(entry["id"]) == entry["sha1"]:
        return False
    data = fetch(entry["url"])
    if sha1(data) != entry["sha1"]:
        raise RuntimeError(f"sha1 mismatch for {entry['id']}")
    return write_if_changed(path, dump(json.loads(data)))


def main() -> None:
    manifest_path = DATA / "version_manifest_v2.json"
    previous = {}
    if manifest_path.exists():
        previous = {
            entry["id"]: entry["sha1"]
            for entry in json.loads(manifest_path.read_bytes())["versions"]
        }

    manifest = json.loads(fetch(MANIFEST_URL))

    with ThreadPoolExecutor(max_workers=16) as pool:
        updated = sum(
            pool.map(lambda entry: sync_version(entry, previous), manifest["versions"])
        )
    print(f"updated {updated} version manifests")

    known = {entry["id"] for entry in manifest["versions"]}
    for path in VERSIONS.glob("*.json"):
        if path.stem not in known:
            path.unlink()
            print(f"removed {path.name}")

    write_if_changed(manifest_path, dump(manifest))


if __name__ == "__main__":
    main()
