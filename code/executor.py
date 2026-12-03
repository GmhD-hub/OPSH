import os


def execute_command(redirection_data):
    args = redirection_data["args"]
    input_file = redirection_data["stdin"]
    output_file = redirection_data["stdout"]
    error_file = redirection_data["stderr"]
    append_mode = redirection_data["append"]

    if not args:
        return {
            "status": 1,
            "pid": None
        }

    try:
        pid = os.fork()
    except OSError as erreur:
        print("Erreur lors de la création du processus :", erreur)
        return {
            "status": 1,
            "pid": None
        }

    if pid == 0:
        if output_file is not None:
            try:
                mode = os.O_APPEND if append_mode else os.O_TRUNC
                fd = os.open(output_file, os.O_WRONLY | os.O_CREAT | mode, 0o644)
                os.dup2(fd, 1)  # redirige stdout (1) vers le fichier ouvert par fd
                os.close(fd)  # ferme le descripteur de fichier original
            except OSError as erreur:
                print("Erreur lors de la rediriction de sortie :", erreur, flush=True)
                os._exit(1)  # quitte le processus fils avec un code d'erreur

        if error_file is not None:
            try:
                fd = os.open(error_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o644)
                os.dup2(fd, 2)  # redirige stderr (2) vers le fichier ouvert par fd
                os.close(fd)  # ferme le descripteur de fichier original
            except OSError as erreur:
                print("Erreur lors de la rediriction d'erreur :", erreur, flush=True)
                os._exit(1)  # quitte le processus fils avec un code d'erreur

        if input_file is not None:
            try:
                fd = os.open(input_file, os.O_RDONLY)
                os.dup2(fd, 0)  # redirige stdin (0) vers le fichier ouvert par fd
                os.close(fd)  # ferme le descripteur de fichier original pour éviter les fuites
            except OSError as erreur:
                print("Erreur lors de la rediriction d'entrée :", erreur, flush=True)
                os._exit(1)  # quitte le processus fils avec un code d'erreur

        try:
            os.execvp(args[0], args)  # remplace le processus fils par la commande spécifiée dans args
        except OSError as erreur:
            print('Erreur lors de l\'exécution de la commande :', erreur, flush=True)
            os._exit(127)
    else:
        resultat = os.waitpid(pid, 0)

        # transforme le statut brut renvoyé par waitpid() en code de sortie lisible
        code_sortie = os.waitstatus_to_exitcode(resultat[1])

        return {
            "status": code_sortie,
            "pid": None
        }
       


if __name__ == "__main__":
    resultat = execute_command({
        "args": ["echo", "OPSH   "],
        "stdin": None,
        "stdout": "resultat.txt",
        "stderr": None,
        "append": False
    })

    print("Résultat :", resultat)