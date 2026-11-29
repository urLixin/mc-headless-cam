#!/usr/bin/env python3
"""Assemble a vanilla Minecraft Java client (and optionally the server) for Linux x86_64,
straight from Mojang's servers, and build the java command line that starts it.

Nothing from Mojang is shipped with this project: every file is downloaded here, onto the
user's machine, and checked against the sha1 Mojang publishes for it.

Layout under the cache root (default ~/.cache/mc-headless-cam):
    libraries/            shared by every version
    assets/               shared asset index + objects
    versions/<v>/         <v>.json, client.jar, server.jar, launch.json

Commands (all print one-line errors, never stack traces, on expected failures):
    mcsetup.py client  --root R --version V [--keep-sounds]
    mcsetup.py server  --root R --version V
    mcsetup.py argv    --root R --version V --user NAME --game-dir DIR --size WxH --server HOST:PORT [--heap 2G]
    mcsetup.py get     --root R --version V KEY          (prints one field of launch.json)
    mcsetup.py java    --root R --version V              (Java major version Mojang requires)
    mcsetup.py latest  [--snapshot]
"""
import argparse
import hashlib
import json
import os
import shutil
import sys
import urllib.error
import urllib.request
import uuid
import zipfile

MANIFEST_URL = os.environ.get(
    "MCCAM_MANIFEST_URL", "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
)
ASSET_URL = os.environ.get("MCCAM_ASSET_URL", "https://resources.download.minecraft.net")
TIMEOUT = 60
OS_NAME = "linux"
ARCH = "x86_64"
# Inside the container the cache root is mounted at /mc and natives go to /tmp.
CONTAINER_ROOT = "/mc"
NATIVES = "/tmp/natives"
LAUNCHER = "mc-headless-cam"


class SetupError(Exception):
    """An expected failure with a message for the user."""


# ---------------------------------------------------------------- downloads

def sha1(path):
    h = hashlib.sha1()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _open(url):
    try:
        return urllib.request.urlopen(url, timeout=TIMEOUT)
    except urllib.error.HTTPError as ex:
        raise SetupError(f"download failed: HTTP {ex.code} for {url}") from None
    except (urllib.error.URLError, OSError) as ex:
        reason = getattr(ex, "reason", ex)
        raise SetupError(f"cannot reach {url.split('/')[2]} ({reason}); check your network") from None


def fetch(url, dest, want_sha1=None):
    """Download url to dest unless dest already has the right sha1. Returns 'cached' or 'downloaded'."""
    if os.path.exists(dest) and (want_sha1 is None or sha1(dest) == want_sha1):
        return "cached"
    os.makedirs(os.path.dirname(dest) or ".", exist_ok=True)
    tmp = dest + ".part"
    try:
        with _open(url) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        if want_sha1 and sha1(tmp) != want_sha1:
            raise SetupError(f"sha1 mismatch for {url} (corrupt download or wrong file); try again")
        os.replace(tmp, dest)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)
    return "downloaded"


def fetch_json(url):
    with _open(url) as r:
        return json.load(r)


# ---------------------------------------------------------------- Mojang rules

def rule_allows(rules, os_name=OS_NAME, arch=ARCH, features=None):
    """Mojang's rule list: the last matching rule wins; no rules means allowed.

    "arch": "x86" in Mojang's rules means 32-bit x86, so it does not match x86_64.
    """
    if not rules:
        return True
    features = features or {}
    allowed = False
    for rule in rules:
        osr = rule.get("os", {})
        if "name" in osr and osr["name"] != os_name:
            continue
        if "arch" in osr and osr["arch"] != arch:
            continue
        want = rule.get("features", {})
        if any(bool(features.get(k)) != bool(v) for k, v in want.items()):
            continue
        allowed = rule.get("action") == "allow"
    return allowed


def library_wanted(lib, os_name=OS_NAME, arch=ARCH):
    """True if this library belongs on the classpath for linux x86_64."""
    if not rule_allows(lib.get("rules"), os_name, arch):
        return False
    if not lib.get("downloads", {}).get("artifact"):
        return False
    parts = lib["name"].split(":")
    if len(parts) > 3:
        classifier = parts[3]
        if "aarch" in classifier or "arm64" in classifier:
            return False
        if classifier.startswith("natives-") and classifier != f"natives-{os_name}":
            return False
        if classifier.startswith(("linux-", "osx-", "windows-")) and not classifier.startswith(f"{os_name}-"):
            return False
    return True


