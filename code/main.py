import os
import sys
import glob
import readline
import atexit

# Chemin des modules du dossier code/
CODE_DIR = os.path.dirname(os.path.abspath(__file__))
PROMPT_BASE_DIRECTORY = os.path.abspath(os.getcwd())

if CODE_DIR not in sys.path:
    sys.path.insert(0, CODE_DIR)

from parser import QuotedOperator, parse_command
from redirections import (
    close_redirection_fds,
    open_redirection_fds,
    parse_redirections,
)
from expansions import expand_arguments
from executor import execute_captured, execute_command, execute_pipeline

from shell_builtins import go, run_output_builtin

from variables import export_variable, set_last_status, set_last_pid, get_last_status

from signals import (
    setup_signals,
    reap_background_processes,
    register_background_pid,
    register_background_pids
)
from script_runner import run_script


# Commandes classiques et leurs équivalents OPSH
BUILTIN_ALIASES = {
    "cd": "go",
    "exit": "quit",
    "pwd": "path",
    "echo": "say",
    "help": "info",
    "history": "past"
}

# Alias des commandes externes
EXTERNAL_ALIASES = {
    "list": "ls",
    "show": "cat",
    "copy": "cp",
    "move": "mv",
    "del": "rm",
    "newdir": "mkdir",
    "newfile": "touch"
}

BUILTINS = {
    "go",
    "quit",
    "path",
    "say",
    "info",
    "osinfo",
    "export",
    "past"
}

HISTORY = []
HISTORY_FILE = os.path.expanduser("~/.opsh_history")
READING_COMMAND = False


def load_history():
    try:
        readline.read_history_file(HISTORY_FILE)

        for i in range(
            1,
            readline.get_current_history_length() + 1
        ):
            entry = readline.get_history_item(i)

            if entry:
                HISTORY.append(entry)

    except FileNotFoundError:
        pass

    except OSError as error:
        print(
            f"OPSH: impossible de charger l'historique : {error}",
            file=sys.stderr
        )


def save_history():
    try:
        readline.write_history_file(HISTORY_FILE)

    except OSError as error:
        print(
            f"OPSH: impossible d'enregistrer l'historique : {error}",
            file=sys.stderr
        )


def completer(text, state):
    commands = (
        set(BUILTINS)
        | set(BUILTIN_ALIASES)
        | set(EXTERNAL_ALIASES)
        | set(EXTERNAL_ALIASES.values())
    )

    matches = [
        command
        for command in commands
        if command.startswith(text)
    ]

    matches.extend(glob.glob(text + "*"))
    matches = sorted(set(matches))

    if state < len(matches):
        return matches[state]

    return None


def normalize_alias(args):
    if not args:
        return args

    args = list(args)
    command = args[0]

    if command in BUILTIN_ALIASES:
        args[0] = BUILTIN_ALIASES[command]

    elif command in EXTERNAL_ALIASES:
        args[0] = EXTERNAL_ALIASES[command]

    return args


def split_pipeline(tokens):
    """Sépare une commande en plusieurs étapes avec ->."""

    commands = []
    current = []

    for token in tokens:
        if token == "->" and not isinstance(token, QuotedOperator):

            if not current:
                raise ValueError(
                    "Commande manquante avant ->"
                )

            commands.append(current)
            current = []

        else:
            current.append(token)

    if not current:
        raise ValueError(
            "Commande manquante après ->"
        )

    commands.append(current)

    if len(commands) < 2:
        raise ValueError(
            "Un pipeline doit contenir au moins deux commandes."
        )

    return commands


def run_builtin(data):
    """Exécute un builtin dans le processus principal."""

    saved_fds = {}
    opened_fds = {}

    try:
        opened_fds = open_redirection_fds(data)
        for target_fd, fd in opened_fds.items():
            saved_fds[target_fd] = os.dup(target_fd)
            os.dup2(fd, target_fd)

        args = data["args"]
        command = args[0]

        if run_output_builtin(args):
            return 0, False

        if command == "go":

            directory = (
                args[1]
                if len(args) > 1
                else os.environ.get("HOME")
            )

            if not directory:
                print(
                    "OPSH: répertoire personnel introuvable.",
                    file=sys.stderr
                )
                return 1, False

            status = go(directory)
            return status, False

        elif command == "export":

            if len(args) != 2 or "=" not in args[1]:
                print(
                    "Usage : export NOM=valeur",
                    file=sys.stderr
                )
                return 2, False

            name, value = args[1].split("=", 1)

            if (
                not name
                or not (
                    name[0].isalpha()
                    or name[0] == "_"
                )
                or not all(
                    char.isalnum() or char == "_"
                    for char in name
                )
            ):
                print(
                    "OPSH: nom de variable invalide.",
                    file=sys.stderr
                )
                return 2, False

            export_variable(name, value)
            return 0, False

        elif command == "past":

            for number, entry in enumerate(
                HISTORY,
                start=1
            ):
                print(f"{number}  {entry}")

            return 0, False

        elif command == "quit":
            print("Au revoir !")
            return 0, True

        return 1, False

    except OSError as error:
        print(
            f"OPSH: erreur de redirection : {error}",
            file=sys.stderr
        )
        return 1, False

    finally:

        sys.stdout.flush()
        sys.stderr.flush()

        for target_fd, saved_fd in saved_fds.items():
            try:
                os.dup2(saved_fd, target_fd)
            finally:
                os.close(saved_fd)

        close_redirection_fds(opened_fds)


