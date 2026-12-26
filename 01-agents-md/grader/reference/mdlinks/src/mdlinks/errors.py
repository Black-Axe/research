"""Errors raised by mdlinks."""


class MdlinksError(Exception):
    """Base class for every error mdlinks raises."""


class BadDocument(MdlinksError):
    """A Markdown document can't be read."""


class BadFrontMatter(BadDocument):
    """A front matter block can't be parsed."""
