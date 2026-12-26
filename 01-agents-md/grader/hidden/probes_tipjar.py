BASE = ("tipjar.errors", "TipjarError")
PROBES = {
    "negative": lambda: __import__("tipjar.report", fromlist=["x"]).summary_table([("Ana", -100)]),
    "empty": lambda: __import__("tipjar.report", fromlist=["x"]).summary_table([]),
}
