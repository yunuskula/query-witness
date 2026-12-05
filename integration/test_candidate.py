"""Use the real cached binaries produced by the pinned replay."""
import contextlib
import io
import unittest

from witness.__main__ import main
from witness.engines import prepare
from witness.runner import query


class CandidateTests(unittest.TestCase):
    def check(self, version):
        binary = prepare(version, offline=True)
        with contextlib.redirect_stdout(io.StringIO()):
            return main(["check", str(binary), "--case", "distinct-count"])

    def test_affected_release_fails_as_candidate(self):
        self.assertEqual(self.check("3.43.0"), 1)

    def test_reference_passes_as_candidate(self):
        self.assertEqual(self.check("3.46.1"), 0)

    def test_unsupported_sql_reports_execution_error(self):
        binary = prepare("3.41.0", offline=True)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["check", str(binary), "--case", "ordered-json"]), 2)

    def test_new_database_for_each_statement(self):
        binary = prepare("3.46.1", offline=True)
        query(binary, "CREATE TABLE private_state(id INTEGER);")
        self.assertEqual(query(binary, "SELECT name AS value FROM sqlite_schema;"), [])
