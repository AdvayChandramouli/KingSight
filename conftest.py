"""Root conftest.py – ensures the project root is on sys.path.

This allows tests to import from top-level packages such as ``scripts``.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
