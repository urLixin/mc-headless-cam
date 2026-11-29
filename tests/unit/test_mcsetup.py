"""Unit tests for lib/mcsetup.py: no network, no Docker."""
import hashlib
import http.server
import json
import os
import shutil
import sys
import tempfile
import threading
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "lib"))
import mcsetup  # noqa: E402

FIXTURE = os.path.join(HERE, "..", "fixtures", "version.json")


def load_fixture():
    with open(FIXTURE) as f:
        return json.load(f)


class Rules(unittest.TestCase):
    def test_no_rules_is_allowed(self):
        self.assertTrue(mcsetup.rule_allows(None))
        self.assertTrue(mcsetup.rule_allows([]))

    def test_os_name(self):
        self.assertFalse(mcsetup.rule_allows([{"action": "allow", "os": {"name": "osx"}}]))
        self.assertTrue(mcsetup.rule_allows([{"action": "allow", "os": {"name": "linux"}}]))

    def test_last_matching_rule_wins(self):
        rules = [{"action": "allow"}, {"action": "disallow", "os": {"name": "linux"}}]
        self.assertFalse(mcsetup.rule_allows(rules))
        self.assertTrue(mcsetup.rule_allows(rules, os_name="windows"))

    def test_mojang_x86_means_32_bit(self):
        self.assertFalse(mcsetup.rule_allows([{"action": "allow", "os": {"arch": "x86"}}]))

    def test_features(self):
        demo = [{"action": "allow", "features": {"is_demo_user": True}}]
        self.assertFalse(mcsetup.rule_allows(demo, features={}))
        self.assertTrue(mcsetup.rule_allows(demo, features={"is_demo_user": True}))


class Libraries(unittest.TestCase):
    def test_classpath_selection_for_linux_x86_64(self):
        wanted = [lib["name"] for lib in load_fixture()["libraries"] if mcsetup.library_wanted(lib)]
        self.assertEqual(wanted, [
            "com.example:plain:1.0",
            "com.example:not-on-mac:1.0",
            "org.lwjgl:lwjgl:3.3.3:natives-linux",
            "io.netty:netty-epoll:4.2:linux-x86_64",
        ])


class Assets(unittest.TestCase):
    def test_sounds_and_languages_are_skipped(self):
        self.assertFalse(mcsetup.asset_wanted("minecraft/sounds/ambient/cave/cave1.ogg"))
        self.assertFalse(mcsetup.asset_wanted("minecraft/lang/de_de.json"))
        self.assertTrue(mcsetup.asset_wanted("minecraft/resourcepacks/programmer_art.zip"))
        self.assertTrue(mcsetup.asset_wanted("minecraft/sounds.json"))
        self.assertTrue(mcsetup.asset_wanted("icons/icon_32x32.png"))

    def test_keep_sounds(self):
        self.assertTrue(mcsetup.asset_wanted("minecraft/sounds/x.ogg", keep_sounds=True))


class OfflineUuid(unittest.TestCase):
    def test_matches_the_server_derivation(self):
        # Offline-mode servers use UUID v3 of "OfflinePlayer:<name>"; "Notch" is a known value.
        self.assertEqual(mcsetup.offline_uuid("Notch"), "b50ad385829d3141a2167e7d7539ba7f")

    def test_differs_per_name(self):
        self.assertNotEqual(mcsetup.offline_uuid("Camera"), mcsetup.offline_uuid("Watcher"))


