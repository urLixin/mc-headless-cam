"""bin/mccam argument handling and error messages. No Docker needed: every case here must
fail (or answer) before mccam would talk to Docker."""
import os
import shutil
import subprocess
import tempfile
import unittest

MCCAM = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "bin", "mccam")


def run(*args, env=None):
    e = dict(os.environ, MCCAM_HOME=tempfile.gettempdir() + "/mccam-unit-none")
    e.update(env or {})
    p = subprocess.run([MCCAM, *args], capture_output=True, text=True, env=e, timeout=30)
    return p.returncode, p.stdout + p.stderr


class Cli(unittest.TestCase):
    def test_help(self):
        code, out = run("help")
        self.assertEqual(code, 0)
        self.assertIn("mccam launch", out)

    def test_no_arguments(self):
        code, out = run()
        self.assertEqual(code, 2)
        self.assertIn("mccam doctor", out)

    def test_unknown_command(self):
        code, out = run("explode")
        self.assertEqual(code, 2)
        self.assertIn("unknown command 'explode'", out)

    def test_unknown_option(self):
        code, out = run("launch", "--colour", "red")
        self.assertEqual(code, 1)
        self.assertIn("unknown option '--colour'", out)

    def test_option_needs_value(self):
        code, out = run("launch", "--size")
        self.assertNotEqual(code, 0)
        self.assertIn("--size needs a value", out)

    def test_missing_arguments(self):
        for args, usage in [(("shot",), "mccam shot <file.png>"),
                            (("rec", "5"), "mccam rec <seconds>"),
                            (("wait",), "mccam wait <regex>"),
                            (("cmd",), "mccam cmd <chat"),
                            (("server", "explode"), "mccam server start|stop")]:
            code, out = run(*args)
            self.assertEqual(code, 1, args)
            self.assertIn(usage, out, args)

    def test_numbers_are_checked(self):
        code, out = run("rec", "five", "x.mp4")
        self.assertEqual(code, 1)
        self.assertIn("seconds must be a whole number", out)

    def test_server_needs_eula_flag(self):
        code, out = run("server", "start")
        self.assertEqual(code, 1)
        self.assertIn("--accept-eula", out)

    def test_bad_names_and_sizes(self):
        fake_docker = tempfile.mkdtemp()
        with open(os.path.join(fake_docker, "docker"), "w") as f:
            f.write("#!/bin/sh\nexit 0\n")
        os.chmod(os.path.join(fake_docker, "docker"), 0o755)
        env = {"PATH": fake_docker + os.pathsep + os.environ["PATH"]}
        for args, message in [(("launch", "--name", "Bad Name"), "bad name 'Bad Name'"),
                              (("launch", "--user", "x"), "bad player name 'x'"),
                              (("launch", "--size", "huge"), "bad size 'huge'")]:
            code, out = run(*args, env=env)
            self.assertEqual(code, 1, args)
            self.assertIn(message, out, args)

    def test_no_docker_is_one_clear_line(self):
        # A PATH with the basic tools but no docker.
        bare = tempfile.mkdtemp()
        for tool in ("dirname", "readlink", "sed", "awk", "grep", "id", "cat"):
            src = subprocess.run(["sh", "-c", f"command -v {tool}"], capture_output=True, text=True).stdout.strip()
            if src:
                os.symlink(src, os.path.join(bare, tool))
        env = {"PATH": bare, "HOME": tempfile.gettempdir()}
        # The bash on PATH, not /bin/bash: macOS ships bash 3.2 there, mccam needs 4.4.
        p = subprocess.run([shutil.which("bash"), MCCAM, "status"], capture_output=True, text=True, env=env, timeout=30)
        self.assertEqual(p.returncode, 1)
        self.assertIn("docker not found", p.stderr)
        self.assertEqual(len(p.stderr.strip().splitlines()), 1)

    def test_client_not_running(self):
        fake = tempfile.mkdtemp()
        with open(os.path.join(fake, "docker"), "w") as f:
            f.write('#!/bin/sh\ncase "$1" in info) exit 0;; inspect) exit 1;; esac\nexit 0\n')
        os.chmod(os.path.join(fake, "docker"), 0o755)
        code, out = run("shot", "x.png", env={"PATH": fake + os.pathsep + os.environ["PATH"]})
        self.assertEqual(code, 1)
        self.assertIn("client 'cam' is not running", out)


if __name__ == "__main__":
    unittest.main()
