# Guide d'enregistrement de la démonstration OPSH

La vidéo demandée doit être enregistrée par un membre de l'équipe avec sa
caméra ouverte et sa propre explication. Ce guide prépare une démonstration
courte ; il ne remplace pas l'enregistrement.

## Avant l'enregistrement

- Lancer WSL dans le dossier du projet et vérifier `python3 --version`.
- Afficher la caméra du présentateur en même temps que le terminal.
- Démarrer `python3 main.py`.
- Expliquer brièvement que le shell crée des processus enfants et que
  `main.py` coordonne les modules de `code/`.

## Déroulé proposé

1. Afficher les fichiers : `list`.
2. Créer un dossier de démonstration : `newdir opsh-demo`, puis `go opsh-demo`.
3. Montrer le répertoire courant avec `path`, exécuter `go ..`, puis `path`.
   Revenir ensuite dans le dossier de démonstration avec `go opsh-demo`.
4. Montrer une redirection : `say hello > f.txt`, puis `show f.txt`.
5. Montrer le pipeline : `show f.txt -> wc -l`.
6. Lancer `sleep 10 &`, puis afficher le processus avec `ps -p $!`. Expliquer que
   `&` rend la main au shell et que `SIGCHLD` récupère ensuite le processus.
7. Afficher `osinfo`, puis quitter avec `quit`.
8. Si le temps le permet, montrer les blocs de script dans un fichier `.opsh`
   et le lancer avec `python3 main.py demo.opsh`.

## À expliquer à l'écran

- Pourquoi `go` doit modifier le processus shell lui-même.
- Le rôle de `fork()`, `execvp()` et `waitpid()`.
- La connexion des descripteurs dans une redirection et un pipeline.
- La différence entre `SIGINT` et `SIGCHLD`.

Enregistrer le fichier final sous `demo.mp4` à la racine du dépôt. Vérifier la
lisibilité du terminal, le son et la présence du présentateur avant de remettre
la vidéo.
