import shlex


def parse_command(command):
    command = command.strip()

    if not command:
        return []

    lexer = shlex.shlex(
        command,
        posix=True,
        punctuation_chars='><'
    )

    lexer.whitespace_split = True
    tokens = list(lexer)

    result = []
    i = 0

    while i < len(tokens):

        # Reconnaître la redirection d'erreur 2>
        if tokens[i] == '2' and i + 1 < len(tokens) and tokens[i + 1] == '>':
            result.append('2>')
            i += 2

        # Reconnaître l'opérateur de pipe OPSH : ->
        elif tokens[i] == '-' and i + 1 < len(tokens) and tokens[i + 1] == '>':
            result.append('->')
            i += 2

        else:
            result.append(tokens[i])
            i += 1

    return result