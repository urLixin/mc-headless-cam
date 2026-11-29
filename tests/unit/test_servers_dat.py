"""Unit tests for lib/servers_dat.py: write the file, read it back with a tiny NBT reader."""
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "lib"))
import servers_dat  # noqa: E402


def read_nbt(data):
    """Just enough NBT (byte, string, list, compound) to check what servers_dat writes."""
    pos = 0

    def u8():
        nonlocal pos
        pos += 1
        return data[pos - 1]

    def string():
        nonlocal pos
        (n,) = struct.unpack(">H", data[pos:pos + 2])
        pos += 2 + n
        return data[pos - n:pos].decode("utf-8")

    def payload(kind):
        nonlocal pos
        if kind == 1:
            return u8()
        if kind == 8:
            return string()
        if kind == 9:
            item = u8()
            (n,) = struct.unpack(">i", data[pos:pos + 4])
            pos += 4
            return [payload(item) for _ in range(n)]
        if kind == 10:
            out = {}
            while True:
                k = u8()
                if k == 0:
                    return out
                name = string()  # Python evaluates the right side first, so read the name here
                out[name] = payload(k)
        raise ValueError(f"unexpected tag {kind}")

    assert u8() == 10
    string()  # root name
    root = payload(10)
    assert pos == len(data), "no trailing bytes"
    return root


class ServersDat(unittest.TestCase):
    def test_accepts_pack_by_default(self):
        root = read_nbt(servers_dat.encode("172.17.0.2:25565"))
        self.assertEqual(root, {"servers": [{"ip": "172.17.0.2:25565", "name": "mccam", "acceptTextures": 1}]})

    def test_no_pack(self):
        root = read_nbt(servers_dat.encode("host.docker.internal:25570", name="test", accept_pack=False))
        self.assertEqual(root["servers"][0], {"ip": "host.docker.internal:25570", "name": "test", "acceptTextures": 0})

    def test_unicode_name(self):
        root = read_nbt(servers_dat.encode("a:1", name="Würfel"))
        self.assertEqual(root["servers"][0]["name"], "Würfel")

    def test_cli_writes_file(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "servers.dat")
            self.assertEqual(servers_dat.main([path, "10.0.0.1:25565", "--no-pack"]), 0)
            with open(path, "rb") as f:
                self.assertEqual(read_nbt(f.read())["servers"][0]["acceptTextures"], 0)


if __name__ == "__main__":
    unittest.main()
