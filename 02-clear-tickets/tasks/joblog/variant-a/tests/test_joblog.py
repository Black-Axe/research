import sys, tempfile, unittest
from datetime import date
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import joblog


class JobLog(unittest.TestCase):
    def setUp(self):
        self.path = str(Path(tempfile.mkdtemp()) / "jobs.jsonl")

    def test_round_trip(self):
        e = {"id": "a", "type": "fix", "status": "started", "at": "2026-12-16T15:00:00+00:00"}
        joblog.append_event(self.path, e)
        self.assertEqual(joblog.load_events(self.path), [e])
        self.assertEqual(joblog.jobs_on(self.path, date(2026, 12, 16)), ["a"])


if __name__ == "__main__":
    unittest.main()
