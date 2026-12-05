import json
from pathlib import Path
import unittest

from witness.corpus import CASES, REFERENCE


ROOT = Path(__file__).resolve().parents[1]


class ReadmeEvidenceTest(unittest.TestCase):
    def test_documented_examples_match_the_complete_replay(self):
        report = json.loads((ROOT / "evidence/baseline.json").read_text(encoding="utf-8"))
        rows = {(row["case"], row["sample"], row["engine"]): row for row in report["runs"]}
        expected_keys = {
            (case.key, sample, engine)
            for case in CASES.values()
            for sample in case.datasets
            for engine in (case.affected, REFERENCE)
        }
        self.assertEqual(len(rows), len(report["runs"]))
        self.assertEqual(set(rows), expected_keys)

        def cell(value):
            return "`" + json.dumps(value, separators=(",", ":"), ensure_ascii=False) + "`"

        table = [
            f"| Case | Dataset | Affected SQLite | Observed on affected release | Observed on {REFERENCE} |",
            "|---|---|---|---|---|",
        ]
        for case in CASES.values():
            for index, (sample, data) in enumerate(case.datasets.items()):
                with self.subTest(case=case.key, sample=sample):
                    old = rows[case.key, sample, case.affected]
                    fixed = rows[case.key, sample, REFERENCE]
                    expected = case.oracle(data)
                    self.assertEqual(old["outcome"], "reproduced")
                    self.assertEqual(fixed["outcome"], "matched")
                    for row in (old, fixed):
                        self.assertEqual(row["expected"], expected)
                        self.assertEqual(row["control"], expected)
                    self.assertEqual(old["observed"], case.signature(data))
                    self.assertNotEqual(old["observed"], expected)
                    self.assertEqual(fixed["observed"], expected)
                    if index == 0:
                        table.append(
                            f"| {case.key} | {sample} | {case.affected} | "
                            f"{cell(old['observed'])} | {cell(fixed['observed'])} |"
                        )
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        documented = readme.split("<!-- replay-evidence:start -->", 1)[1]
        documented = documented.split("<!-- replay-evidence:end -->", 1)[0].strip()
        self.assertEqual(documented, "\n".join(table))
        self.assertIn(f"`{len(rows)} runs, 0 unexpected.`", readme)
