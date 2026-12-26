import io
import unittest
from unittest.mock import patch

import academy_python


class FakeDockerProcess:
    def __init__(self, stdout="", stderr=""):
        self.stdin = io.StringIO()
        self.stdout = io.StringIO(stdout)
        self.stderr = io.StringIO(stderr)
        self.returncode = None

    def poll(self):
        return self.returncode

    def kill(self):
        self.returncode = -9

    def wait(self, timeout=None):
        return self.returncode


class AcademyPythonRunnerTests(unittest.TestCase):
    def test_rejects_empty_or_oversized_source_before_running(self):
        with self.assertRaises(ValueError):
            academy_python.run_student_code("  ")
        with self.assertRaises(ValueError):
            academy_python.run_student_code("x = 1\n" * 1000)

    @patch("academy_python._docker_binary", return_value=None)
    def test_never_falls_back_to_host_python(self, _):
        with self.assertRaisesRegex(RuntimeError, "Docker is required"):
            academy_python.run_student_code("print('hello')")

    def test_container_command_has_required_isolation(self):
        command = academy_python._WRAPPER
        self.assertIn("RLIMIT_CPU", command)
        self.assertIn("sys.addaudithook", command)
        self.assertIn("socket.", command)
        self.assertIn("subprocess.", command)
        self.assertIn("os.fork", command)
        self.assertIn("os.posix_spawn", command)
        self.assertNotIn("ctypes.", command)
        self.assertIn("class LimitedWriter:", command)
        self.assertIn("out = LimitedWriter()", command)
        self.assertIn("err = LimitedWriter()", command)
        self.assertIn("sys.stdout = out", command)
        self.assertIn("sys.stderr = err", command)
        source = open(academy_python.__file__, encoding="utf-8").read()
        for flag in (
            '"--network", "none"',
            '"--read-only"',
            '"--cap-drop", "ALL"',
            '"--pids-limit", "32"',
            '"--memory", "768m"',
            '"--cpus", "1"',
            '"--user", "65534:65534"',
            '"--name", container_name',
        ):
            self.assertIn(flag, source)

    def test_output_is_bounded(self):
        self.assertEqual(academy_python.MAX_OUTPUT, 12000)
        self.assertEqual(academy_python.MAX_SECONDS, 20)
        self.assertEqual(academy_python.DEFAULT_IMAGE, "workspacegoks-academy-python:3.12")
        source = open(academy_python.__file__, encoding="utf-8").read()
        self.assertIn("MPLBACKEND=Agg", source)
        self.assertIn("MPLCONFIGDIR=/tmp/matplotlib", source)
        self.assertIn("OPENBLAS_NUM_THREADS=1", source)

    @patch("academy_python.runner_status", return_value={"available": True})
    @patch("academy_python._docker_binary", return_value="docker")
    @patch("academy_python.subprocess.run")
    @patch("academy_python.subprocess.Popen")
    @patch("academy_python.MAX_SECONDS", 0)
    def test_timeout_kills_and_removes_named_container(
        self, popen, cleanup, _docker, _status
    ):
        fake = FakeDockerProcess()
        popen.return_value = fake

        with self.assertRaisesRegex(TimeoutError, "20-second execution limit"):
            academy_python.run_student_code("while True: pass")

        command = popen.call_args.args[0]
        name = command[command.index("--name") + 1]
        self.assertTrue(name.startswith("goks-academy-"))
        cleanup.assert_called_once()
        self.assertEqual(cleanup.call_args.args[0], ["docker", "rm", "--force", name])

    @patch("academy_python.runner_status", return_value={"available": True})
    @patch("academy_python._docker_binary", return_value="docker")
    @patch("academy_python.subprocess.run")
    @patch("academy_python.subprocess.Popen")
    def test_large_direct_output_is_stopped_and_bounded(
        self, popen, cleanup, _docker, _status
    ):
        fake = FakeDockerProcess(stdout="x" * (academy_python.MAX_OUTPUT + 5000))
        popen.return_value = fake

        result = academy_python.run_student_code("print('hello')")

        self.assertEqual(len(result["stdout"]), academy_python.MAX_OUTPUT)
        self.assertTrue(result["truncated"])
        self.assertEqual(fake.returncode, -9)
        cleanup.assert_called_once()

    def test_data_science_image_contains_reviewed_learning_packages(self):
        from pathlib import Path
        root = Path(__file__).resolve().parents[1]
        dockerfile = (root / "docker" / "academy-python" / "Dockerfile").read_text(encoding="utf-8")
        requirements = (root / "docker" / "academy-python" / "requirements.txt").read_text(encoding="utf-8")
        for package in ("numpy", "pandas", "scipy", "matplotlib", "scikit-learn"):
            with self.subTest(package=package):
                self.assertIn(package, requirements)
                self.assertIn("requirements.txt", dockerfile)


if __name__ == "__main__":
    unittest.main()


class PythonInterpreterFlagsTests(unittest.TestCase):
    def test_isolated_mode_keeps_installed_science_packages_available(self):
        source = open(academy_python.__file__, encoding="utf-8").read()
        self.assertIn('"python", "-I", "-c", _WRAPPER', source)
        self.assertNotIn('"python", "-I", "-S", "-c", _WRAPPER', source)
