"""New versions from GitHub Releases, and going back to an earlier one.

Nothing is installed without a click. An installer only runs if its SHA-256 is the one GitHub lists for it.
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable

from . import __version__
from .files import app_home


class UpdateError(RuntimeError):
    """A problem to show to the person, in plain words."""


REPO = "srxnvseid/saygac"
API = f"https://api.github.com/repos/{REPO}/releases?per_page=30"
PAGE = f"https://github.com/{REPO}/releases"
MAX_SIZE = 500_000_000
_HEADERS = {"User-Agent": "Saygac", "Accept": "application/vnd.github+json"}


@dataclass(frozen=True)
class Release:
    version: str
    date: str
    url: str
    sha256: str


def number(version: str) -> tuple[int, ...]:
    return tuple(int(n) for n in version.split("."))


def parse(listed: list[dict[str, Any]]) -> list[Release]:
    """Finished releases with an installer we can verify, newest first."""
    found = []
    for item in listed:
        tag = re.fullmatch(r"v(\d+\.\d+\.\d+)", item.get("tag_name", ""))
        if not tag or item.get("draft") or item.get("prerelease"):
            continue
        version = tag[1]
        name = f"Saygac-Setup-{version}.exe"
        for asset in item.get("assets", []):
            digest = re.fullmatch(r"sha256:([0-9a-f]{64})", asset.get("digest") or "")
            if asset.get("name") == name and digest and asset.get("browser_download_url") == f"{PAGE}/download/v{version}/{name}":
                found.append(Release(version, (item.get("published_at") or "")[:10], asset["browser_download_url"], digest[1]))
    return sorted(found, key=lambda r: number(r.version), reverse=True)


def fetch() -> list[Release]:
    try:
        with urllib.request.urlopen(urllib.request.Request(API, headers=_HEADERS), timeout=20) as response:
            return parse(json.load(response))
    except (OSError, ValueError) as exc:
        raise UpdateError("GitHub could not be reached. Try again later.") from exc


def can_install() -> bool:
    """Only a copy made by the installer can replace itself."""
    return bool(getattr(sys, "frozen", False)) and (Path(sys.executable).parent / "unins000.exe").exists()


def download(release: Release, progress: Callable[[int, int], None]) -> Path:
    folder = app_home() / "updates"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True, exist_ok=True)
    target, digest, size = folder / f"Saygac-Setup-{release.version}.exe", hashlib.sha256(), 0
    part = target.with_suffix(".part")
    try:
        request = urllib.request.Request(release.url, headers={"User-Agent": "Saygac"})
        with urllib.request.urlopen(request, timeout=60) as response, open(part, "wb") as out:
            total = int(response.headers.get("content-length") or 0)
            while block := response.read(1 << 20):
                size += len(block)
                if size > MAX_SIZE:
                    raise UpdateError("The download is far too large, so it was stopped.")
                digest.update(block)
                out.write(block)
                progress(size, total)
    except OSError as exc:
        raise UpdateError("The download was interrupted. Nothing was changed.") from exc
    if digest.hexdigest() != release.sha256:
        part.unlink()
        raise UpdateError("The downloaded file is not the one that was published, so it was deleted. Nothing was changed.")
    part.replace(target)
    return target


def start_installer(installer: Path) -> None:
    """Replaces this program and opens it again. The caller must quit right after."""
    # the installer must not inherit the folder it is about to replace
    ctypes.windll.kernel32.SetDllDirectoryW(None)
    env = {k: v for k, v in os.environ.items() if not k.startswith("_PYI")} | {"PYINSTALLER_RESET_ENVIRONMENT": "1"}
    subprocess.Popen([str(installer), "/SILENT", "/SUPPRESSMSGBOXES", "/NORESTART", "/CURRENTUSER", "/RELAUNCH=1"],
                     cwd=installer.parent, env=env, close_fds=True)


def summary(releases: list[Release], skip: str) -> dict[str, Any]:
    """What the screens need. After going back from a version, only a newer one than that is announced."""
    mine = number(__version__)
    newest = next((r for r in releases if number(r.version) > mine), None)
    return {"newest": newest.version if newest else "", "date": newest.date if newest else "",
            "announce": bool(newest and newest.version != skip),
            "earlier": [{"version": r.version, "date": r.date} for r in releases if number(r.version) < mine][:5]}
