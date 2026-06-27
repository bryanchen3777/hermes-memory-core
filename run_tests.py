"""
run_tests.py — 不依賴 pytest
"""
import sys
import os
import unittest
import importlib

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

TEST_DIR = os.path.join(HERE, "memory_core", "tests")
loader = unittest.TestLoader()
suite = unittest.TestSuite()

for fname in sorted(os.listdir(TEST_DIR)):
    if fname.startswith("test_") and fname.endswith(".py"):
        sys.path.insert(0, TEST_DIR)
        mod = importlib.import_module(fname[:-3])
        suite.addTests(loader.loadTestsFromModule(mod))
        sys.path.pop(0)

runner = unittest.TextTestRunner(verbosity=2)
result = runner.run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
