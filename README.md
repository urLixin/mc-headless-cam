<h1 align="center">mc-headless-cam</h1>

<p align="center">
  <b>A real Minecraft Java client with no monitor, in Docker: join a server, take screenshots, record video, press keys.</b><br>
  See exactly what your players see, from a script, a CI job or an AI agent.
</p>

<p align="center">
  <img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg">
  <img alt="CI" src="https://img.shields.io/badge/CI-shellcheck%20%2B%20unit%20tests-brightgreen">
  <img alt="Minecraft 1.21.11 and 26.3" src="https://img.shields.io/badge/Minecraft-1.21.11%20%7C%2026.3-62b47a">
  <img alt="Linux, Windows (WSL2), macOS" src="https://img.shields.io/badge/platform-Linux%20%7C%20Windows%20(WSL2)%20%7C%20macOS-lightgrey">
</p>

<p align="center">
  <img src="docs/images/screenshot.png" alt="Screenshot taken by mccam from a headless client" width="860">
</p>

## What is it for

Bots and renders tell you what the server *thinks* happened. A real client tells you what a
player *sees*: fog tint, entity lighting, particle size, a resource pack that failed to load,
a title that runs off the screen. `mccam` runs the unmodified client from Mojang, headless,
so you can check that from a shell.

- **Plugin and datapack authors:** record an intro, cutscene or particle effect exactly as it renders.
- **Resource pack authors:** shoot an item model in first person, third person, inventory and as an item display.
- **CI:** fail a build when a screenshot shows the error screen instead of the world.
- **AI agents:** give the agent eyes. It can run `mccam shot` and look at the picture instead of guessing.

## How it works

```
  your shell ──► bin/mccam ──► docker container "mccam-<name>"
                                 ├─ Xvfb           virtual screen (no GPU, no monitor)
                                 ├─ Mesa llvmpipe  OpenGL 4.5 in software
                                 ├─ java + client  vanilla Minecraft, offline account
                                 ├─ ffmpeg         screenshots and MP4s of the screen
                                 └─ xdotool        keys, typing, mouse
                                        │ joins
                                        ▼
                               any offline-mode server (yours, or `mccam server`)
```

`mccam setup` downloads the client from Mojang's servers into `~/.cache/mc-headless-cam`
and checks every file against the sha1 Mojang publishes. The Docker image holds only the
runtime (Java, Xvfb, Mesa, ffmpeg, xdotool); the game files are mounted in.

## Requirements

