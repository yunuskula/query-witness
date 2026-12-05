"""Small, fixed datasets with independent Python expectations for each query."""
from dataclasses import dataclass
import json
from pathlib import Path
from typing import Callable

CASE_DIR = Path(__file__).resolve().parents[1] / "cases"
REFERENCE = "3.46.1"


@dataclass(frozen=True)
class Case:
    key: str
    affected: str
    source: str
    datasets: dict
    oracle: Callable
    signature: Callable
    json_result: bool = False

    def script(self, sample, statement, plan=False):
        directory = CASE_DIR / self.key
        sql = [(directory / "schema.sql").read_text(encoding="utf-8").strip()]
        for table, rows in self.datasets[sample].items():
            if rows:
                values = ", ".join("(" + ", ".join(map(literal, row)) + ")" for row in rows)
                sql.append(f"INSERT INTO {table} VALUES {values};")
        select = (directory / f"{statement}.sql").read_text(encoding="utf-8").strip()
        sql.append("EXPLAIN QUERY PLAN " + select if plan else select)
        return "\n".join(sql) + "\n"


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, str):
        return "'" + value.replace("'", "''") + "'"
    return str(value)


def average_filter(data):
    values = [value for value, in data["readings"]]
    groups = [[value for value in values if (value < 1) == flag] for flag in (False, True)]
    return [len(values) if any(group and sum(group) == 0 for group in groups) else 0]


def distinct_count(data):
    return [len(set(data["inventory"])) + len(data["arrivals"])]


def tags(data):
    return [{"tag": label} for label, in sorted(data["tags"])]


def empty_window(data):
    return [note for _, note in sorted(data["notes"])]


CASES = {case.key: case for case in (
    Case("expression-index", "3.41.0", "https://sqlite.org/forum/info/a68313d0545273c8",
         {"single": {"readings": [(4,)]}, "multiple": {"readings": [(2,), (8,)]}},
         average_filter, lambda d: [len(d["readings"])]),
    Case("distinct-count", "3.43.0", "https://sqlite.org/forum/forumpost/aeae62275ebbf584",
         {"duplicates": {"inventory": [("pen",), ("ink",), ("pen",)], "arrivals": [("ink",), ("ink",)]},
          "empty-right": {"inventory": [("a",), ("b",), ("c",)], "arrivals": []}},
         distinct_count, lambda d: [1 + len(d["arrivals"])]),
    Case("ordered-json", "3.44.2", "https://sqlite.org/forum/forumpost/87347ad2fb5a8f76",
         {"reordered": {"tags": [("zinc",), ("amber",)]},
          "quotes": {"tags": [("it's blue",), ('a"b',), ('a"b',)]}},
         lambda d: [tags(d)],
         lambda d: [[json.dumps(tag, separators=(",", ":")) for tag in tags(d)]], True),
    Case("empty-window", "3.44.2", "https://sqlite.org/forum/forumpost/eb38af3ac6",
         {"null-and-empty": {"notes": [(2, None), (1, "")]},
          "mixed": {"notes": [(3, "ink"), (1, ""), (2, None)]}},
         empty_window, lambda d: [note or None for note in empty_window(d)]),
    Case("constant-index", "3.44.2", "https://sqlite.org/forum/forumpost/40da29c1f6",
         {"positive": {"prices": [(0.2,)]}, "negative": {"prices": [(-1.5,)]}},
         lambda d: [amount for amount, in d["prices"] if amount], lambda _: []),
)}
