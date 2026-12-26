"""
Errors raised by spacetar.
"""


class SpacetarError(Exception):
    """
    The base class for every error spacetar raises on purpose.
    """


class ParseError(SpacetarError):
    """
    A chemical formula could not be parsed.
    """


class DataError(SpacetarError):
    """
    The data behind the database is inconsistent.
    """


__all__ = ["DataError", "ParseError", "SpacetarError"]
