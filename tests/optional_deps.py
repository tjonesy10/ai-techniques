"""Skip helpers for tests that need scientific extras."""
import importlib
import unittest


def require(*modules):
    missing = []
    for name in modules:
        try:
            importlib.import_module(name)
        except ImportError:
            missing.append(name)
    if missing:
        raise unittest.SkipTest(
            "missing optional dependencies: "
            + ", ".join(missing)
            + "; install requirements.txt"
        )
