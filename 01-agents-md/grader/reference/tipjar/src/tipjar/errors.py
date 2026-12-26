"""Errors raised by tipjar."""


class TipjarError(Exception):
    """Base class for every error tipjar raises."""


class InvalidSplit(TipjarError):
    """A bill can't be split the way it was asked."""


class InvalidAmount(TipjarError):
    """An amount can't be understood or makes no sense."""