def execute_line(command):
    tokens = parse_command(command)

    if not tokens:
        return False

    # Détection de l'arrière-plan
    background = (
        tokens[-1] == "&"
        and not isinstance(tokens[-1], QuotedOperator)
    )

    if background:
        tokens = tokens[:-1]

    if not tokens:
        raise ValueError(
            "Commande manquante avant &"
        )

    # Détection et exécution des pipelines
    if any(
        token == "->" and not isinstance(token, QuotedOperator)
        for token in tokens
    ):

        raw_commands = split_pipeline(tokens)
        pipeline = []

        for raw_command in raw_commands:

            expanded = expand_arguments(
                raw_command,
                execute_command_substitution
            )
            data = parse_redirections(expanded)

            data["args"] = normalize_alias(data["args"])
            pipeline.append(data)

        result = execute_pipeline(
            pipeline,
            background=background
        )

        set_last_status(result["status"])

        if background:

            pids = result.get("pids", [])
            register_background_pids(pids)

            if result.get("pid") is not None:
                set_last_pid(result["pid"])

            if pids:
                print(
                    "[OPSH] Pipeline lancé en arrière-plan :",
                    ", ".join(map(str, pids))
                )

        return False

    # Expansion des variables et substitutions
    expanded = expand_arguments(
        tokens,
        execute_command_substitution
    )

    # Application des alias
    expanded = normalize_alias(expanded)

    # Analyse des redirections
    data = parse_redirections(expanded)
    args = data["args"]

    if not args:
        set_last_status(2)
        return False

    # Exécution des builtins
    if args[0] in BUILTINS:

        if background:
            print(
                "OPSH: les builtins du shell ne sont pas lancés avec &.",
                file=sys.stderr
            )
            set_last_status(2)
            return False

        status, should_exit = run_builtin(data)
        set_last_status(status)

        return should_exit

    # Exécution d'une commande externe
    result = execute_command(
        data,
        background=background
    )

    set_last_status(result["status"])

    if background and result.get("pid") is not None:

        pid = result["pid"]

        set_last_pid(pid)
        register_background_pid(pid)

        print(
            f"[OPSH] Processus lancé en arrière-plan : {pid}"
        )

    return False


def execute_command_substitution(command):
    def run_command():
        execute_line(command)
        return int(get_last_status())

    output, _ = execute_captured(run_command)
    return output


def read_command(prompt):
    """Attend une commande avec l'intégration readline de input()."""
    global READING_COMMAND
    READING_COMMAND = True

    try:
        return input(prompt)

    except EOFError:
        return None

    except KeyboardInterrupt:
        print()
        return ""

    finally:
        READING_COMMAND = False


def command_prompt():
    current_directory = os.path.abspath(os.getcwd())
    try:
        displayed_directory = os.path.relpath(
            current_directory,
            PROMPT_BASE_DIRECTORY,
        )
    except ValueError:
        displayed_directory = current_directory

    if displayed_directory == ".":
        return "opsh> "

    if (
        displayed_directory == os.pardir
        or displayed_directory.startswith(os.pardir + os.sep)
        or os.path.isabs(displayed_directory)
    ):
        displayed_directory = current_directory.lstrip(os.sep)

    displayed_directory = displayed_directory.replace(os.sep, "/")
    if not displayed_directory:
        return "opsh/> "

    return f"opsh/{displayed_directory}> "


def notify_background_completions():
    if not READING_COMMAND:
        return

    if reap_background_processes():
        sys.stdout.flush()
        readline.redisplay()


def main():

    load_history()
    atexit.register(save_history)

    readline.set_completer(completer)
    readline.parse_and_bind("tab: complete")

    setup_signals(notify_background_completions)

    # Chargement du fichier de configuration
    rcfile = os.path.expanduser("~/.opshrc")

    if os.path.isfile(rcfile):
        run_script(
            rcfile,
            execute_line,
            execute_command_substitution
        )

    # Mode script
    if len(sys.argv) > 1:
        return run_script(
            sys.argv[1],
            execute_line,
            execute_command_substitution
        )

    print("===============================")
    print("      BIENVENUE DANS OPSH")
    print("===============================")

    while True:

        reap_background_processes()

        try:

            command = read_command(command_prompt())

            if command is None:
                print("\nAu revoir !")
                break

        except KeyboardInterrupt:
            print(
                "\nUtilisez 'quit' pour quitter OPSH."
            )
            continue

        except EOFError:
            print("\nAu revoir !")
            break

        if not command.strip():
            continue

        HISTORY.append(command)

        try:

            should_exit = execute_line(command)

            if should_exit:
                break

        except (
            ValueError,
            OSError,
            IndexError
        ) as error:

            print(
                f"Erreur : {error}",
                file=sys.stderr
            )

            set_last_status(2)

        reap_background_processes()

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