| | |
|---|---|
| OS | Linux (any distro), Windows through WSL2, macOS. See [Platforms](#platforms). |
| Tools | `bash` 4.4+, `python3` 3.8+, and Docker (Engine, Desktop, rootless) or Podman |
| Disk | about 350 MB per Minecraft version plus about 1.1 GB per Docker image (one per Java version) |
| GPU | none needed: rendering is software (llvmpipe) |
| Minecraft | no install needed; `mccam setup` downloads it |
| Server | any server with `online-mode=false` that the container can reach, or the built-in vanilla test server |

## Install

```bash
git clone https://github.com/urLixin/mc-headless-cam.git
cd mc-headless-cam
ln -s "$PWD/bin/mccam" ~/.local/bin/mccam   # or add bin/ to your PATH
mccam doctor
```

`mccam doctor` checks the machine and tells you what to fix.

### Platforms

| Platform | How |
|---|---|
| Debian, Ubuntu, Mint | `sudo apt install bash python3 docker.io` and add yourself to the `docker` group (or use Docker's own packages). |
| Fedora, RHEL, Rocky, Alma | `sudo dnf install python3 podman` works as is. Docker works too. SELinux is handled. |
| Arch, Manjaro, CachyOS, EndeavourOS | `sudo pacman -S python docker` (or `podman`). |
| openSUSE | `sudo zypper in python3 docker` (or `podman`). |
| Alpine | `apk add bash python3 docker-cli` and a Docker daemon. |
| Windows 10/11 | Install WSL2 with Ubuntu (`wsl --install`), then either Docker Desktop with WSL integration turned on, or Docker Engine inside WSL. Clone and run mccam **inside the WSL terminal**. PowerShell, cmd and Git Bash are not supported. |
| macOS | Docker Desktop, OrbStack or Colima, and a newer bash (`brew install bash`; macOS ships 3.2). Apple Silicon runs the image through Rosetta. |

mccam uses Docker when it is installed and Podman otherwise; force one with `MCCAM_DOCKER=podman`.
Rootless Docker and rootless Podman both work, and files in the cache stay owned by you.

## Quickstart

```bash
mccam setup                        # download Minecraft 1.21.11 from Mojang (~350 MB, once)
mccam build                        # build the Docker image (~1 minute, once)
mccam server start --accept-eula   # a vanilla test server in Docker
mccam launch --wait                # the headless client joins it
mccam shot world.png               # one frame of what the player sees
mccam stop && mccam server stop
```

`--accept-eula` means you accept [Mojang's EULA](https://aka.ms/MinecraftEULA) for that local
server; it will not start without it. Prefer your own server? Skip `server start` and use
`mccam launch --server localhost:25565 --wait` (see [Joining your own server](#joining-your-own-server)).

<p align="center"><img src="docs/images/demo.gif" alt="7 s recording from mccam recbg while RCON turns the camera" width="640"></p>

## Commands

Options go before positional arguments. Every option also has an environment variable.

| Command | What it does |
|---|---|
| `mccam doctor` | Check OS, Docker, Python, disk, network, setup and image |
| `mccam setup [--version V] [--keep-sounds]` | Download the client (sounds are skipped unless you ask) |
| `mccam build [--version V]` | Build `mccam-client:java<N>` for the Java version Mojang requires |
| `mccam versions` | Default, latest release and snapshot, and what is set up here |
| `mccam launch [--server ADDR] [--user NAME] [--size WxH] [--packs LIST] [--no-pack] [--wait]` | Start a client and join a server |
| `mccam shot <file.png>` | Screenshot of the virtual screen |
| `mccam rec <seconds> <file.mp4> [fps]` | Record, then save the MP4 |
| `mccam recbg <seconds> [fps]` / `mccam recwait <file.mp4>` | Record in the background while you do other things |
| `mccam key <keys...>` | Press keys (xdotool names: `F1`, `F5`, `Escape`, `e`, `ctrl+a`, `F3+t`) |
| `mccam type <text>` | Type text into whatever is focused |
| `mccam cmd <message or /command>` | Open chat, type it, press Enter |
| `mccam xdo <xdotool args...>` | Anything else xdotool can do (`mousedown 3`, `mousemove_relative -- 200 0`) |
| `mccam log [n]` / `mccam wait <regex> [seconds]` | Tail or wait on the client log |
| `mccam status` / `mccam stop [--all]` | List mccam containers; stop one client or everything |
| `mccam server start\|stop\|rcon\|log\|wait\|status` | The optional vanilla test server |

Per-client commands take `--name NAME` (default `cam`), so several clients can run at once.

### Server addresses

| `--server` | Meaning |
|---|---|
| *(none)* | the mccam test server (`mccam server start`) |
| `server:NAME` | the mccam test server started with `--server-name NAME` |
| `container:NAME[:port]` | another Docker container on the default bridge network |
| `host[:port]` | any address; `localhost` and `127.0.0.1` are mapped to the Docker host |

### Configuration

| Option | Environment variable | Default | Meaning |
|---|---|---|---|
| `--version` | `MCCAM_VERSION` | `1.21.11` | Minecraft version |
| `--name` | `MCCAM_NAME` | `cam` | which client (container `mccam-<name>`) |
| `--user` | `MCCAM_USER` | `Camera` | player name (offline account) |
| `--size` | `MCCAM_SIZE` | `1280x720` | window and capture size |
| `--server` | `MCCAM_SERVER` | test server | where to connect |
| `--server-name` | `MCCAM_SERVER_NAME` | `main` | which test server |
| `--packs` | `MCCAM_PACKS` | | local packs to enable, e.g. `vanilla,file/dev` |
| `--no-pack` | `MCCAM_NO_PACK=1` | | decline the server's resource pack |
| `--heap` | `MCCAM_HEAP` | `2G` | client Java heap |
| `--threads` | `MCCAM_RENDER_THREADS` | `4` | llvmpipe render threads |
| `--port` | `MCCAM_PORT` | | also publish the test server on `127.0.0.1:<port>` |
| `--accept-eula` | `MCCAM_ACCEPT_EULA=1` | | you accept Mojang's EULA for the test server |
| `--keep-sounds` | | | download sounds too |
| | `MCCAM_HOME` | `~/.cache/mc-headless-cam` | where game files live |
| | `MCCAM_SETTLE` | `5` | seconds `launch --wait` waits after joining, for the first chunks |
| | `MCCAM_JOIN_TIMEOUT` | `120` | seconds `launch --wait` waits for the join |
| | `MCCAM_DEPTH` | `24` | Xvfb colour depth |
| | `MCCAM_SERVER_HEAP` | `2G` | test server Java heap |
| | `MCCAM_BUILD_NETWORK` | `host` | Docker network for `mccam build` |

## Examples

All examples are in [`examples/`](examples/) and were run against the test server.

**Screenshot in one go:** `MCCAM_ACCEPT_EULA=1 examples/screenshot.sh out.png`

**Record what a command does** (an intro, a title, a particle effect), with stills every 3 s and a contact sheet:

```bash
examples/record-command.sh out 10 'title @a title {"text":"Round 1","color":"gold"}'
```

**Item model shots** (first person, third person, inventory, item display at four angles, night):

```bash
examples/item-shots.sh out 'minecraft:trident'
```

<p align="center"><img src="docs/images/item-shots.png" alt="Contact sheet from examples/item-shots.sh" width="760"></p>

**Two clients at once**, one filming the other: `examples/two-clients.sh out`

**Hot-reload a resource pack without restarting:** put the pack folder in
`~/.cache/mc-headless-cam/games/cam/resourcepacks/dev`, launch with `--packs "vanilla,file/dev"`,
change files, then `mccam key F3+t` and take a new shot. A server pack stays on top of local packs,
so it must not contain what you are tuning.

**Hold right-click** (use an item, charge a bow): `mccam xdo mousedown 3; sleep 0.9; mccam xdo mouseup 3`

**GitHub Actions:** [`.github/workflows/ci.yml`](.github/workflows/ci.yml) runs the full end-to-end test
on `ubuntu-24.04` when started by hand with the EULA box ticked.

### Joining your own server

Any server works if it runs with `online-mode=false` (the client uses an offline account) and
the container can reach it. Recommended settings in its `server.properties`:

```properties
online-mode=false
white-list=false               # or add the camera player to the whitelist
enforce-secure-profile=false   # otherwise the offline client cannot chat or run commands
broadcast-rcon-to-ops=false    # otherwise an op sees every RCON command in chat
```

Server on the same machine: `mccam launch --server localhost:25565 --wait`.
Server in Docker: `mccam launch --server container:my-paper-server --wait`.
Run it on a network you trust: an offline-mode server lets anyone join under any name.

## Troubleshooting

| Problem | Fix |
|---|---|
| `mccam build` fails at `apt-get` with "Temporary failure resolving" | Your DNS resolver is only reachable from the host (VPN or mesh DNS). `mccam build` uses host networking by default for this reason; if you changed `MCCAM_BUILD_NETWORK`, set it back to `host`. |
| Black or "Loading terrain" frames | Software rendering needs a few seconds after joining. Use `launch --wait` (it waits `MCCAM_SETTLE` seconds more) or `sleep` before `shot`. |
| Error screen "No supported graphics backend" / "Couldn't find matching GLX visual" (26.x) | Newer clients open their window with SDL3. `mccam` sets `SDL_VIDEO_FORCE_EGL=1`, which fixes this; if you start the client yourself, set it too. Keep `MCCAM_DEPTH=24` (Xvfb refuses 32). |
| `launch --wait` says the client did not get into the world | The server kicked it, and kick reasons only show on screen: `mccam shot reason.png`. Common: whitelist on (newer servers start with `white-list=true`; the test server turns it off), version mismatch, `online-mode=true`. |
| `launch --wait` times out but the server says the player joined | The client does not write chat to its own log. `--wait` looks for `Loaded N advancements` instead; check `mccam log 80`. |
| Chat or `mccam cmd` does nothing on your server | Set `enforce-secure-profile=false`; an offline client has no chat-signing key. |
| An older version's test server will not start ("Failed to load datapacks") | Each version gets its own world under `servers/<name>/<version>`; a world saved by a newer version cannot be opened by an older one. |
| Slow, choppy video | Lower `--size` (854x480 is fine for checks), raise `--threads`, keep render distance low (the default options use 4). |
| Files in the cache owned by root | Only happens with old versions of mccam; the client and server now run as your user. |
| Stack traces about `api.minecraftservices.com` or Realms in the client log | Harmless: the container has no account and often no DNS; offline play does not need them. |
| `F1` also hides the held item | Expected in vanilla. Take first-person item shots with the HUD on. |
| Gamerule names rejected | 1.21.x and later use snake_case (`send_command_feedback`). |
| ARM (Apple Silicon, Raspberry Pi, Graviton) | The image is x86_64 and runs emulated: Docker Desktop uses Rosetta; on ARM Linux install qemu-user binfmt (`docker run --privileged --rm tonistiigi/binfmt --install amd64`). Expect lower frame rates. |
| `cannot talk to the docker daemon` | Start Docker, or add your user to the `docker` group and log in again. Podman needs no daemon or socket: mccam calls the `podman` command directly. |
| Permission denied on the cache under Fedora, RHEL or other SELinux hosts | mccam mounts the cache with `:z` when SELinux is on. If you mount it yourself, add `:z` too. |
| `server rcon` says the server has no RCON port | The server was started by an older mccam. Run `mccam server start --accept-eula` again. |

## Limitations

- Offline-mode servers only. There is no Microsoft login, by design.
- Windows runs it inside WSL2, not in PowerShell or Git Bash.
- On ARM hosts the x86_64 image runs emulated, so it is slower.
- Software rendering: fine for checks and short clips at 720p, slow for big scenes or shaders.
- No sound.
- Verified versions: **1.21.11** and **26.3** (smoke test: setup, build, join, screenshot, record, chat, two clients). Other versions may work; `mccam versions` lists what Mojang offers.

## Legal

This project contains no Mojang code or assets. `mccam setup` downloads them from Mojang's
own servers onto your machine when you run it. Use it with servers you operate, and follow
the [Minecraft EULA](https://aka.ms/MinecraftEULA). "Minecraft" is a trademark of Mojang
Synergies AB / Microsoft; this project is not affiliated with or endorsed by them.

## Related projects

- [HeadlessMC](https://github.com/3arthqu4ke/headlessmc): a command-line launcher that can run the
  client without rendering. mc-headless-cam does the opposite: it renders for real so you can see it.
- [Mineflayer](https://github.com/PrismarineJS/mineflayer): protocol bots in JavaScript, great for
  logic tests, but they do not draw anything.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md). Run the unit tests and shellcheck before opening a
pull request, and the smoke test if you touch launching or capture.

## License

[MIT](LICENSE)
