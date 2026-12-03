import os
import re


def set_variable(name, value):
    os.environ[name] = value


def get_variable(name):
    return os.environ.get(name, "")


def expand_variables(text):
    pattern = r'\$\{([A-Za-z_][A-Za-z0-9_]*)\}|\$([A-Za-z_][A-Za-z0-9_]*)|\$\?|\$!'

    def replace(match):
        if match.group(1):
            return get_variable(match.group(1))

        if match.group(2):
            return get_variable(match.group(2))

        if match.group(0) == "$?":
            return get_last_status()

        if match.group(0) == "$!":
            return get_last_pid()

        return match.group(0)

    return re.sub(pattern, replace, text)


def export_variable(name, value):
    os.environ[name] = value


def set_last_status(status):
    os.environ["?"] = str(status)


def get_last_status():
    return os.environ.get("?", "0")


def set_last_pid(pid):
    os.environ["!"] = str(pid)


def get_last_pid():
    return os.environ.get("!", "")