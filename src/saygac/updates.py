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
import threading
import urllib.request
from dataclasses import dataclass
from http.client import HTTPException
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
PARTS, TRIES, PAUSE = 8, 4, 1  # the pause is in seconds and grows with every try
_HEADERS = {"User-Agent": "Saygac", "Accept": "application/vnd.github+json"}


@dataclass(frozen=True)
class Release:
    version: str
    date: str
    url: str
    sha256: str
    size: int = 0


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
                found.append(Release(version, (item.get("published_at") or "")[:10], asset["browser_download_url"], digest[1], asset.get("size") or 0))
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


def _target(release: Release) -> Path:
    return app_home() / "updates" / f"Saygac-Setup-{release.version}.exe"


def _sha256(path: Path) -> str:
    with open(path, "rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def ready(release: Release) -> Path | None:
    """The installer from an earlier download, if it is still the published file."""
    try:
        return _target(release) if _sha256(_target(release)) == release.sha256 else None
    except OSError:
        return None


class _NoRanges(Exception):
    """The server sends the whole file only."""


def _read_part(url: str, path: Path, first: int, last: int, stop: threading.Event, add: Callable[[int], None]) -> None:
    """One piece of the file. After a dropped connection it goes on from the last byte."""
    at, tries = first, 0
    with open(path, "r+b") as out:
        while at <= last:
            try:
                request = urllib.request.Request(url, headers={"User-Agent": "Saygac", "Range": f"bytes={at}-{last}"})
                with urllib.request.urlopen(request, timeout=30) as response:
                    if response.status != 206:
                        raise _NoRanges
                    out.seek(at)
                    while at <= last:
                        if stop.is_set():
                            return
                        block = response.read(min(1 << 16, last - at + 1))
                        if not block:
                            raise OSError("the connection was closed early")
                        out.write(block)
                        at += len(block)
                        add(len(block))
            except (OSError, HTTPException):
                tries += 1
                if tries == TRIES or stop.wait(tries * PAUSE):
                    raise


def _read_parts(url: str, path: Path, size: int, progress: Callable[[int, int], None]) -> None:
    with open(path, "wb") as out:
        out.truncate(size)
    stop, lock, done, problems = threading.Event(), threading.Lock(), 0, []
    step = -(-size // PARTS)

    def add(count: int) -> None:
        nonlocal done
        with lock:
            done += count
            progress(done, size)

    def run(first: int) -> None:
        try:
            _read_part(url, path, first, min(first + step, size) - 1, stop, add)
        except Exception as exc:
            problems.append(exc)
            stop.set()

    # daemon threads, so that quitting never waits for a download
    threads = [threading.Thread(target=run, args=(first,), daemon=True) for first in range(0, size, step)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    if problems:
        raise problems[0]


def _read_whole(url: str, path: Path, progress: Callable[[int, int], None]) -> None:
    done = 0
    request = urllib.request.Request(url, headers={"User-Agent": "Saygac"})
    with urllib.request.urlopen(request, timeout=60) as response, open(path, "wb") as out:
        total = int(response.headers.get("content-length") or 0)
        while block := response.read(1 << 20):
            done += len(block)
            if done > MAX_SIZE:
                raise UpdateError("The download is far too large, so it was stopped.")
            out.write(block)
            progress(done, total)


def download(release: Release, progress: Callable[[int, int], None]) -> Path:
    """GitHub can be slow for one connection, so the file comes in several parts at once."""
    if found := ready(release):
        return found
    if release.size > MAX_SIZE:
        raise UpdateError("The download is far too large, so it was stopped.")
    target = _target(release)
    shutil.rmtree(target.parent, ignore_errors=True)
    target.parent.mkdir(parents=True, exist_ok=True)
    part = target.with_suffix(".part")
    try:
        try:
            if not release.size:
                raise _NoRanges
            _read_parts(release.url, part, release.size, progress)
        except _NoRanges:
            _read_whole(release.url, part, progress)
        digest = _sha256(part)
    except (OSError, HTTPException) as exc:
        raise UpdateError("The download was interrupted. Nothing was changed.") from exc
    if digest != release.sha256:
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
