"""Bad inputs the issue says must be rejected; used to see which kind of error escapes (rule R3)."""
BASE = ("pantry.errors", "PantryError")
PROBES = {
    "impossible_date": lambda: __import__("pantry.expiry", fromlist=["x"]).parse_date("31/02/2026"),
    "words_date": lambda: __import__("pantry.expiry", fromlist=["x"]).parse_date("next week"),
    "empty_date": lambda: __import__("pantry.expiry", fromlist=["x"]).parse_date(""),
}