def asset_wanted(key, keep_sounds=False):
    """Sounds are most of the download and a silent capture does not need them. Languages
    other than en_us (built into the client jar) are skipped too. The small built-in packs
    (programmer_art, high_contrast) are kept: the client logs an error when they are missing."""
    if keep_sounds:
        return True
    return not (key.endswith(".ogg") or key.startswith("minecraft/lang/"))


# ---------------------------------------------------------------- versions

def version_json(root, version):
    path = os.path.join(root, "versions", version, f"{version}.json")
    if os.path.exists(path):
        with open(path) as f:
            return json.load(f)
    manifest = fetch_json(MANIFEST_URL)
    entry = next((v for v in manifest["versions"] if v["id"] == version), None)
    if entry is None:
        latest = manifest.get("latest", {}).get("release", "?")
        raise SetupError(f"unknown Minecraft version '{version}' (latest release is {latest}; see: mccam versions)")
    fetch(entry["url"], path, entry.get("sha1"))
    with open(path) as f:
        return json.load(f)


def latest(snapshot=False):
    manifest = fetch_json(MANIFEST_URL)
    return manifest["latest"]["snapshot" if snapshot else "release"]


def world_version(client_jar):
    """The data version the client writes into options.txt (from version.json inside the jar)."""
    try:
        with zipfile.ZipFile(client_jar) as z:
            return int(json.loads(z.read("version.json"))["world_version"])
    except (KeyError, ValueError, zipfile.BadZipFile, OSError):
        return None


def setup_client(root, version, keep_sounds=False, log=print):
    vj = version_json(root, version)
    vdir = os.path.join(root, "versions", version)
    stats = {"cached": 0, "downloaded": 0}
    classpath = []
    for lib in vj["libraries"]:
        if not library_wanted(lib):
            continue
        art = lib["downloads"]["artifact"]
        dest = os.path.join(root, "libraries", art["path"])
        stats[fetch(art["url"], dest, art["sha1"])] += 1
        classpath.append(os.path.relpath(dest, root))

    client = os.path.join(vdir, "client.jar")
    c = vj["downloads"]["client"]
    stats[fetch(c["url"], client, c["sha1"])] += 1
    classpath.append(os.path.relpath(client, root))

    ai = vj["assetIndex"]
    idx_path = os.path.join(root, "assets", "indexes", f"{ai['id']}.json")
    fetch(ai["url"], idx_path, ai["sha1"])
    with open(idx_path) as f:
        objects = json.load(f)["objects"]
    kept = 0
    for key, obj in objects.items():
        if not asset_wanted(key, keep_sounds):
            continue
        h = obj["hash"]
        stats[fetch(f"{ASSET_URL}/{h[:2]}/{h}", os.path.join(root, "assets", "objects", h[:2], h), h)] += 1
        kept += 1

    launch = {
        "version": version,
        "java": vj.get("javaVersion", {}).get("majorVersion", 21),
        "mainClass": vj["mainClass"],
        "assetIndex": ai["id"],
        "classpath": classpath,
        "worldVersion": world_version(client),
    }
    with open(os.path.join(vdir, "launch.json"), "w") as f:
        json.dump(launch, f, indent=1)
    log(f"client {version}: {len(classpath) - 1} libraries, {kept} asset objects "
        f"({stats['downloaded']} downloaded, {stats['cached']} cached), Java {launch['java']}")
    return launch


def setup_server(root, version, log=print):
    vj = version_json(root, version)
    s = vj.get("downloads", {}).get("server")
    if not s:
        raise SetupError(f"Mojang publishes no server jar for {version}")
    dest = os.path.join(root, "versions", version, "server.jar")
    state = fetch(s["url"], dest, s["sha1"])
    log(f"server {version}: {state}")
    return dest