class Argv(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp()
        vdir = os.path.join(self.root, "versions", "1.99.0")
        os.makedirs(vdir)
        shutil.copy(FIXTURE, os.path.join(vdir, "1.99.0.json"))
        with open(os.path.join(vdir, "launch.json"), "w") as f:
            json.dump({"version": "1.99.0", "java": 21, "mainClass": "net.minecraft.client.main.Main",
                       "assetIndex": "99", "classpath": ["libraries/a.jar", "versions/1.99.0/client.jar"]}, f)

    def tearDown(self):
        shutil.rmtree(self.root)

    def argv(self, **kw):
        args = dict(user="Camera", game_dir="/mc/games/cam", size="854x480", server="10.0.0.5:25565")
        args.update(kw)
        return mcsetup.build_argv(self.root, "1.99.0", **args)

    def test_full_command(self):
        cmd = self.argv()
        self.assertEqual(cmd[0], "java")
        self.assertIn("-Xmx2G", cmd)
        self.assertIn("-Djava.library.path=/tmp/natives", cmd)
        self.assertEqual(cmd[cmd.index("-cp") + 1], "/mc/libraries/a.jar:/mc/versions/1.99.0/client.jar")
        main = cmd.index("net.minecraft.client.main.Main")
        game = cmd[main + 1:]
        self.assertEqual(game[game.index("--username") + 1], "Camera")
        self.assertEqual(game[game.index("--width") + 1], "854")
        self.assertEqual(game[game.index("--height") + 1], "480")
        self.assertEqual(game[game.index("--quickPlayMultiplayer") + 1], "10.0.0.5:25565")
        self.assertNotIn("--demo", cmd)
        self.assertNotIn("-XstartOnFirstThread", cmd)
        self.assertNotIn("-Xss1M", cmd)
        self.assertFalse([a for a in cmd if "${" in a], "every placeholder is filled")

    def test_bad_size(self):
        with self.assertRaises(mcsetup.SetupError):
            self.argv(size="big")

    def test_not_set_up(self):
        with self.assertRaises(mcsetup.SetupError) as ctx:
            mcsetup.load_launch(self.root, "1.0.0")
        self.assertIn("mccam setup --version 1.0.0", str(ctx.exception))


class Fetch(unittest.TestCase):
    """Downloads against a local HTTP server: sha1 check, cache hit, no partial files."""

    @classmethod
    def setUpClass(cls):
        cls.www = tempfile.mkdtemp()
        with open(os.path.join(cls.www, "good.bin"), "wb") as f:
            f.write(b"hello mccam")

        class Quiet(http.server.SimpleHTTPRequestHandler):
            def __init__(self, *a, **kw):
                super().__init__(*a, directory=cls.www, **kw)

            def log_message(self, *a):
                pass

        cls.httpd = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Quiet)
        threading.Thread(target=cls.httpd.serve_forever, daemon=True).start()
        cls.base = f"http://127.0.0.1:{cls.httpd.server_address[1]}"

    @classmethod
    def tearDownClass(cls):
        cls.httpd.shutdown()
        cls.httpd.server_close()
        shutil.rmtree(cls.www)

    def setUp(self):
        self.out = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.out)

    def test_download_then_cache(self):
        dest = os.path.join(self.out, "a", "good.bin")
        good = hashlib.sha1(b"hello mccam").hexdigest()
        self.assertEqual(mcsetup.fetch(f"{self.base}/good.bin", dest, good), "downloaded")
        self.assertEqual(mcsetup.fetch(f"{self.base}/good.bin", dest, good), "cached")

    def test_sha1_mismatch_leaves_nothing(self):
        dest = os.path.join(self.out, "bad.bin")
        with self.assertRaises(mcsetup.SetupError):
            mcsetup.fetch(f"{self.base}/good.bin", dest, "0" * 40)
        self.assertEqual(os.listdir(self.out), [])

    def test_http_404_is_a_clean_error(self):
        with self.assertRaises(mcsetup.SetupError) as ctx:
            mcsetup.fetch(f"{self.base}/missing.bin", os.path.join(self.out, "m.bin"))
        self.assertIn("HTTP 404", str(ctx.exception))

    def test_unreachable_host_is_a_clean_error(self):
        with self.assertRaises(mcsetup.SetupError) as ctx:
            mcsetup.fetch("http://127.0.0.1:9/x", os.path.join(self.out, "x"))
        self.assertIn("check your network", str(ctx.exception))

    def test_unknown_version(self):
        manifest = {"latest": {"release": "1.99.0"}, "versions": [{"id": "1.99.0", "url": "x"}]}
        with open(os.path.join(self.www, "manifest.json"), "w") as f:
            json.dump(manifest, f)
        old = mcsetup.MANIFEST_URL
        mcsetup.MANIFEST_URL = f"{self.base}/manifest.json"
        try:
            with self.assertRaises(mcsetup.SetupError) as ctx:
                mcsetup.version_json(self.out, "0.0.1")
            self.assertIn("unknown Minecraft version '0.0.1'", str(ctx.exception))
            self.assertIn("1.99.0", str(ctx.exception))
        finally:
            mcsetup.MANIFEST_URL = old


if __name__ == "__main__":
    unittest.main()
