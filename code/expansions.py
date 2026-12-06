
import ast

from parser import ParsedWord, QuotedOperator
from variables import expand_variables, get_variable


def expand_arguments(args, command_runner):
    expanded_args = []

    for arg in args:
        if isinstance(arg, QuotedOperator):
            expanded_args.append(arg)
            continue

        if isinstance(arg, ParsedWord):
            arg = "".join(
                value if literal else _expand_text(value, command_runner)
                for value, literal in arg.segments
            )
        else:
            arg = _expand_text(arg, command_runner)

        expanded_args.append(arg)

    return expanded_args


def _expand_text(text, command_runner):
    text = arithmetic_substitution(text)
    text = command_substitution(text, command_runner)
    text = backtick_substitution(text, command_runner)
    return expand_variables(text)


def arithmetic_substitution(text):
    while "$((" in text:
        start = text.find("$((")
        end = _find_arithmetic_substitution_end(text, start)
        expression = expand_variables(text[start + 3:end - 1])

        try:
            tree = ast.parse(expression, mode="eval")
            value = _evaluate_arithmetic(tree)
        except SyntaxError as error:
            raise ValueError(
                "Expression arithmétique invalide"
            ) from error

        text = text[:start] + str(value) + text[end + 1:]

    return text


def _find_arithmetic_substitution_end(text, start):
    depth = 2
    index = start + 3

    while index < len(text):
        if text[index] == "(":
            depth += 1
        elif text[index] == ")":
            depth -= 1
            if depth == 0:
                return index
        index += 1

    raise ValueError(
        "Parenthèses fermantes manquantes dans l'expansion arithmétique"
    )


def _evaluate_arithmetic(node):
    if isinstance(node, ast.Expression):
        return _evaluate_arithmetic(node.body)

    if isinstance(node, ast.Constant) and type(node.value) is int:
        return node.value

    if isinstance(node, ast.Name):
        value = get_variable(node.id)
        try:
            return int(value or "0")
        except ValueError as error:
            raise ValueError(
                f"La variable {node.id} ne contient pas un entier"
            ) from error

    if isinstance(node, ast.UnaryOp):
        value = _evaluate_arithmetic(node.operand)
        if isinstance(node.op, ast.UAdd):
            return value
        if isinstance(node.op, ast.USub):
            return -value

    if isinstance(node, ast.BinOp):
        left = _evaluate_arithmetic(node.left)
        right = _evaluate_arithmetic(node.right)

        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise ValueError(
                    "Division par zéro dans l'expansion arithmétique"
                )
            quotient = abs(left) // abs(right)
            return -quotient if (left < 0) != (right < 0) else quotient
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise ValueError(
                    "Modulo par zéro dans l'expansion arithmétique"
                )
            quotient = abs(left) // abs(right)
            quotient = -quotient if (left < 0) != (right < 0) else quotient
            return left - quotient * right

    raise ValueError("Expression arithmétique non prise en charge")


def command_substitution(text, command_runner):
    """
    Exécute les commandes présentes dans $(...).
    Gère les parenthèses imbriquées.
    """

    while "$(" in text:
        start = text.find("$(")
        end = _find_substitution_end(text, start)
        command = text[start + 2:end]

        result = command_runner(command)
        output = result.rstrip("\n")

        text = text[:start] + output + text[end + 1:]

    return text


def _find_substitution_end(text, start):
    depth = 1
    quote = None
    i = start + 2

    while i < len(text):
        char = text[i]

        if char == "\\" and quote != "'":
            i += 2
            continue

        if quote:
            if char == quote:
                quote = None
        elif char in ("'", '"'):
            quote = char
        elif text.startswith("$(", i):
            depth += 1
            i += 2
            continue
        elif char == "(":
            depth += 1
        elif char == ")":
            depth -= 1
            if depth == 0:
                return i

        i += 1

    raise ValueError("Parenthèse fermante manquante")


def backtick_substitution(text, command_runner):
    """
    Exécute les commandes placées entre backticks.
    """

    while "`" in text:
        start = text.find("`")
        end = text.find("`", start + 1)

        if end == -1:
            raise ValueError("Backtick fermant manquant")

        command = text[start + 1:end]

        result = command_runner(command)
        output = result.rstrip("\n")

        text = text[:start] + output + text[end + 1:]

    return text
