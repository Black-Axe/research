BASE = ("shiftplan.errors", "ShiftplanError")
PROBES = {
    "empty": lambda: __import__("shiftplan.durations", fromlist=["x"]).parse_duration(""),
    "unknown_unit": lambda: __import__("shiftplan.durations", fromlist=["x"]).parse_duration("5d"),
    "zero": lambda: __import__("shiftplan.durations", fromlist=["x"]).parse_duration("0m"),
}
