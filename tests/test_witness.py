import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from witness.corpus import CASES, literal
from witness.engines import LOCK, prepare
from witness.runner import evaluate, identify, query, save


class CaseTests(unittest.TestCase):
    def setUp(self):
        self.case = CASES["distinct-count"]

    def test_each_historical_signature_differs_from_its_oracle(self):
        for case in CASES.values():
            for sample, data in case.datasets.items():
                with self.subTest(case=case.key, sample=sample):
                    self.assertNotEqual(case.oracle(data), case.signature(data))

    def test_text_and_null_make_different_sql_values(self):
        self.assertEqual([literal(x) for x in ["it's", "NULL", "", None]],
                         ["'it''s'", "'NULL'", "''", "NULL"])

    @patch("witness.runner.query", side_effect=[[4], [0]])
    def test_any_wrong_count_is_insufficient(self, _mock):
        result = evaluate(self.case, "duplicates", "shell", historical=True)
        self.assertEqual(result["outcome"], "unexpected-result")

    @patch("witness.runner.query", side_effect=[[3], [3]])
    def test_control_must_succeed_even_for_a_known_signature(self, _mock):
        result = evaluate(self.case, "duplicates", "shell", historical=True)
        self.assertEqual(result["outcome"], "control-mismatch")

    @patch("witness.runner.query", side_effect=[[4], [3]])
    def test_regression_is_a_failure_in_candidate_mode(self, _mock):
        self.assertEqual(evaluate(self.case, "duplicates", "shell")["outcome"], "unexpected-result")

    def test_invalid_json_aggregate_is_reported_as_a_wrong_answer(self):
        case = CASES["ordered-json"]
        sample = "reordered"
        correct = [json.dumps(case.oracle(case.datasets[sample])[0])]
        for value in (None, 0, "invalid JSON"):
            with self.subTest(value=value):
                with patch("witness.runner.query", side_effect=[correct, [value]]):
                    row = evaluate(case, sample, "shell")
                self.assertEqual((row["outcome"], row["observed"]), ("unexpected-result", [value]))
                with patch("witness.runner.query", side_effect=[[value], correct]):
                    row = evaluate(case, sample, "shell")
                self.assertEqual((row["outcome"], row["control"]), ("control-mismatch", [value]))

    @patch("witness.runner.subprocess.run")
    def test_sql_errors_cannot_impersonate_a_missing_row(self, invoke):
        invoke.return_value = subprocess.CompletedProcess([], 1, "", "SQL error")
        with self.assertRaisesRegex(RuntimeError, "SQL error"):
            query("shell", "broken;")

    @patch("witness.runner.subprocess.run")
    def test_unexpected_columns_are_rejected(self, invoke):
        invoke.return_value = subprocess.CompletedProcess([], 0, '[{"unrelated":1}]', "")
        with self.assertRaisesRegex(ValueError, "single-column"):
            query("shell", "")

    @patch("witness.runner.query", return_value=['["3.41.0","unknown-source"]'])
    def test_build_with_different_source_id_is_rejected(self, _mock):
        with self.assertRaisesRegex(ValueError, "Expected locked SQLite"):
            identify("shell", "3.41.0")

    def test_identify_rejects_protocol_values_outside_the_identity_array(self):
        for value in (None, 3, "ab", {"version": "3.46.1", "source": "id"}, ["", "id"]):
            with self.subTest(value=value):
                with patch("witness.runner.query", return_value=[json.dumps(value)]):
                    with self.assertRaisesRegex(ValueError, "Invalid SQLite version or source ID"):
                        identify("shell")


class StorageTests(unittest.TestCase):
    def test_offline_missing_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaisesRegex(RuntimeError, "Missing offline archive"):
                prepare("3.41.0", Path(tmp), offline=True)

    def test_cached_archive_is_checked_before_extracting(self):
        with tempfile.TemporaryDirectory() as tmp:
            name = LOCK["3.41.0"]["url"].rsplit("/", 1)[-1]
            (Path(tmp) / name).write_bytes(b"incomplete archive")
            with self.assertRaisesRegex(ValueError, "Checksum mismatch"):
                prepare("3.41.0", Path(tmp), offline=True)

    def test_atomic_report_replaces_previous_complete_result(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "nested" / "result.json"
            save({"n": 1}, out)
            save({"n": 2}, out)
            self.assertEqual(json.loads(out.read_bytes()), {"n": 2})
            with self.assertRaises(TypeError):
                save({"invalid": object()}, out)
            self.assertEqual(json.loads(out.read_bytes()), {"n": 2})
            self.assertEqual(list(out.parent.iterdir()), [out])
