# Contributing

Thanks for helping. Bug reports, fixes and new examples are all welcome.

## Before you open a pull request

```bash
shellcheck bin/mccam examples/*.sh tests/*.sh tools/*.sh
python3 -m unittest discover -s tests/unit -v
```

Both must pass; CI runs them on every push. If your change touches launching, capture or
input, also run the end-to-end test on a Linux x86_64 machine with Docker:

```bash
MCCAM_SMOKE=1 MCCAM_ACCEPT_EULA=1 tests/smoke.sh 1.21.11
```

`MCCAM_ACCEPT_EULA=1` means you accept [Mojang's EULA](https://aka.ms/MinecraftEULA) for the
local test server. Say in the pull request which Minecraft versions you ran it against.

## Ground rules

- Never commit Minecraft files (jars, assets, libraries, worlds). Everything Mojang makes is
  downloaded on the user's machine by `mccam setup`.
- Nothing that logs in to, or works around, online-mode authentication. This tool joins
  servers you run, in offline mode.
- Keep `bin/mccam` dependency-free beyond bash, Python 3 and Docker.
- Errors the user can hit should be one line that says what to do, not a stack trace.
- New Minecraft version broke something? Add what you found to the Troubleshooting section of
  the README, with the exact log line.

## Reporting a bug

Include `mccam doctor` output, the Minecraft version, the command you ran, and the end of
`mccam log 80` (the client log). Check the log for your server address or names first.
