"""Command line: python3 -m tipjar.cli AMOUNT PEOPLE"""
import sys

from .split import split_bill

HELP = "usage: tipjar AMOUNT PEOPLE\n\nSplit AMOUNT (like 90.00 or $90.00) between PEOPLE."


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if len(argv) != 2 or argv[0] in ("-h", "--help"):
        print(HELP)
        return 0 if argv[:1] in (["-h"], ["--help"]) else 2
    for cents in split_bill(argv[0], int(argv[1])):
        print("%d.%02d" % divmod(cents, 100))
    return 0


if __name__ == "__main__":
    sys.exit(main())
