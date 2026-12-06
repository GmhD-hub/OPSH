import re
import sys

from expansions import expand_arguments
from parser import parse_command
from variables import get_last_status, set_last_status, set_variable


def _next_script_line(lines, index):
    while index < len(lines):
        text = lines[index].strip()
        if text and not text.startswith("#"):
            return index
        index += 1
    return index


def _control_header(line, keyword, terminator):
    header = line[len(keyword):].strip()
    suffix = re.search(r";\s*" + re.escape(terminator) + r"$", header)
    inline_terminator = suffix is not None

    if suffix:
        header = header[:suffix.start()].strip()

    if not header:
        raise ValueError("condition manquante")

    return header, inline_terminator


def _require_script_marker(lines, index, marker, inline=False):
    if inline:
        return index

    marker_index = _next_script_line(lines, index)
    if marker_index >= len(lines) or lines[marker_index].strip() != marker:
        line_number = index + 1
        raise ValueError(
            f"ligne {line_number}: « {marker} » attendu"
        )
    return marker_index + 1


def _parse_script_block(lines, index, terminators=()):
    nodes = []

    while index < len(lines):
        line_number = index + 1
        text = lines[index].strip()
        index += 1

        if not text or text.startswith("#"):
            continue

        if text in terminators:
            return nodes, index - 1, text

        if re.match(r"^if(?:\s|$)", text):
            condition, inline_then = _control_header(text, "if", "then")
            index = _require_script_marker(
                lines, index, "then", inline_then
            )
            then_nodes, index, marker = _parse_script_block(
                lines, index, {"else", "fi"}
            )
            else_nodes = []

            if marker == "else":
                else_nodes, index, marker = _parse_script_block(
                    lines, index + 1, {"fi"}
                )

            if marker != "fi":
                raise ValueError(
                    f"ligne {line_number}: « fi » manquant"
                )

            nodes.append({
                "type": "if",
                "line": line_number,
                "condition": condition,
                "then": then_nodes,
                "else": else_nodes
            })
            index += 1
            continue

        if re.match(r"^while(?:\s|$)", text):
            condition, inline_do = _control_header(text, "while", "do")
            index = _require_script_marker(
                lines, index, "do", inline_do
            )
            body, index, marker = _parse_script_block(
                lines, index, {"done"}
            )
            if marker != "done":
                raise ValueError(
                    f"ligne {line_number}: « done » manquant"
                )

            nodes.append({
                "type": "while",
                "line": line_number,
                "condition": condition,
                "body": body
            })
            index += 1
            continue

        if re.match(r"^for(?:\s|$)", text):
            inline_do = bool(re.search(r";\s*do$", text))
            header = re.sub(r";\s*do$", "", text).strip()
            match = re.fullmatch(
                r"for\s+([A-Za-z_][A-Za-z0-9_]*)\s+in(?:\s+(.*))?",
                header
            )
            if not match:
                raise ValueError(
                    f"ligne {line_number}: syntaxe for invalide"
                )

            variable, words = match.groups()
            index = _require_script_marker(
                lines, index, "do", inline_do
            )
            body, index, marker = _parse_script_block(
                lines, index, {"done"}
            )
            if marker != "done":
                raise ValueError(
                    f"ligne {line_number}: « done » manquant"
                )

            nodes.append({
                "type": "for",
                "line": line_number,
                "variable": variable,
                "words": words or "",
                "body": body
            })
            index += 1
            continue

        if text in {"then", "do", "else", "fi", "done"}:
            raise ValueError(
                f"ligne {line_number}: « {text} » inattendu"
            )

        nodes.append({
            "type": "command",
            "line": line_number,
            "command": text
        })

    return nodes, index, None


def _script_status():
    try:
        return int(get_last_status())
    except ValueError:
        return 1


def _execute_script_nodes(nodes, filename, execute_line, command_runner):
    for node in nodes:
        try:
            if node["type"] == "command":
                should_exit = execute_line(node["command"])
                if should_exit:
                    return True, False
                continue

            if node["type"] == "if":
                should_exit = execute_line(node["condition"])
                if should_exit:
                    return True, False
                branch = "then" if _script_status() == 0 else "else"
                if not node[branch]:
                    set_last_status(0)
                should_exit, failed = _execute_script_nodes(
                    node[branch],
                    filename,
                    execute_line,
                    command_runner
                )
                if should_exit or failed:
                    return should_exit, failed
                continue

            if node["type"] == "for":
                words = expand_arguments(
                    parse_command(node["words"]),
                    command_runner
                )
                if not words or not node["body"]:
                    set_last_status(0)
                for value in words:
                    set_variable(node["variable"], value)
                    should_exit, failed = _execute_script_nodes(
                        node["body"],
                        filename,
                        execute_line,
                        command_runner
                    )
                    if should_exit or failed:
                        return should_exit, failed
                continue

            if node["type"] == "while":
                last_body_status = 0
                while True:
                    should_exit = execute_line(node["condition"])
                    if should_exit:
                        return True, False
                    if _script_status() != 0:
                        set_last_status(last_body_status)
                        break

                    should_exit, failed = _execute_script_nodes(
                        node["body"],
                        filename,
                        execute_line,
                        command_runner
                    )
                    if should_exit or failed:
                        return should_exit, failed
                    last_body_status = _script_status()

        except (ValueError, OSError, IndexError) as error:
            print(
                f"{filename}:{node['line']}: {error}",
                file=sys.stderr
            )
            set_last_status(2)
            return False, True

    return False, False


def run_script(filename, execute_line, command_runner):
    """Exécute un script OPSH avec les blocs if, for et while."""
    try:
        with open(filename, "r", encoding="utf-8") as script:
            lines = script.readlines()

        nodes, _, marker = _parse_script_block(lines, 0)
        if marker is not None:
            raise ValueError(f"« {marker} » inattendu")

        _, failed = _execute_script_nodes(
            nodes,
            filename,
            execute_line,
            command_runner
        )
        return 2 if failed else _script_status()

    except ValueError as error:
        print(
            f"OPSH: erreur de syntaxe dans {filename}: {error}",
            file=sys.stderr
        )
        set_last_status(2)
        return 2

    except OSError as error:
        print(
            f"OPSH: impossible de lire {filename}: {error}",
            file=sys.stderr
        )
        set_last_status(1)
        return 1
