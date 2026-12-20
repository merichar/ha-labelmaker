#!/usr/bin/env python3
"""Update the bundled Material Design Icons to Home Assistant's version.

Read the version from the latest Home Assistant frontend release, then download that
version from npm and rebuild custom_components/labelmaker/icons. Do nothing when the
bundled version already matches.

Usage: python scripts/update_icons.py [--force]
"""

from __future__ import annotations

import base64
import gzip
import hashlib
import io
import json
import re
import sys
import tarfile
import urllib.request
from pathlib import Path

ICONS = Path(__file__).parent.parent / "custom_components" / "labelmaker" / "icons"
OUTPUT = ICONS / "mdi.json.gz"
RELEASE = "https://api.github.com/repos/home-assistant/frontend/releases/latest"
PACKAGE = "https://raw.githubusercontent.com/home-assistant/frontend/{}/package.json"
NPM = "https://registry.npmjs.org/@mdi/svg/{}"


def fetch(url: str) -> bytes:
    """Return the contents of an address."""
    request = urllib.request.Request(url, headers={"User-Agent": "ha-labelmaker"})
    with urllib.request.urlopen(request, timeout=60) as response:
        return response.read()


def frontend_version() -> str:
    """Return the icon version in the latest Home Assistant frontend release."""
    tag = json.loads(fetch(RELEASE))["tag_name"]
    package = json.loads(fetch(PACKAGE.format(tag)))
    for group in ("dependencies", "devDependencies"):
        if version := package.get(group, {}).get("@mdi/svg"):
            return version
    raise SystemExit(f"Home Assistant frontend {tag} doesn't list @mdi/svg")


def bundled_version() -> str | None:
    """Return the version of the icons in this repository."""
    if not OUTPUT.exists():
        return None
    return json.loads(gzip.decompress(OUTPUT.read_bytes()))["version"]


def download(version: str) -> tuple[dict[str, str], bytes]:
    """Return an icon package's path data by name and its license."""
    package = json.loads(fetch(NPM.format(version)))["dist"]
    archive = fetch(package["tarball"])
    algorithm, _, expected = package["integrity"].partition("-")
    if base64.b64encode(hashlib.new(algorithm, archive).digest()).decode() != expected:
        raise SystemExit("The icon package doesn't match its checksum")

    icons: dict[str, str] = {}
    notice = b""
    with tarfile.open(fileobj=io.BytesIO(archive)) as tar:
        for member in tar:
            file = tar.extractfile(member) if member.isfile() else None
            if file is None:
                continue
            if member.name == "package/LICENSE":
                notice = file.read()
            elif match := re.fullmatch(r"package/svg/(.+)\.svg", member.name):
                paths = re.findall(r'<path[^>]* d="([^"]+)"', file.read().decode())
                icons[match[1]] = " ".join(paths)
    if not icons or not notice or not all(icons.values()):
        raise SystemExit("The icon package is missing files")
    return icons, notice


def main() -> int:
    """Rebuild the icon file when Home Assistant's version differs."""
    version = frontend_version()
    if version == bundled_version() and "--force" not in sys.argv[1:]:
        print(f"Already at {version}")
        return 0
    icons, notice = download(version)
    data = {"version": version, "icons": dict(sorted(icons.items()))}
    text = json.dumps(data, separators=(",", ":"))
    OUTPUT.write_bytes(gzip.compress(text.encode(), compresslevel=9, mtime=0))
    (ICONS / "NOTICE").write_bytes(notice)
    print(f"Updated to {version}: {len(icons)} icons")
    return 0


if __name__ == "__main__":
    sys.exit(main())
