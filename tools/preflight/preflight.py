"""Alternate entry point for the offline demo startup check."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).with_name("check.py")), run_name="__main__")
