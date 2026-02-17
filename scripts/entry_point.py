#!/usr/bin/env python3
"""
Entry point for PyInstaller binary.

When running as a frozen binary, PyInstaller handles the import paths via the
spec file's pathex configuration. This entry point simply invokes the CLI.
"""

from gmaps_scraper.cli import main

if __name__ == "__main__":
    main()
