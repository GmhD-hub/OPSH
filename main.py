from pathlib import Path
import runpy


if __name__ == "__main__":
    entrypoint = Path(__file__).resolve().parent / "code" / "main.py"
    runpy.run_path(str(entrypoint), run_name="__main__")
