# Changelog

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
