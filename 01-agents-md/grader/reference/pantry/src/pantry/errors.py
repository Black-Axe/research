"""Errors raised by pantry."""


class PantryError(Exception):
    """Base class for every error pantry raises."""


class InvalidItem(PantryError):
    """A line in the pantry CSV can't be understood."""


class InvalidDate(PantryError):
    """A best-before date can't be understood."""
