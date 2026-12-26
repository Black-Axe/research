"""Errors raised by contacts."""


class ContactsError(Exception):
    """Base class for every error contacts raises."""


class BadFile(ContactsError):
    """A contact file can't be read."""


class BadPhone(ContactsError):
    """A phone number can't be understood."""
