"""Main entry point for epub-converter."""
import sys
import os

# For PyInstaller: add the package directory to path
if getattr(sys, 'frozen', False):
    # Running as compiled
    sys.path.insert(0, os.path.dirname(sys.executable))

from epub_converter.gui import main

if __name__ == "__main__":
    main()
