"""Compatibility entry point for the desktop webcam demo."""

import sys
from pathlib import Path

if not __package__:
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from webcam_demo.desktop import main


if __name__ == '__main__':
    main()
