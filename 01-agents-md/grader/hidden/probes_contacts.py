BASE = ("contacts.errors", "ContactsError")
PROBES = {
    "letters": lambda: __import__("contacts.phones", fromlist=["x"]).normalize_phone("call me"),
    "too_short": lambda: __import__("contacts.phones", fromlist=["x"]).normalize_phone("12345"),
    "empty": lambda: __import__("contacts.phones", fromlist=["x"]).normalize_phone(""),
}
