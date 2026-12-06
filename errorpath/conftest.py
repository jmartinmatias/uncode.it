"""Lets the tests here import the errorpath package from the repository root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
collect_ignore_glob = ["examples/*"]
