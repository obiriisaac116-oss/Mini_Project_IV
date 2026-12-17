#!/usr/bin/env python
"""Django command-line utility for the AutoCare Workshop project."""

import os
import sys


def main():
    # Development settings by default; production deployments export
    # DJANGO_SETTINGS_MODULE=workshop.settings.prod instead.
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "workshop.settings.dev")
    try:
        from django.core.management import execute_from_command_line
    except ImportError as exc:
        raise ImportError(
            "Couldn't import Django. Are you in the project's virtual "
            "environment and is Django installed?"
        ) from exc
    execute_from_command_line(sys.argv)


if __name__ == "__main__":
    main()
