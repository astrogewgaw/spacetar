"""
Printing what a command found.
"""

import sys
from collections.abc import Sequence


def show(records: Sequence, total: int, asjson: bool, pager: bool) -> None:
    """
    Print one record in full, several as a table, or any number as JSON.
    """

    from rich.console import Console

    from spacetar.display import dump, summarize, tabulate

    if asjson:
        print(dump(list(records)))
        return
    console = Console()
    if not records:
        console.print("Nothing found. Maybe try again with --like?")
        sys.exit(1)
    out = summarize(records[0]) if len(records) == 1 else tabulate(records, total)
    if pager and console.is_terminal:
        with console.pager(styles=True):
            console.print(out)
    else:
        console.print(out)


__all__ = ["show"]
