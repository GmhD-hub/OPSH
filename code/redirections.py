import os

from parser import QuotedOperator


def open_redirection_fds(data):
    opened_fds = {}
    redirections = [
        ("stdin", 0, os.O_RDONLY),
        (
            "stdout",
            1,
            os.O_WRONLY
            | os.O_CREAT
            | (os.O_APPEND if data["append"] else os.O_TRUNC)
        ),
        ("stderr", 2, os.O_WRONLY | os.O_CREAT | os.O_TRUNC),
    ]

    try:
        for key, target_fd, flags in redirections:
            filename = data.get(key)
            if filename is not None:
                opened_fds[target_fd] = os.open(
                    filename,
                    flags,
                    0o666
                )
    except OSError:
        close_redirection_fds(opened_fds)
        raise

    return opened_fds


def close_redirection_fds(opened_fds):
    for fd in opened_fds.values():
        try:
            os.close(fd)
        except OSError:
            pass


def parse_redirections(tokens):
    args = []
    stdin = None
    stdout = None
    stderr = None
    append = False

    i = 0

    while i < len(tokens):
        token = tokens[i]

        if isinstance(token, QuotedOperator):
            args.append(str(token))
            i += 1

        elif token in ("<", ">", ">>", "2>"):

            if i + 1 >= len(tokens):
                raise ValueError(f"Fichier manquant après {token}")

            filename = tokens[i + 1]

            if (
                not isinstance(filename, QuotedOperator)
                and filename in ("<", ">", ">>", "2>", "->")
            ):
                raise ValueError(f"Nom de fichier invalide après {token}")

            if token == "<":
                if stdin is not None:
                    raise ValueError("Plusieurs fichiers d'entrée")
                stdin = filename

            elif token in (">", ">>"):
                if stdout is not None:
                    raise ValueError("Plusieurs fichiers de sortie")
                stdout = filename
                append = token == ">>"

            elif token == "2>":
                if stderr is not None:
                    raise ValueError("Plusieurs fichiers d'erreur")
                stderr = filename

            i += 2

        else:
            args.append(token)
            i += 1

    if not args:
        raise ValueError("Aucune commande à exécuter")

    return {
        "args": args,
        "stdin": stdin,
        "stdout": stdout,
        "stderr": stderr,
        "append": append
    }