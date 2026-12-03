import subprocess
from variables import expand_variables


def expand_arguments(args):
    expanded_args = []

    for arg in args:
        arg = command_substitution(arg)
        arg = backtick_substitution(arg)
        arg = expand_variables(arg)

        expanded_args.append(arg)

    return expanded_args



def command_substitution(text):
    """
    Exécute les commandes présentes dans $(...)
    et remplace chaque expression par son résultat.
    Gère les parenthèses imbriquées.
    """

    while "$(" in text:
        start = text.find("$(")

        depth = 1
        i = start + 2

        while i < len(text) and depth > 0:
            if text[i] == "(":
                depth += 1
            elif text[i] == ")":
                depth -= 1

            i += 1

        if depth != 0:
            raise ValueError("Parenthèse fermante manquante")

        end = i - 1
        command = text[start + 2:end]

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True
        )

        output = result.stdout.rstrip("\n")

        text = text[:start] + output + text[end + 1:]

    return text


def backtick_substitution(text):
    """
    Exécute les commandes placées entre backticks.
    """

    while "`" in text:
        start = text.find("`")
        end = text.find("`", start + 1)

        if end == -1:
            raise ValueError("Backtick fermant manquant")

        command = text[start + 1:end]

        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True
        )

        output = result.stdout.strip()

        text = text[:start] + output + text[end + 1:]

    return text