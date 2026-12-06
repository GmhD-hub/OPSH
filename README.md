# OPSH — Mini-shell en Python

OPSH est un mini-shell de systèmes d'exploitation pour Linux et WSL. Il fournit
un prompt interactif, des commandes internes, l'exécution de programmes
externes, des redirections, des pipelines et des scripts OPSH.

## Prérequis

- Linux ou WSL avec Python 3 (le projet utilise `fork`, `execvp`, `waitpid`,
  les signaux et `readline`; il ne fonctionne pas dans Python Windows natif).
- Les programmes externes utilisés doivent être disponibles dans le `PATH`
  (par exemple `ls`, `cat`, `wc`, `sleep`, `tr`, `test` et `expr`).
- Aucune dépendance Python externe n'est requise.

## Lancement

Depuis la racine du dépôt :

```bash
python3 main.py
```

Le prompt est `opsh>` au répertoire de lancement. Dans un sous-répertoire, il
affiche le chemin relatif (par exemple `opsh/code>`). Le shell lit `~/.opshrc`
au démarrage et conserve l'historique dans `~/.opsh_history`.

Pour exécuter un script :

```bash
python3 main.py exemple.opsh
```

## Commandes

| OPSH | Équivalent / rôle |
|---|---|
| `go [dossier]` | `cd`; met à jour le chemin affiché dans le prompt |
| `quit` | `exit` |
| `path` | `pwd` |
| `say texte` | `echo` |
| `info` | `help` |
| `past` | `history` |
| `osinfo` | Affiche `Systèmes d’Exploitation -- UIR/ESIN` |
| `list`, `show`, `copy`, `move`, `del`, `newdir`, `newfile` | Alias de `ls`, `cat`, `cp`, `mv`, `rm`, `mkdir`, `touch` |
| `export NOM=valeur` | Définit une variable d'environnement |

## Fonctionnalités

- Redirections `>`, `>>`, `<` et `2>`.
- Pipelines multi-étapes avec `->`.
- Exécution en arrière-plan avec `&`; les enfants terminés sont récupérés via
  `SIGCHLD` et signalés à la reprise de la boucle de saisie.
- `SIGINT` interrompt les commandes foreground sans terminer le shell.
- Expansions `$VAR`, `${VAR}`, `$?`, `$!` et arithmétiques `$((...))`
  avec les opérateurs entiers `+`, `-`, `*`, `/` et `%`.
- Substitutions `$(commande)` et `` `commande` ``.
- Historique persistant et complétion des commandes et chemins par Tab.
- Scripts multilignes avec `if` / `else` / `fi`, `for` / `in` / `do` / `done`
  et `while` / `do` / `done`. Les conditions sont des commandes dont le code
  de sortie détermine la branche ou la poursuite de la boucle.

Exemple de script :

```text
export OPSH_COUNT=0
while test "$OPSH_COUNT" -lt 3; do
  say iteration-$OPSH_COUNT
  export OPSH_COUNT=$(expr "$OPSH_COUNT" + 1)
done

if test "$OPSH_COUNT" -eq 3
then
  say terminé
else
  say erreur
fi

for nom in Alice "Bob Smith"
do
  say Bonjour "$nom"
done
```

Les mots-clés `then` et `do` peuvent suivre l'en-tête après un point-virgule
ou être placés sur la ligne suivante. Le corps et le marqueur de fin sont
écrits sur des lignes distinctes. Les commandes `jobs`, `fg` et `bg` ne sont
pas implémentées.

## Tests

Depuis la racine, sous Linux ou WSL :

```bash
python3 -m compileall -q main.py shell_builtins.py code tests
python3 -m unittest discover -s tests -v
```

## Arborescence active

- `main.py` est le point d'entrée et délègue à `code/main.py`.
- `code/main.py` coordonne le REPL, l'historique, la complétion, les builtins
  et l'intégration des modules.
- `code/parser.py`, `code/redirections.py` et `code/expansions.py` analysent
  les commandes, les redirections, les variables et les substitutions.
- `code/executor.py` gère les processus, les commandes externes, les pipelines
  et les redirections à l'exécution; `code/signals.py` suit les processus
  d'arrière-plan.
- `code/shell_builtins.py` regroupe les builtins d'affichage, et
  `code/script_runner.py` exécute les scripts avec `if`, `for` et `while`.
- `shell_builtins.py` à la racine réexporte les builtins de `code/` pour les
  anciens imports.
- `tests/` contient les tests unitaires et les tests du point d'entrée.

Les copies de sauvegarde et fichiers temporaires ne font pas partie de cette
arborescence active. Le rapport est fourni dans `report.pdf`. Consultez
`DEMO_SCRIPT.md` pour le déroulé de la vidéo ; celle-ci doit être enregistrée
avec la caméra et la voix d'un membre de l'équipe.
