#!/usr/bin/env python
"""Run Django using the project's virtual environment when available."""
import os
import subprocess
import sys
from pathlib import Path


def main():
    base = Path(__file__).resolve().parent
    environment = base / ".venv"
    interpreter = environment / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if interpreter.exists() and Path(sys.prefix).resolve() != environment.resolve():
        raise SystemExit(subprocess.call([str(interpreter), str(Path(__file__).resolve()), *sys.argv[1:]]))
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "partyconfig.settings")
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
