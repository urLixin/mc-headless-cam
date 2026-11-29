# Changelog

## 0.2.0 (2026-11-29)

Runs on more systems.

- Podman support: used when Docker is not installed, or with `MCCAM_DOCKER=podman`. Rootless
  Podman and rootless Docker keep cache files owned by you.
- SELinux hosts (Fedora, RHEL): the cache is mounted with `:z`.
- Windows through WSL2 and macOS (Docker Desktop, OrbStack, Colima) documented; ARM hosts run
  the x86_64 image emulated (`--platform linux/amd64`).
- RCON uses a port published on 127.0.0.1, so it works where container addresses are not
  reachable from the host (Docker Desktop, rootless Podman). Restart test servers started by 0.1.0.
- The host side needs only bash 4.4+, python3, coreutils, grep and sed: no GNU-only flags,
  no `awk` or `sed -i`. `mccam doctor` checks for them and explains WSL2, macOS and ARM.
- CI runs the unit tests on Alpine, Debian, Ubuntu, Fedora, Arch, openSUSE and macOS.
- Verified end to end on Alpine 3.22, Debian 13, Ubuntu 24.04, Fedora 43, Arch and
  openSUSE Tumbleweed (Docker), and with rootless Podman 6.

## 0.1.0 (2026-11-29)

First public release.

- `mccam` CLI: `doctor`, `setup`, `build`, `launch`, `shot`, `rec`, `recbg`, `recwait`,
  `key`, `type`, `cmd`, `xdo`, `log`, `wait`, `status`, `stop`, `versions`.
- Client assembled from Mojang's servers only, every file sha1-checked; launch arguments and
  Java version read from Mojang's version JSON, so new versions need no code change.
- Docker runtime per Java version (`mccam-client:java21`, `mccam-client:java25`): Xvfb, Mesa
  llvmpipe, ffmpeg, xdotool. Client and server run as the calling user.
- Optional vanilla test server (`mccam server`) with RCON, one world per version.
- Several clients at once (`--name`), resource pack accept/decline, local packs with hot reload.
- Examples: screenshot, record a command, item model shots, two clients.
- Tests: unit tests (no network, no Docker), shellcheck, and an end-to-end smoke test.
- Verified: Minecraft 1.21.11 (Java 21) and 26.3 (Java 25, SDL3 window via EGL).
