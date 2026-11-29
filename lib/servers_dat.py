#!/usr/bin/env python3
"""Write a Minecraft servers.dat with one entry.

servers.dat is uncompressed NBT: {servers: [{ip: "...", name: "...", acceptTextures: 1b}]}.
acceptTextures 1b makes the client accept the server's resource pack without a prompt;
0b makes it decline the pack by itself.

    servers_dat.py <path> <host:port> [--name NAME] [--no-pack]
"""
import argparse
import struct
import sys

TAG_END, TAG_BYTE, TAG_STRING, TAG_LIST, TAG_COMPOUND = 0, 1, 8, 9, 10


def _string(text):
    b = text.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _tag(kind, name, payload):
    return bytes([kind]) + _string(name) + payload


def encode(ip, name="mccam", accept_pack=True):
    entry = (_tag(TAG_STRING, "ip", _string(ip))
             + _tag(TAG_STRING, "name", _string(name))
             + _tag(TAG_BYTE, "acceptTextures", bytes([1 if accept_pack else 0]))
             + bytes([TAG_END]))
    servers = bytes([TAG_COMPOUND]) + struct.pack(">i", 1) + entry
    return _tag(TAG_COMPOUND, "", _tag(TAG_LIST, "servers", servers) + bytes([TAG_END]))


def write(path, ip, name="mccam", accept_pack=True):
    with open(path, "wb") as f:
        f.write(encode(ip, name, accept_pack))


def main(argv=None):
    p = argparse.ArgumentParser(prog="servers_dat.py")
    p.add_argument("path")
    p.add_argument("ip")
    p.add_argument("--name", default="mccam")
    p.add_argument("--no-pack", action="store_true")
    a = p.parse_args(argv)
    write(a.path, a.ip, a.name, not a.no_pack)
    return 0


if __name__ == "__main__":
    sys.exit(main())
