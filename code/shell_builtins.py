
import os


def say(message):
    print(message)


def path():
    print(os.getcwd())


def go(directory):
    try:
        os.chdir(directory)
        return 0

    except FileNotFoundError:
        print("Répertoire introuvable :", directory)
        return 1

    except NotADirectoryError:
        print("Erreur : ce n'est pas un répertoire.")
        return 1

    except PermissionError:
        print("Erreur : accès refusé.")
        return 1

    except OSError as error:
        print("Erreur lors du changement de répertoire :", error)
        return 1


def info():
    print("========== COMMANDES DISPONIBLES ==========")
    print("go       : Changer de répertoire")
    print("quit     : Quitter OPSH")
    print("path     : Afficher le répertoire courant")
    print("say      : Afficher un message")
    print("info     : Afficher les commandes disponibles")
    print("osinfo   : Informations sur le projet")
    print("past     : Afficher l'historique")
    print("export   : Définir une variable d'environnement")
    print("list     : Afficher les fichiers")
    print("show     : Afficher le contenu d'un fichier")
    print("copy     : Copier un fichier")
    print("move     : Déplacer un fichier")
    print("del      : Supprimer un fichier")
    print("newdir   : Créer un répertoire")
    print("newfile  : Créer un fichier")


def osinfo():
    print("Systèmes d’Exploitation -- UIR/ESIN")


def run_output_builtin(args):
    if not args:
        return False

    command = args[0]

    if command == "say":
        say(" ".join(args[1:]))
    elif command == "path":
        path()
    elif command == "info":
        info()
    elif command == "osinfo":
        osinfo()
    else:
        return False

    return True
