"""Simple CLI entrypoint (skeleton)"""
import argparse
import sys

from . import __version__


def main(argv=None):
    parser = argparse.ArgumentParser(prog="epub-converter")
    parser.add_argument("--version", action="store_true", help="Print version")
    args = parser.parse_args(argv or sys.argv[1:])
    if args.version:
        print(__version__)
        return 0
    print("epub-converter skeleton. Nothing to do yet.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
