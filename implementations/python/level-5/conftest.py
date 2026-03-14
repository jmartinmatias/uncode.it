"""Pytest configuration for Python Level 5 implementations.

L5 tests use importlib.util.spec_from_file_location for imports,
so we do NOT add subdirectories to sys.path (which would shadow
stdlib modules like 'queue').
"""
