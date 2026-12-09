"""Start the Research Paper Organizer:  python main.py

The code is split into five member folders (see README.md). This launcher puts them all on the
import path so the modules can import each other, then starts the app.
"""
import glob
import os
import sys

ROOT = os.path.dirname(os.path.abspath(__file__))
for folder in sorted(glob.glob(os.path.join(ROOT, "member*"))):
    sys.path.insert(0, folder)

from app import main  # noqa: E402  (Member 4)

if __name__ == "__main__":
    main()
