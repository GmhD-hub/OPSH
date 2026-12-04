import os
def say(message):
    print(message)
def path():
    print(os.getcwd())
def go(directory):
    try:
        os.chdir(directory)
    except FileNotFoundError:
        print("Répertoire introuvable :", directory)
    except NotADirectoryError:
        print("Erreur : ce n'est pas un répertoire.")
    except PermissionError:
        print("Erreur : accès refusé.")
def info():
    print("========== COMMANDES DISPONIBLES ==========")
    print("go       : Changer de répertoire")
    print("quit     : Quitter OPSH")
    print("path     : Afficher le répertoire courant")
    print("say      : Afficher un message")
    print("info     : Afficher les commandes disponibles")
    print("osinfo   : Informations sur le projet")
def osinfo():
    print("Systèmes d’Exploitation -- UIR/ESIN")
    