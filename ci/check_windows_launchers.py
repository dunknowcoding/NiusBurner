"""Regression test for native Windows Arduino launcher dispatch."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ARDUINO = Path(__file__).resolve().parents[1] / "niusburner" / "arduino"
PLATFORMS = ("mcs51", "pic16", "pic18", "pic24")


class HostLauncherTest(unittest.TestCase):
    def test_all_platforms_use_the_same_launcher(self):
        launchers = [(ARDUINO / p / "tools" / "nb_host.bat").read_bytes()
                     for p in PLATFORMS]
        self.assertTrue(all(launcher == launchers[0] for launcher in launchers))

    @unittest.skipUnless(os.name == "nt", "requires native cmd.exe")
    def test_exit_codes_and_literal_arguments(self):
        # Spaces and ! exercise argument/path handling with delayed expansion.
        with tempfile.TemporaryDirectory(prefix="NiusBurner ! ") as folder:
            fixture = Path(folder)
            shutil.copyfile(ARDUINO / "mcs51" / "tools" / "nb_host.bat",
                            fixture / "nb_host.bat")
            (fixture / "nb_host.py").write_text(
                "import sys\n"
                "assert sys.argv[2:] == ['sample ! literal'], repr(sys.argv)\n"
                "raise SystemExit(int(sys.argv[1]))\n", encoding="ascii")
            configured = fixture / "python.path"
            comspec = os.environ["COMSPEC"]
            env = dict(os.environ, ERRORLEVEL="243", NB_PY="bad-python.exe")

            def run(code, run_env=env):
                # The Windows argv serializer uses C-runtime quoting. cmd.exe
                # interprets its /c payload differently, so pass it verbatim;
                # /s strips the payload's outer quotes, not the argument's.
                command = (
                    f'"{comspec}" /d /v:off /s /c '
                    f'"nb_host.bat {code} "sample ! literal""'
                )
                return subprocess.run(
                    command, executable=comspec, cwd=fixture, env=run_env,
                    capture_output=True, text=True, timeout=30, check=False)

            def assert_roundtrip(run_env=env):
                for code in (0, 37):
                    with self.subTest(code=code):
                        result = run(code, run_env)
                        self.assertEqual(result.returncode, code, result.stderr)

            configured.write_text(sys.executable + "\n", encoding="mbcs")
            assert_roundtrip()
            configured.write_text("", encoding="ascii")
            self.assertEqual(run(0).returncode, 1)
            configured.unlink()

            # Test the python fallback with no Python launcher on PATH.
            sysdir = str(Path(os.environ["SystemRoot"]) / "System32")
            fallback = dict(env, PATH=os.pathsep.join(
                [str(Path(sys.executable).parent), sysdir]))
            self.assertIsNone(shutil.which("py", path=fallback["PATH"]))
            assert_roundtrip(fallback)

            # Not every Python distribution ships py.exe.
            if shutil.which("py", path=env.get("PATH")):
                assert_roundtrip()


if __name__ == "__main__":
    unittest.main()
