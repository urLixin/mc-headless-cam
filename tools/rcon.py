#!/usr/bin/env python3
"""Minimal Source-RCON client: rcon.py <host> <port> <password> <command> [command...]

Each command is sent on one connection and its reply printed on its own line.
Exit codes: 0 ok, 2 cannot connect, 3 auth refused.
"""
import re
import socket
import struct
import sys


def packet(req_id, kind, body):
    data = body.encode("utf-8") + b"\x00\x00"
    return struct.pack("<iii", len(data) + 8, req_id, kind) + data


def recv_exact(sock, n):
    buf = b""
    while len(buf) < n:
        chunk = sock.recv(n - len(buf))
        if not chunk:
            raise ConnectionError("connection closed")
        buf += chunk
    return buf


def read(sock):
    (length,) = struct.unpack("<i", recv_exact(sock, 4))
    data = recv_exact(sock, length)
    req_id, _kind = struct.unpack("<ii", data[:8])
    return req_id, data[8:-2].decode("utf-8", "replace")


def main():
    if len(sys.argv) < 4:
        sys.exit("usage: rcon.py <host> <port> <password> [command...]")
    host, port, password = sys.argv[1], int(sys.argv[2]), sys.argv[3]
    try:
        sock = socket.create_connection((host, port), timeout=30)
    except OSError as ex:
        print(f"rcon: connect to {host}:{port} failed: {ex}", file=sys.stderr)
        sys.exit(2)
    with sock:
        sock.sendall(packet(1, 3, password))
        req_id, _ = read(sock)
        if req_id == -1:
            print("rcon: auth refused (wrong password)", file=sys.stderr)
            sys.exit(3)
        for command in sys.argv[4:]:
            sock.sendall(packet(2, 2, command))
            _, out = read(sock)
            print(re.sub("§.", "", out))  # drop Minecraft colour codes


if __name__ == "__main__":
    main()
