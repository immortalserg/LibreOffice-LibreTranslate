import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from range_translate import plan_range, apply_in_place, TranslationCancelled

class Cell:
    def __init__(self, kind, value):
        self.kind, self.value = kind, value
    def getType(self):
        return SimpleNamespace(value=self.kind)
    def getString(self):
        return self.value
    def setString(self, value):
        self.value = value

class Range:
    def __init__(self):
        self.cells = [Cell("TEXT", "hello"), Cell("VALUE", "42"), Cell("FORMULA", "=A1"), Cell("EMPTY", "")]
    def getRangeAddress(self):
        return SimpleNamespace(StartColumn=0, EndColumn=3, StartRow=0, EndRow=0)
    def getCellByPosition(self, col, row):
        return self.cells[col]

class RangeTests(unittest.TestCase):
    def plan(self, selection, translator=lambda *args: "bonjour"):
        return plan_range(selection, {"url":"http://localhost"}, "en", "fr", translator)
    def test_only_text_changes(self):
        selection = Range()
        changes = self.plan(selection)
        self.assertEqual(changes, [(0, 0, "hello", "bonjour")])
        self.assertEqual(apply_in_place(selection, changes), 1)
        self.assertEqual([c.value for c in selection.cells], ["bonjour", "42", "=A1", ""])
    def test_failure_does_not_modify(self):
        selection = Range()
        def fail(*args):
            raise RuntimeError("offline")
        with self.assertRaises(RuntimeError):
            self.plan(selection, fail)
        self.assertEqual(selection.cells[0].value, "hello")
    def test_changed_source_rejected(self):
        selection = Range()
        changes = self.plan(selection)
        selection.cells[0].value = "edited"
        with self.assertRaises(ValueError):
            apply_in_place(selection, changes)
        self.assertEqual(selection.cells[0].value, "edited")

    def test_cancel_before_write(self):
        for stop in (0, 1, 4):
            selection = Range()
            with self.assertRaises(TranslationCancelled):
                plan_range(selection, {"url":"http://localhost"}, "en", "fr",
                           lambda *args: "bonjour", lambda done, total: done < stop)
            self.assertEqual(selection.cells[0].value, "hello")

    def test_progress_reports_all_cells(self):
        events = []
        plan_range(Range(), {"url":"http://localhost"}, "en", "fr",
                   lambda *args: "bonjour", lambda done, total: events.append((done, total)))
        self.assertEqual(events, [(i, 4) for i in range(5)])
