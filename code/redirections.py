def parse_redirections(tokens):
    args = []
    stdin = None
    stdout = None
    stderr = None
    append = False

    i = 0

    while i < len(tokens):
        token = tokens[i]

        if token in ("<", ">", ">>", "2>"):

            if i + 1 >= len(tokens):
                raise ValueError(f"Fichier manquant après {token}")

            filename = tokens[i + 1]

            if filename in ("<", ">", ">>", "2>", "->"):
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