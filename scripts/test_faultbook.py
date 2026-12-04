"""Regression tests for the fault-book report, with no game files."""

from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from faultbook import RECORD, book


class FaultBookTest(unittest.TestCase):
    def test_each_frame_end_closes_one_recorded_frame(self):
        events = []
        for frame in range(5):
            tick = frame * 1000
            if frame < 3:
                events.append((tick + 100, 7, 0, 0, 1, 1))
            if frame < 4:
                events.append((tick + 200, 8, 0, 0, 2, 11))
            events.append((tick + 900, frame, 0, 0, 1, 0))
        events.append((5100, 9, 0, 0, 1, 1))
        with TemporaryDirectory() as temp:
            path = Path(temp) / "capture.bin"
            path.write_bytes(b"".join(RECORD.pack(*event) for event in events))
            out = StringIO()
            with redirect_stdout(out):
                book(path, 1_000_000)
        report = out.getvalue()
        self.assertIn("4.0 ms (1.0 ms a frame)", report)
        self.assertIn("faults under the guards' lock, per frame 0.6", report)
        self.assertIn("blocks faulting in three frames of four or more: 1, 0.8 faults a frame of 1.4", report)

    def test_take_and_fault_use_counter_order_across_threads(self):
        with TemporaryDirectory() as temp:
            path = Path(temp) / "capture.bin"
            path.write_bytes(b"".join([
                RECORD.pack(200, 7, 0, 0, 2, 1),  # fault appended first
                RECORD.pack(100, 7, 8, 0, 1, 2),  # earlier take on another thread
                RECORD.pack(300, 0, 0, 0, 1, 0),
            ]))
            out = StringIO()
            with redirect_stdout(out):
                book(path, 1_000_000)
        self.assertIn("from a block's taking to its next fault (us): n 1, p50 100.0", out.getvalue())


if __name__ == "__main__":
    unittest.main()
