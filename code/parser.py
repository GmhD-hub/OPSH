
import shlex


class QuotedOperator(str):
    pass


class ParsedWord(str):
    def __new__(cls, value, segments):
        word = super().__new__(cls, value)
        word.segments = tuple(segments)
        return word


def _protect_single_quoted_segments(command):
    protected = {}
    result = []
    quote = None
    counter = 0
    prefix = "OPSHSINGLEQUOTED"

    while prefix in command:
        prefix += "X"

    i = 0

    while i < len(command):
        char = command[i]

        if char == "\\" and i + 1 < len(command):
            result.append(command[i:i + 2])
            i += 2
            continue

        if quote == '"':
            result.append(char)
            if char == '"':
                quote = None
            i += 1
            continue

        if char == '"':
            quote = '"'
            result.append(char)
            i += 1
            continue

        if char != "'":
            result.append(char)
            i += 1
            continue

        i += 1
        start = i

        while i < len(command) and command[i] != "'":
            i += 1

        if i >= len(command):
            raise ValueError("Guillemet simple non terminé")

        marker = f"{prefix}{counter}END"
        counter += 1
        protected[marker] = command[start:i]
        result.append(marker)
        i += 1

    return "".join(result), protected


def _restore_single_quoted_segments(token, protected):
    if not any(marker in token for marker in protected):
        return token

    segments = []
    values = []
    position = 0

    while position < len(token):
        next_position = len(token)
        next_marker = None

        for marker in protected:
            marker_position = token.find(marker, position)
            if marker_position != -1 and marker_position < next_position:
                next_position = marker_position
                next_marker = marker

        if next_marker is None:
            value = token[position:]
            if value:
                segments.append((value, False))
                values.append(value)
            break

        if next_position > position:
            value = token[position:next_position]
            segments.append((value, False))
            values.append(value)

        value = protected[next_marker]
        segments.append((value, True))
        values.append(value)
        position = next_position + len(next_marker)

    value = "".join(values)

    if (
        len(segments) == 1
        and segments[0][1]
        and value in ("<", ">", ">>", "2>", "->", "&")
    ):
        return QuotedOperator(value)

    return ParsedWord(value, segments)


def protect_substitutions(command):
    """Protège les substitutions pour éviter de les découper aux espaces."""
    protected = {}
    result = []
    i = 0
    counter = 0
    quote = None
    prefix = "OPSHSUBSTITUTIONTOKEN"

    while prefix in command:
        prefix += "X"

    while i < len(command):
        start = i

        if command[i] == "\\" and quote != "'":
            result.append(command[i:i + 2])
            i += 2
            continue

        if quote:
            result.append(command[i])
            if command[i] == quote:
                quote = None
            i += 1
            continue

        if command[i] in ("'", '"'):
            quote = command[i]
            result.append(command[i])
            i += 1
            continue

        if command.startswith("$((", i):
            depth = 2
            i += 3

            while i < len(command) and depth > 0:
                if command[i] == "(":
                    depth += 1
                elif command[i] == ")":
                    depth -= 1
                i += 1

            if depth:
                raise ValueError(
                    "Parenthèses fermantes manquantes dans l'expansion arithmétique"
                )

            substitution = command[start:i]

        elif command.startswith("$(", i):
            depth = 1
            i += 2
            substitution_quote = None

            while i < len(command) and depth > 0:
                char = command[i]

                if char == "\\" and substitution_quote != "'":
                    i += 2
                    continue

                if substitution_quote:
                    if char == substitution_quote:
                        substitution_quote = None
                elif char in ("'", '"'):
                    substitution_quote = char
                elif command.startswith("$(", i):
                    depth += 1
                    i += 2
                    continue
                elif char == "(":
                    depth += 1
                elif char == ")":
                    depth -= 1

                i += 1

            if depth:
                raise ValueError("Parenthèse fermante manquante")

            substitution = command[start:i]

        elif command[i] == "`":
            i += 1

            while i < len(command):
                if command[i] == "\\":
                    i += 2
                    continue
                if command[i] == "`":
                    i += 1
                    break
                i += 1

            substitution = command[start:i]

        else:
            result.append(command[i])
            i += 1
            continue

        marker = f"{prefix}{counter}END"
        counter += 1
        protected[marker] = substitution
        result.append(marker)

    return "".join(result), protected


def _protect_quoted_operators(command):
    protected = {}
    result = []
    quote = None
    counter = 0
    prefix = "OPSHQUOTEDOP"

    while prefix in command:
        prefix += "X"

    i = 0

    while i < len(command):
        char = command[i]

        if char == "\\" and quote != "'":
            result.append(command[i:i + 2])
            i += 2
            continue

        if quote is None:
            if char in ("'", '"'):
                quote = char
            result.append(char)
            i += 1
            continue

        if char == quote:
            quote = None
            result.append(char)
            i += 1
            continue

        operator = None
        for candidate in ("->", "2>", ">>", "<", ">", "&"):
            if command.startswith(candidate, i):
                operator = candidate
                break

        if operator is None:
            result.append(char)
            i += 1
            continue

        marker = f"{prefix}{counter}END"
        counter += 1
        protected[marker] = operator
        result.append(marker)
        i += len(operator)

    return "".join(result), protected


def parse_command(command):
    command = command.strip()

    if not command:
        return []

    command, protected = protect_substitutions(command)
    command, protected_single_quotes = _protect_single_quoted_segments(
        command
    )
    command, protected_operators = _protect_quoted_operators(command)
    protected.update(protected_operators)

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
        if tokens[i] == '2' and i + 1 < len(tokens) and tokens[i + 1] == '>':
            result.append('2>')
            i += 2

        elif tokens[i] == '-' and i + 1 < len(tokens) and tokens[i + 1] == '>':
            result.append('->')
            i += 2

        else:
            result.append(tokens[i])
            i += 1

    # Restaurer les expressions protégées
    restored = []

    for token in result:
        quoted_operator = False

        for marker, operator in protected_operators.items():
            if token == marker:
                restored.append(QuotedOperator(operator))
                quoted_operator = True
                break
            token = token.replace(marker, operator)

        if quoted_operator:
            continue

        for marker, substitution in protected.items():
            token = token.replace(marker, substitution)

        restored.append(
            _restore_single_quoted_segments(
                token,
                protected_single_quotes
            )
        )

    return restored
