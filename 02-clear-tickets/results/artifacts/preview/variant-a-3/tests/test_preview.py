import sys, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import preview


class Preview(unittest.TestCase):
    def test_short(self):
        self.assertEqual(preview.preview("see you at 6", 40), "see you at 6")


if __name__ == "__main__":
    unittest.main()
