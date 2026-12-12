"""Command-line arguments shared by the cf-box entry points."""

import argparse
import sys
from typing import List

from cf_box import __version__


def parse_args(prog: str, description: str) -> argparse.Namespace:
    """Parse the command line before the tool does any work.

    The tools are configured through CLOUDFLARE_API_TOKEN and config.yaml, so the only
    options are --help and --version. Anything else is a usage error: argparse prints the
    usage to stderr and exits with status 2.

    Args:
        prog: Console script name
        description: One-line description shown by --help

    Returns:
        Parsed arguments
    """
    parser = argparse.ArgumentParser(prog=prog, description=description)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    return parser.parse_args()


def report_failures(failures: List[str]) -> int:
    """Name on stderr what could not be read.

    Args:
        failures: One line per failed request

    Returns:
        Process exit code: 1 when the results are partial, else 0
    """
    if not failures:
        return 0
    print(f"❌ Incomplete: {len(failures)} request(s) to Cloudflare failed.", file=sys.stderr)
    for failure in failures:
        print(f"  - {failure}", file=sys.stderr)
    return 1
