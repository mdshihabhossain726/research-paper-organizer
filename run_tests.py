"""Run the automated tests:

    python run_tests.py            # all members
    python run_tests.py 2          # only member2_* tests
    python run_tests.py 3 5        # members 3 and 5
"""
import glob
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
if hasattr(os, "geteuid") and os.geteuid() == 0:
    os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", "--no-sandbox")

folders = sorted(glob.glob(os.path.join(ROOT, "member*")))
for folder in folders:
    sys.path.insert(0, folder)

import PyQt6.QtWebEngineWidgets  # noqa: E402,F401  # (must be imported before any QApplication exists)

wanted = set(sys.argv[1:])
suite = unittest.TestSuite()
for number, folder in enumerate(folders, 1):
    if wanted and str(number) not in wanted:
        continue
    tests = os.path.join(folder, "tests")
    suite.addTests(unittest.defaultTestLoader.discover(tests, pattern="test_*.py", top_level_dir=tests))

result = unittest.TextTestRunner(verbosity=1).run(suite)
sys.exit(0 if result.wasSuccessful() else 1)