def load_launch(root, version):
    path = os.path.join(root, "versions", version, "launch.json")
    if not os.path.exists(path):
        raise SetupError(f"client {version} is not set up yet; run: mccam setup --version {version}")
    with open(path) as f:
        return json.load(f)


# ---------------------------------------------------------------- command line

def offline_uuid(name):
    """Same UUID an offline-mode server derives for this name."""
    h = bytearray(hashlib.md5(f"OfflinePlayer:{name}".encode()).digest())
    h[6] = (h[6] & 0x0F) | 0x30
    h[8] = (h[8] & 0x3F) | 0x80
    return uuid.UUID(bytes=bytes(h)).hex


def _expand(args, values, features):
    out = []
    for a in args:
        if isinstance(a, dict):
            if not rule_allows(a.get("rules"), features=features):
                continue
            vals = a["value"] if isinstance(a["value"], list) else [a["value"]]
        else:
            vals = [a]
        for v in vals:
            for k, val in values.items():
                v = v.replace("${" + k + "}", val)
            out.append(v)
    return out


def build_argv(root, version, user, game_dir, size, server, heap="2G", extra_jvm=()):
    """The full java command (as a list) to run inside the container."""
    launch = load_launch(root, version)
    vj = version_json(root, version)
    try:
        width, height = (int(x) for x in size.lower().split("x"))
    except ValueError:
        raise SetupError(f"bad size '{size}', expected WIDTHxHEIGHT such as 1280x720") from None
    values = {
        "natives_directory": NATIVES,
        "launcher_name": LAUNCHER,
        "launcher_version": "1",
        "classpath": ":".join(f"{CONTAINER_ROOT}/{p}" for p in launch["classpath"]),
        "classpath_separator": ":",
        "library_directory": f"{CONTAINER_ROOT}/libraries",
        "auth_player_name": user,
        "version_name": version,
        "game_directory": game_dir,
        "assets_root": f"{CONTAINER_ROOT}/assets",
        "assets_index_name": launch["assetIndex"],
        "auth_uuid": offline_uuid(user),
        "auth_access_token": "0",
        "clientid": "0",
        "auth_xuid": "0",
        "user_type": "legacy",
        "version_type": "release",
        "resolution_width": str(width),
        "resolution_height": str(height),
        "quickPlayMultiplayer": server,
    }
    features = {"has_custom_resolution": True, "is_quick_play_multiplayer": True}
    args = vj.get("arguments", {})
    jvm = [f"-Xmx{heap}", "-Duser.home=/tmp", *extra_jvm] + _expand(args.get("jvm", []), values, features)
    game = _expand(args.get("game", []), values, features)
    return ["java", *jvm, launch["mainClass"], *game]


# ---------------------------------------------------------------- main

def main(argv=None):
    p = argparse.ArgumentParser(prog="mcsetup.py")
    sub = p.add_subparsers(dest="cmd", required=True)
    for name in ("client", "server", "argv", "get", "java"):
        s = sub.add_parser(name)
        s.add_argument("--root", required=True)
        s.add_argument("--version", required=True)
        if name == "client":
            s.add_argument("--keep-sounds", action="store_true")
        if name == "argv":
            s.add_argument("--user", required=True)
            s.add_argument("--game-dir", required=True)
            s.add_argument("--size", default="1280x720")
            s.add_argument("--server", required=True)
            s.add_argument("--heap", default="2G")
        if name == "get":
            s.add_argument("key")
    s = sub.add_parser("latest")
    s.add_argument("--snapshot", action="store_true")
    a = p.parse_args(argv)
    try:
        if a.cmd == "client":
            setup_client(a.root, a.version, a.keep_sounds)
        elif a.cmd == "server":
            setup_server(a.root, a.version)
        elif a.cmd == "argv":
            cmd = build_argv(a.root, a.version, a.user, a.game_dir, a.size, a.server, a.heap)
            sys.stdout.write("\0".join(cmd) + "\0")
        elif a.cmd == "get":
            print(load_launch(a.root, a.version)[a.key])
        elif a.cmd == "java":
            print(version_json(a.root, a.version).get("javaVersion", {}).get("majorVersion", 21))
        elif a.cmd == "latest":
            print(latest(a.snapshot))
    except SetupError as ex:
        print(f"mccam: {ex}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
