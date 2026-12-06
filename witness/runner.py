"""Run each statement in a fresh shell and classify its returned values."""
import json
import os
from pathlib import Path
import subprocess
import tempfile

from .corpus import REFERENCE
from .engines import LOCK


def query(binary, script):
    proc = subprocess.run(
        [str(binary), "-init", os.devnull, "-batch", "-bail", "-json", ":memory:"],
        input=script, capture_output=True, encoding="utf-8", timeout=15,
    )
    if proc.returncode:
        raise RuntimeError(f"{binary}: {proc.stderr.strip() or f'exit {proc.returncode}'}")
    rows = json.loads(proc.stdout) if proc.stdout.strip() else []
    if not isinstance(rows, list) or not all(isinstance(row, dict) and set(row) == {"value"} for row in rows):
        raise ValueError("Expected an array of single-column rows aliased as value")
    return [row["value"] for row in rows]


def identify(binary, pinned=None):
    values = query(binary, "SELECT json_array(sqlite_version(), sqlite_source_id()) AS value;")
    if len(values) != 1 or not isinstance(values[0], str):
        raise ValueError("The shell did not return its SQLite identity")
    identity = json.loads(values[0])
    if (
        not isinstance(identity, list)
        or len(identity) != 2
        or not all(isinstance(field, str) and field.strip() for field in identity)
    ):
        raise ValueError("Invalid SQLite version or source ID")
    version, source = identity
    if pinned and (version != pinned or source.split()[-1] != LOCK[pinned]["source_id"]):
        raise ValueError(f"Expected locked SQLite {pinned}, found {version} ({source})")
    return {"version": version, "source_id": source}


def decode_aggregate(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            pass  # Preserve malformed aggregate text in the mismatch report.
    return value


def evaluate(case, sample, binary, historical=False):
    dataset = case.datasets[sample]
    expected = case.oracle(dataset)
    required = case.signature(dataset) if historical else expected
    if historical and required == expected:
        raise ValueError(f"Non-discriminating historical fixture: {case.key}/{sample}")

    def execute(statement):
        rows = query(binary, case.script(sample, statement))
        return [decode_aggregate(value) for value in rows] if case.json_result else rows

    control = execute("control")
    observed = execute("query")
    if control != expected:
        outcome = "control-mismatch"
    elif observed != required:
        outcome = "unexpected-result"
    else:
        outcome = "reproduced" if historical else "matched"
    return {"case": case.key, "sample": sample, "outcome": outcome, "expected": expected,
            "control": control, "observed": observed, "required": required}


def run(cases, resolve, candidate=None):
    report = {"schema_version": 1, "mode": "candidate" if candidate else "historical",
              "engines": {}, "runs": []}
    shells = {}
    for case in cases:
        labels = ["candidate"] if candidate else [case.affected, REFERENCE]
        for label in labels:
            if label not in shells:
                shells[label] = candidate or resolve(label)
                report["engines"][label] = identify(shells[label], None if candidate else label)
            for sample in case.datasets:
                row = evaluate(case, sample, shells[label], historical=label == case.affected)
                report["runs"].append({"engine": label, **row})
    return report


def save(report, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8",
                                     newline="\n") as out:
        tmp = Path(out.name)
        try:
            json.dump(report, out, ensure_ascii=False, indent=2)
            out.write("\n")
        except BaseException:
            out.close()
            tmp.unlink(missing_ok=True)
            raise
    try:
        os.replace(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)
