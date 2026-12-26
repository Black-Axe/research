"""Errors raised by shiftplan."""


class ShiftplanError(Exception):
    """Base class for every error shiftplan raises."""


class InvalidShift(ShiftplanError):
    """A shift doesn't make sense (for example, it ends before it starts)."""


class InvalidDuration(ShiftplanError):
    """A shift length can't be understood."""
