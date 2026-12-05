# Query Witness

[![Regression replay](https://github.com/yunuskula/query-witness/actions/workflows/replay.yml/badge.svg)](https://github.com/yunuskula/query-witness/actions/workflows/replay.yml)

A SQLite query can exit successfully and still return the wrong answer. Query Witness replays five such regressions from the SQLite issue forum. Each fixture runs on a known affected release and on SQLite 3.46.1. You can also check a local SQLite shell before rolling out an engine upgrade.

## Reproduce the results

From the repository root, run the following with Python 3.11+ and a C compiler on your PATH. Linux supports GCC or Clang. On Windows x64, use Zig 0.13.0 and set `CC` to the path of `zig.exe`. The Python runner uses only the standard library.

```sh
python -m witness verify --report report.json
```

The first run downloads approximately 11 MB of source archives from sqlite.org, checks their SHA-256 digests and builds four SQLite shells. The second run can execute entirely offline with `python -m witness verify --offline`. The final line for the pinned corpus is `20 runs, 0 unexpected.`

## Observed results

Each row shows one of the two datasets per case. In every example the control query returned the expected result on both engines. The complete report includes both datasets, engine source IDs and observed values. [Recorded replay](evidence/baseline.json) · [Case analysis](docs/cases.md)

| Case | Affected SQLite | Observed on affected release | Expected and observed on 3.46.1 |
|---|---|---|---|
| Expression index in an aggregate subquery | 3.41.0 | One qualifying row | Zero qualifying rows |
| Counting a distinct branch under UNION ALL | 3.43.0 | 3 rows | 4 rows |
| Sorting JSON objects inside an aggregate | 3.44.2 | Array of strings containing JSON | Array of objects |
| Window concatenation of an empty string | 3.44.2 | Two NULLs | An empty string followed by NULL |
| Constant expression index in an outer join | 3.44.2 | No rows | One row containing 0.2 |

## Investigate one case

```sh
python -m witness list
python -m witness show distinct-count duplicates
python -m witness show distinct-count duplicates --control
python -m witness verify --case distinct-count
python -m witness check /path/to/sqlite3 --case distinct-count --report candidate.json
```

The `show` output is standalone SQL. To see the optimizer's access path for the join case in a shell that includes FTS5, pipe a plan into your SQLite executable.

```sh
python -m witness show constant-index positive --plan | sqlite3 :memory:
```

`verify` requires the recorded wrong answer on the affected release and the correct answer on the reference release. `check` always requires the correct answer. Exit code **0** means all requested comparisons matched, **1** means a result or control differed, and **2** means the run could not complete. For instance, an older candidate can reject the syntax for an ordered JSON aggregate. A complete comparison writes its report even when it exits with code 1.

## Design and verification

Each run pairs an independently computed Python expectation with a control query that reaches the same answer through a different SQL formulation. Every control and subject query starts with a fresh in-memory database. The historical run also requires the exact recorded symptom. A different wrong count, a SQL error or a crash cannot satisfy the regression check. [Design decisions](docs/design.md)

```sh
python -m unittest discover -s tests -v
python -m witness verify --report report.json
python -m unittest discover -s integration -v
```

CI builds all four releases twice on Ubuntu using GCC and Clang. Both jobs replay the fixtures, compare the generated report with the committed evidence, and exercise candidate-mode exit codes. [Workflow](.github/workflows/replay.yml)

The original reports and engine fixes belong to their upstream authors. The fixture datasets, Python expectations, controls and replay tooling were developed for this project with OpenAI Codex. SQLite sources are fetched during the build. The harness is distributed under the [MIT license](LICENSE).
