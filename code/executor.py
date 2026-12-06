
import os
import sys
import signal
import tempfile

from redirections import close_redirection_fds, open_redirection_fds
from shell_builtins import run_output_builtin

def _empty_result(status=1):
    return {
        "status": status,
        "pid": None,
        "pids": []
    }


def _normalize_command(command):
    if isinstance(command, dict):
        return command

    return {
        "args": command,
        "stdin": None,
        "stdout": None,
        "stderr": None,
        "append": False
    }


def _apply_redirections(data):
    opened_fds = open_redirection_fds(data)
    try:
        for target_fd, fd in opened_fds.items():
            os.dup2(fd, target_fd)
    finally:
        close_redirection_fds(opened_fds)


def _prepare_child():
    signal.signal(signal.SIGINT, signal.SIG_DFL)
    signal.signal(signal.SIGCHLD, signal.SIG_DFL)


def _run_child_builtin(args):
    return run_output_builtin(args)


def _execute_child(data):
    try:
        _apply_redirections(data)

        args = data["args"]

        if not args:
            os._exit(1)

        if _run_child_builtin(args):
            # Vider les buffers Python avant os._exit(), qui ne les vide pas.
            sys.stdout.flush()
            sys.stderr.flush()
            os._exit(0)

        os.execvp(args[0], args)

    except OSError as erreur:
        print(
            "Erreur lors de l'exécution :",
            erreur,
            file=sys.stderr,
            flush=True
        )
        os._exit(127)


def _wait_for_pid(pid):
    while True:
        try:
            _, status = os.waitpid(pid, 0)
            return os.waitstatus_to_exitcode(status)

        except InterruptedError:
            continue

        except KeyboardInterrupt:
            continue

        except ChildProcessError:
            return 1

        except OSError as erreur:
            print(
                "Erreur lors de l'attente :",
                erreur,
                file=sys.stderr
            )
            return 1


def execute_captured(command_runner):
    with tempfile.TemporaryFile() as output_file:
        sys.stdout.flush()
        sys.stderr.flush()

        try:
            pid = os.fork()
        except OSError as error:
            print(
                "Erreur lors de la création du processus de substitution :",
                error,
                file=sys.stderr
            )
            return "", 1

        if pid == 0:
            _prepare_child()
            status = 1

            try:
                os.dup2(output_file.fileno(), 1)
                status = int(command_runner())
            except (ValueError, OSError, IndexError) as error:
                print(
                    "Erreur dans la substitution de commande :",
                    error,
                    file=sys.stderr
                )
                status = 2
            finally:
                sys.stdout.flush()
                sys.stderr.flush()

            os._exit(status if 0 <= status <= 255 else 1)

        status = _wait_for_pid(pid)
        output_file.seek(0)
        encoding = sys.stdout.encoding or "utf-8"
        output = output_file.read().decode(encoding, errors="replace")
        return output, status


def _close_pipes(pipes):
    for read_fd, write_fd in pipes:
        for fd in (read_fd, write_fd):
            try:
                os.close(fd)
            except OSError:
                pass


def execute_command(redirection_data, background=False):
    data = _normalize_command(redirection_data)

    if not data["args"]:
        return _empty_result()

    sys.stdout.flush()
    sys.stderr.flush()

    try:
        pid = os.fork()

    except OSError as erreur:
        print(
            "Erreur lors de la création du processus :",
            erreur,
            file=sys.stderr
        )
        return _empty_result()

    if pid == 0:
        _prepare_child()
        _execute_child(data)

    if background:
        return {
            "status": 0,
            "pid": pid,
            "pids": [pid]
        }

    status = _wait_for_pid(pid)

    return {
        "status": status,
        "pid": None,
        "pids": []
    }


def execute_pipeline(commands, background=False):
    if len(commands) < 2:
        return _empty_result()

    stages = [
        _normalize_command(command)
        for command in commands
    ]

    if any(not stage["args"] for stage in stages):
        return _empty_result()

    pipes = []
    pids = []

    try:
        for _ in range(len(stages) - 1):
            pipes.append(os.pipe())

    except OSError as erreur:
        print(
            "Erreur lors de la création du pipe :",
            erreur,
            file=sys.stderr
        )
        _close_pipes(pipes)
        return _empty_result()

    sys.stdout.flush()
    sys.stderr.flush()

    try:
        for index, stage in enumerate(stages):
            pid = os.fork()

            if pid == 0:
                _prepare_child()

                try:
                    if index > 0:
                        os.dup2(pipes[index - 1][0], 0)

                    if index < len(stages) - 1:
                        os.dup2(pipes[index][1], 1)

                    _close_pipes(pipes)
                    _execute_child(stage)

                except OSError as erreur:
                    print(
                        "Erreur dans le pipeline :",
                        erreur,
                        file=sys.stderr,
                        flush=True
                    )
                    os._exit(1)

            pids.append(pid)

    except OSError as erreur:
        print(
            "Erreur lors de la création d'un processus :",
            erreur,
            file=sys.stderr
        )

        _close_pipes(pipes)

        for pid in pids:
            _wait_for_pid(pid)

        return _empty_result()

    _close_pipes(pipes)

    if background:
        return {
            "status": 0,
            "pid": pids[-1],
            "pids": pids
        }

    status = 0

    for pid in pids:
        code = _wait_for_pid(pid)

        if pid == pids[-1]:
            status = code

    return {
        "status": status,
        "pid": None,
        "pids": []
    }
