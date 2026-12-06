import os
import subprocess
import sys
import unittest

# Permet d'importer les modules du dossier code/
sys.path.insert(
    0,
    os.path.join(os.path.dirname(__file__), "..", "code")
)

from parser import parse_command
from redirections import parse_redirections
from variables import (
    set_variable,
    get_variable,
    expand_variables,
    set_last_status,
    get_last_status,
    set_last_pid,
    get_last_pid
)
from expansions import (
    expand_arguments,
    command_substitution,
    backtick_substitution
)


def run_test_command(command):
    result = subprocess.run(
        command,
        shell=True,
        capture_output=True,
        text=True,
        check=False,
    )
    return result.stdout


class TestParser(unittest.TestCase):

    def test_simple_command(self):
        self.assertEqual(
            parse_command("say Bonjour"),
            ["say", "Bonjour"]
        )

    def test_quotes(self):
        self.assertEqual(
            parse_command('say "Bonjour tout le monde"'),
            ["say", "Bonjour tout le monde"]
        )

    def test_redirection_tokens(self):
        self.assertEqual(
            parse_command("say Bonjour > resultat.txt"),
            ["say", "Bonjour", ">", "resultat.txt"]
        )

    def test_pipe_operator(self):
        self.assertEqual(
            parse_command("show fichier.txt -> wc -l"),
            ["show", "fichier.txt", "->", "wc", "-l"]
        )

    def test_quoted_shell_operators_are_arguments(self):
        self.assertEqual(
            parse_command('say ">" "->" "2>" "&"'),
            ["say", ">", "->", "2>", "&"]
        )

    def test_single_quoted_operator_remains_literal_filename(self):
        result = parse_redirections(
            parse_command("say text > '>'")
        )

        self.assertEqual(result["stdout"], ">")

    def test_empty_command(self):
        self.assertEqual(parse_command("   "), [])


class TestRedirections(unittest.TestCase):

    def test_output_redirection(self):
        result = parse_redirections(
            ["say", "Bonjour", ">", "resultat.txt"]
        )

        self.assertEqual(result["args"], ["say", "Bonjour"])
        self.assertEqual(result["stdout"], "resultat.txt")
        self.assertFalse(result["append"])

    def test_append_redirection(self):
        result = parse_redirections(
            ["say", "Bonjour", ">>", "resultat.txt"]
        )

        self.assertEqual(result["stdout"], "resultat.txt")
        self.assertTrue(result["append"])

    def test_input_redirection(self):
        result = parse_redirections(
            ["show", "<", "entree.txt"]
        )

        self.assertEqual(result["stdin"], "entree.txt")

    def test_error_redirection(self):
        result = parse_redirections(
            ["say", "Bonjour", "2>", "erreurs.txt"]
        )

        self.assertEqual(result["stderr"], "erreurs.txt")

    def test_combined_redirections(self):
        result = parse_redirections(
            ["say", "Bonjour", "<", "entree.txt",
             ">", "sortie.txt", "2>", "erreurs.txt"]
        )

        self.assertEqual(result["stdin"], "entree.txt")
        self.assertEqual(result["stdout"], "sortie.txt")
        self.assertEqual(result["stderr"], "erreurs.txt")

    def test_missing_filename(self):
        with self.assertRaises(ValueError):
            parse_redirections(["say", "Bonjour", ">"])

    def test_missing_command(self):
        with self.assertRaises(ValueError):
            parse_redirections([">", "sortie.txt"])


class TestVariables(unittest.TestCase):

    def tearDown(self):
        os.environ.pop("OPSH_TEST_NOM", None)
        os.environ.pop("OPSH_TEST_COMPTEUR", None)
        os.environ.pop("?", None)
        os.environ.pop("!", None)

    def test_set_and_get_variable(self):
        set_variable("OPSH_TEST_NOM", "Jamal")

        self.assertEqual(
            get_variable("OPSH_TEST_NOM"),
            "Jamal"
        )

    def test_variable_expansion(self):
        set_variable("OPSH_TEST_NOM", "Jamal")

        self.assertEqual(
            expand_variables("Bonjour $OPSH_TEST_NOM"),
            "Bonjour Jamal"
        )

    def test_braces_expansion(self):
        set_variable("OPSH_TEST_NOM", "Jamal")

        self.assertEqual(
            expand_variables("Bonjour ${OPSH_TEST_NOM}"),
            "Bonjour Jamal"
        )

    def test_unknown_variable(self):
        self.assertEqual(
            expand_variables("$OPSH_VARIABLE_INEXISTANTE"),
            ""
        )

    def test_last_status(self):
        set_last_status(42)

        self.assertEqual(get_last_status(), "42")
        self.assertEqual(expand_variables("$?"), "42")

    def test_last_pid(self):
        set_last_pid(1234)

        self.assertEqual(get_last_pid(), "1234")
        self.assertEqual(expand_variables("$!"), "1234")


class TestExpansions(unittest.TestCase):

    def test_command_substitution(self):
        self.assertEqual(
            command_substitution(
                "Bonjour $(echo OPSH)",
                run_test_command,
            ),
            "Bonjour OPSH"
        )

    def test_backtick_substitution(self):
        self.assertEqual(
            backtick_substitution(
                "Bonjour `echo OPSH`",
                run_test_command,
            ),
            "Bonjour OPSH"
        )

    def test_backtick_substitution_preserves_spaces(self):
        self.assertEqual(
            backtick_substitution(
                "prefix`command`suffix",
                lambda command: "  value  \n\n",
            ),
            "prefix  value  suffix"
        )

    def test_nested_substitution(self):
        self.assertEqual(
            command_substitution(
                "Résultat : $(echo $(echo OPSH))",
                run_test_command,
            ),
            "Résultat : OPSH"
        )

    def test_parenthesis_inside_quotes_in_substitution(self):
        self.assertEqual(
            command_substitution("$(echo ')')", run_test_command),
            ")"
        )

    def test_multiple_substitutions(self):
        self.assertEqual(
            command_substitution(
                "$(echo Bonjour) $(echo OPSH)",
                run_test_command,
            ),
            "Bonjour OPSH"
        )

    def test_expand_arguments(self):
        set_variable("OPSH_TEST_NOM", "Jamal")

        self.assertEqual(
            expand_arguments(
                ["say", "Bonjour", "$(echo $OPSH_TEST_NOM)"],
                run_test_command,
            ),
            ["say", "Bonjour", "Jamal"]
        )

    def test_arithmetic_expansion(self):
        set_variable("OPSH_TEST_COMPTEUR", "1")

        self.assertEqual(
            expand_arguments(
                ["export", "OPSH_TEST_COMPTEUR=$((OPSH_TEST_COMPTEUR + 1))"],
                run_test_command,
            ),
            ["export", "OPSH_TEST_COMPTEUR=2"]
        )

    def test_missing_parenthesis(self):
        with self.assertRaises(ValueError):
            command_substitution(
                "Bonjour $(echo OPSH",
                run_test_command,
            )

    def test_missing_backtick(self):
        with self.assertRaises(ValueError):
            backtick_substitution(
                "Bonjour `echo OPSH",
                run_test_command,
            )


if __name__ == "__main__":
    unittest.main()
