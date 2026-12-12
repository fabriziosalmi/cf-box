"""Command-line arguments shared by the cf-box entry points."""

import argparse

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
