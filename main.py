#!/usr/bin/env python3
"""Titik masuk program: python3 main.py [--max-fill 0.9]"""
import argparse
import sys

from config import CONFIG

try:
    import tkinter as tk
except ImportError:  # pragma: no cover
    sys.exit("Tkinter belum terpasang. Di Debian/Ubuntu: sudo apt install python3-tk")

try:
    from gui import App
except ImportError as exc:  # mis. Pillow belum terpasang
    sys.exit(str(exc))


def main():
    ap = argparse.ArgumentParser(description="Simulasi lift (GUI Tkinter)")
    ap.add_argument("--max-fill", type=float, default=CONFIG["max_fill"],
                    help="maks. porsi luas lift yang boleh ditempati (0-1, default 0.9)")
    args = ap.parse_args()
    root = tk.Tk()
    App(root, dict(CONFIG, max_fill=args.max_fill))
    root.mainloop()


if __name__ == "__main__":
    main()
