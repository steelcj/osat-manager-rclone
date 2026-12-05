"""Shared scaffolding: the checkout's lib/ on the import path, signed fake
releases, and a sandboxed manager that never touches the real home
directory or the network.

The fake releases are built in memory, the way rclone publishes: one zip
per platform holding rclone-v<version>-<os>-<arch>/rclone, and a
SHA256SUMS clearsigned with a throwaway DSA key over SHA-1. The fake
GitHub API reports each asset's SHA-256 digest."""

from __future__ import annotations

import copy
import hashlib
import io
import re
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
DATA = Path(__file__).resolve().parent / "data"
if str(REPO / "lib") not in sys.path:
    sys.path.insert(0, str(REPO / "lib"))

from osat_manager_rclone.errors import ManagerError  # noqa: E402
from osat_manager_rclone.manager import Manager  # noqa: E402
from osat_manager_rclone.manifest import load_manifest  # noqa: E402
from osat_manager_rclone.net import NotPublished  # noqa: E402
from osat_manager_rclone.platforms import Paths  # noqa: E402

FAKE = "fake://"
OLDER, NEWER = "1.75.2", "1.76.0"
OS_NAMES = {"linux": "linux", "windows": "windows"}


def zip_member(name: str, member: str) -> bytes:
    with zipfile.ZipFile(DATA / name) as z:
        return z.read(member)


def asset_zip(version: str, os_name: str, arch: str) -> bytes:
    """A release zip whose binary is a script that prints the version, as
    `rclone version` does on its first line."""
    folder = f"rclone-v{version}-{os_name}-{arch}"
    binary = "rclone.exe" if os_name == "windows" else "rclone"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, text in ((f"{folder}/{binary}",
                            f'#!/bin/sh\necho "rclone v{version}"\n'),
                           (f"{folder}/README.txt", "rclone\n")):
            info = zipfile.ZipInfo(name, (2026, 11, 6, 0, 0, 0))
            z.writestr(info, text)
    return buf.getvalue()


def fake_releases() -> dict:
    """{path: bytes} for each fake release: its zips and its clearsigned
    SHA256SUMS."""
    from pgpcraft import Spec, clearsign, load_key
    key = load_key("dsa1024")
    files = {}
    for version in (OLDER, NEWER):
        assets = {f"rclone-v{version}-{os_name}-amd64.zip":
                  asset_zip(version, os_name, "amd64")
                  for os_name in OS_NAMES.values()}
        lines = [f"{hashlib.sha256(data).hexdigest()}  {name}"
                 for name, data in sorted(assets.items())]
        files[f"v{version}/SHA256SUMS"] = clearsign(
            lines, Spec(key, hash_alg=2)).encode()
        for name, data in assets.items():
            files[f"v{version}/{name}"] = data
    return files


def test_key_block() -> str:
    from pgpcraft import key_block, load_key
    return key_block(load_key("dsa1024"))


def test_manifest() -> dict:
    """manager.yaml, pinned to the throwaway DSA key and pointed at the
    fake releases."""
    from pgpcraft import load_key
    manifest = copy.deepcopy(load_manifest(REPO / "manager.yaml"))
    key = manifest["verification"]["signing_key"]
    key["public_key"] = test_key_block()
    key["fingerprint"] = load_key("dsa1024").fingerprint
    manifest["sources"]["release_url"] = FAKE + "v{version}/{file}"
    manifest["sources"]["latest_release_api"] = FAKE + "api/latest"
    manifest["sources"]["release_api"] = FAKE + "api/v{version}"
    return manifest


RELEASES = None


class FakeNetwork:
    """Serves the signed fake releases and their API entries; counts
    requests; can be switched off to prove offline behaviour, or made to
    tamper with an asset or with the digest GitHub reports."""

    def __init__(self):
        global RELEASES
        if RELEASES is None:
            RELEASES = fake_releases()
        self.files = RELEASES
        self.requests = []
        self.online = True
        self.tamper = None
        self.digests = {}             # asset name -> digest to report instead

    def fetch(self, url: str, max_bytes: int = 0) -> bytes:
        self.requests.append(url)
        if not self.online:
            raise ManagerError(f"network is off: {url}")
        member = url[len(FAKE):]
        if member not in self.files:
            raise NotPublished(f"not published upstream: {url}")
        data = self.files[member]
        if self.tamper and member.endswith(self.tamper):
            data = data + b"tampered"
        return data

    def release(self, api_url: str) -> dict:
        self.requests.append(api_url)
        if not self.online:
            raise ManagerError(f"network is off: {api_url}")
        version = api_url.rsplit("/v", 1)[-1]
        assets = []
        for path, data in self.files.items():
            if path.startswith(f"v{version}/"):
                name = path.split("/", 1)[1]
                digest = self.digests.get(
                    name, "sha256:" + hashlib.sha256(data).hexdigest())
                assets.append({"name": name, "digest": digest})
        return {"tag_name": f"v{version}", "assets": assets}

    def latest_version(self, api_url: str) -> str:
        self.requests.append(api_url)
        return NEWER


def fake_runner(argv):
    """Stands in for running the binary: the test doubles are scripts that
    echo their version, so the version is read from the file."""
    text = Path(argv[0]).read_bytes().decode("utf-8")
    match = re.search(r'echo "(.*)"', text)
    return match.group(1) + "\n"


class Sandbox(unittest.TestCase):
    system, arch = "linux", "amd64"

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.paths = Paths(self.tmp / "root", self.tmp / "bin",
                           self.system == "windows")
        self.net = FakeNetwork()
        self.messages = []
        self.manager = self.make_manager()

    def tearDown(self):
        from osat_manager_rclone.platforms import unprotect
        unprotect(self.tmp)
        self._tmp.cleanup()

    def make_manager(self, manifest=None, runner=fake_runner):
        return Manager(manifest or test_manifest(), self.paths, self.system,
                       self.arch, self.net, runner, self.messages.append)
