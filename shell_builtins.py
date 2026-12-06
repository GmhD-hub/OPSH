from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path


_implementation_path = (
    Path(__file__).resolve().parent / "code" / "shell_builtins.py"
)
_spec = spec_from_file_location(
    "_opsh_shell_builtins",
    _implementation_path,
)

if _spec is None or _spec.loader is None:
    raise ImportError(
        f"Impossible de charger les builtins OPSH depuis {_implementation_path}"
    )

_implementation = module_from_spec(_spec)
_spec.loader.exec_module(_implementation)

say = _implementation.say
path = _implementation.path
go = _implementation.go
info = _implementation.info
osinfo = _implementation.osinfo

__all__ = ["say", "path", "go", "info", "osinfo"]
