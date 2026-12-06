import os
from pathlib import Path
import select
import signal
import subprocess
import sys
import tempfile
import time
import unittest

try:
    import pty
except ImportError:
    pty = None


PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENTRYPOINT = PROJECT_ROOT / "main.py"


class TestMainEntrypoint(unittest.TestCase):

    def run_shell(self, *arguments, input_text=None):
        with tempfile.TemporaryDirectory(prefix="opsh-test-") as home:
            return self.run_shell_at(
                home,
                *arguments,
                input_text=input_text
            )

    def run_shell_at(self, home, *arguments, input_text=None):
        env = os.environ.copy()
        env["HOME"] = str(home)
        env["PYTHONPYCACHEPREFIX"] = str(Path(home) / "pycache")

        return subprocess.run(
            [sys.executable, str(ENTRYPOINT), *arguments],
            cwd=home,
            env=env,
            input=input_text,
            capture_output=True,
            text=True,
            timeout=10,
            check=False,
        )

    def test_root_entrypoint_starts_interactive_shell(self):
        result = self.run_shell(input_text="osinfo\nquit\n")

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opsh>", result.stdout)
        self.assertIn(
            "Systèmes d’Exploitation -- UIR/ESIN",
            result.stdout,
        )

    def test_prompt_tracks_directory_without_printing_absolute_path(self):
        with tempfile.TemporaryDirectory(prefix="opsh-go-") as home:
            work = Path(home) / "work"
            (work / "sub").mkdir(parents=True)

            result = self.run_shell_at(
                home,
                input_text=(
                    "go work\n"
                    "say in-work\n"
                    "go sub\n"
                    "say in-sub\n"
                    "go ..\n"
                    "say parent\n"
                    "go ..\n"
                    "say root\n"
                    "quit\n"
                ),
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("opsh/work> in-work", result.stdout)
        self.assertIn("opsh/work/sub> in-sub", result.stdout)
        self.assertIn("opsh/work> parent", result.stdout)
        self.assertIn("opsh> root", result.stdout)
        self.assertNotIn(str(work), result.stdout)

    def test_root_entrypoint_runs_script(self):
        with tempfile.TemporaryDirectory(prefix="opsh-script-") as directory:
            script = Path(directory) / "entrypoint.opsh"
            script.write_text(
                'export OPSH_TEST_COUNT=0\n'
                'for name in Alice "Bob Smith"\n'
                'do\n'
                ' say Bonjour "$name"\n'
                'done\n'
                'while test "$OPSH_TEST_COUNT" -lt 2; do\n'
                ' say loop-$OPSH_TEST_COUNT\n'
                ' export OPSH_TEST_COUNT=$(expr "$OPSH_TEST_COUNT" + 1)\n'
                'done\n'
                'if test "$OPSH_TEST_COUNT" -eq 2\n'
                'then\n'
                ' say script-ok\n'
                'else\n'
                ' say script-failed\n'
                'fi\n',
                encoding="utf-8"
            )

            result = self.run_shell(str(script))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Bonjour Alice", result.stdout)
        self.assertIn("Bonjour Bob Smith", result.stdout)
        self.assertIn("loop-0", result.stdout)
        self.assertIn("loop-1", result.stdout)
        self.assertIn("script-ok", result.stdout)

    def test_while_script_reexpands_variable_after_arithmetic_assignment(self):
        with tempfile.TemporaryDirectory(prefix="opsh-while-") as directory:
            script = Path(directory) / "while.opsh"
            script.write_text(
                "export COMPTEUR=1\n"
                "\n"
                "while test $COMPTEUR -le 3\n"
                "do\n"
                "    say $COMPTEUR\n"
                "    export COMPTEUR=$((COMPTEUR + 1))\n"
                "done\n",
                encoding="utf-8",
            )

            result = self.run_shell(str(script))

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.splitlines(), ["1", "2", "3"])
        self.assertEqual(result.stderr, "")

    def test_single_quoted_expansion_remains_literal(self):
        result = self.run_shell(
            input_text=(
                "export OPSH_TEST_Q=visible\n"
                "say '$OPSH_TEST_Q'\n"
                'say "$OPSH_TEST_Q"\n'
                "quit\n"
            )
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("$OPSH_TEST_Q", result.stdout)
        self.assertIn("visible", result.stdout)

    def test_alias_is_available_inside_command_substitution(self):
        result = self.run_shell(
            input_text=(
                "newfile substitution_marker.txt\n"
                "say $(list)\n"
                "say `list`\n"
                "quit\n"
            )
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("substitution_marker.txt", result.stdout)

    def test_append_input_redirection_and_pipeline_work_together(self):
        result = self.run_shell(
            input_text=(
                "say first > output.txt\n"
                "say second >> output.txt\n"
                "show < output.txt -> wc -l\n"
                "quit\n"
            )
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("2\nopsh>", result.stdout)

    def test_builtin_output_matches_in_pipeline(self):
        result = self.run_shell(
            input_text="info -> wc -l\nquit\n"
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("16\nopsh>", result.stdout)

    def test_builtin_redirection_restores_shell_stdout(self):
        with tempfile.TemporaryDirectory(prefix="opsh-redirection-") as home:
            result = self.run_shell_at(
                home,
                input_text=(
                    "say redirected > output.txt\n"
                    "say restored\n"
                    "quit\n"
                )
            )
            output_file = Path(home) / "output.txt"
            self.assertEqual(
                output_file.read_text(encoding="utf-8"),
                "redirected\n"
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("restored", result.stdout)

    def test_background_child_is_reaped(self):
        result = self.run_shell(
            input_text=(
                "sleep 0.05 &\n"
                "sleep 0.15\n"
                "quit\n"
            )
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Processus", result.stdout)
        self.assertIn("code : 0", result.stdout)

    @unittest.skipUnless(pty is not None, "requires a POSIX pseudo-terminal")
    def test_background_completion_is_reported_while_prompt_is_idle(self):
        with tempfile.TemporaryDirectory(prefix="opsh-background-pty-") as home:
            env = os.environ.copy()
            env["HOME"] = home
            env["PYTHONPYCACHEPREFIX"] = str(Path(home) / "pycache")
            master_fd, slave_fd = pty.openpty()
            process = subprocess.Popen(
                [sys.executable, str(ENTRYPOINT)],
                cwd=home,
                env=env,
                stdin=slave_fd,
                stdout=slave_fd,
                stderr=slave_fd,
                start_new_session=True,
                close_fds=True,
            )
            os.close(slave_fd)

            def read_until(marker, timeout):
                output = bytearray()
                deadline = time.monotonic() + timeout
                while marker not in output and time.monotonic() < deadline:
                    ready, _, _ = select.select(
                        [master_fd],
                        [],
                        [],
                        max(0, deadline - time.monotonic()),
                    )
                    if ready:
                        try:
                            output.extend(os.read(master_fd, 4096))
                        except OSError:
                            break
                return bytes(output)

            try:
                startup = read_until(b"opsh> ", 3)
                self.assertIn(b"opsh> ", startup)

                os.write(master_fd, b"sleep 0.2 &\n")
                launched = read_until(b"opsh> ", 3)
                self.assertIn(b"Processus lanc", launched)

                notification = read_until(b"code : 0", 3)
                self.assertIn(b"code : 0", notification)

                os.write(master_fd, b"quit\n")
                ending = read_until(b"Au revoir", 3)
                self.assertIn(b"Au revoir", ending)
                self.assertEqual(process.wait(timeout=3), 0)
            finally:
                if process.poll() is None:
                    os.killpg(process.pid, signal.SIGTERM)
                    process.wait(timeout=3)
                os.close(master_fd)

    def test_root_shell_builtins_compatibility_import(self):
        with tempfile.TemporaryDirectory(prefix="opsh-test-") as home:
            env = os.environ.copy()
            env["HOME"] = home
            env["PYTHONPYCACHEPREFIX"] = str(Path(home) / "pycache")

            result = subprocess.run(
                [
                    sys.executable,
                    "-c",
                    "from shell_builtins import osinfo; osinfo()",
                ],
                cwd=PROJECT_ROOT,
                env=env,
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("UIR/ESIN", result.stdout)


if __name__ == "__main__":
    unittest.main()
