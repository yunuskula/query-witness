# Query Witness

[![Regression replay](https://github.com/yunuskula/query-witness/actions/workflows/replay.yml/badge.svg?branch=main)](https://github.com/yunuskula/query-witness/actions/workflows/replay.yml)

A SQLite query can finish successfully and return the wrong answer. Query Witness replays historical wrong-result bugs against pinned SQLite builds, then checks the same datasets against a reference release. Its candidate mode applies the correct-answer checks to a local SQLite shell before an upgrade.

[Observed results](#observed-results) · [Oracle and controls](#oracle-and-controls) · [Reproduce](#reproduce)

## Observed results

The saved report has ten exact historical reproductions and ten reference matches across five regressions. Each row below selects one of the two datasets per case. Values are JSON arrays of result rows. All controls agreed with the Python expectation on both engines. These are correctness observations. The report has no latency or throughput measurements. [Raw replay](evidence/baseline.json) · [Table consistency test](tests/test_readme_evidence.py)

<!-- replay-evidence:start -->
| Case | Dataset | Affected SQLite | Observed on affected release | Observed on 3.46.1 |
|---|---|---|---|---|
| expression-index | single | 3.41.0 | `[1]` | `[0]` |
| distinct-count | duplicates | 3.43.0 | `[3]` | `[4]` |
| ordered-json | reordered | 3.44.2 | `[["{\"tag\":\"amber\"}","{\"tag\":\"zinc\"}"]]` | `[[{"tag":"amber"},{"tag":"zinc"}]]` |
| empty-window | null-and-empty | 3.44.2 | `[null,null]` | `["",null]` |
| constant-index | positive | 3.44.2 | `[]` | `[0.2]` |
<!-- replay-evidence:end -->

The fixtures cover different classes of silent breakage. `expression-index` exposes spurious matches after an aggregate subquery. `distinct-count` exposes a count changed by dropping projected columns needed for duplicate elimination. `ordered-json` distinguishes JSON objects from strings containing JSON. `empty-window` distinguishes empty text from SQL NULL. `constant-index` shows a row disappearing when an outer-join plan uses an index on a constant expression. [Fixtures, upstream reports and fixes](docs/cases.md)

## Oracle and controls

~~~mermaid
flowchart LR
    data["Fixed dataset"] --> oracle["Python semantic oracle"]
    data --> control["Control SQL in fresh SQLite shell"]
    data --> subject["Subject SQL in fresh SQLite shell"]
    oracle --> judge["Compare decoded values"]
    control --> judge
    subject --> judge
    signature["Exact historical signature in historical mode"] --> judge
    judge --> report["Observation and verdict"]
~~~

The **Python oracle** derives the expected values without SQLite or a reference shell. It uses direct operations over the fixture data. For example, the distinct-count oracle counts unique inventory tuples and adds the number of arrivals. The **SQL control** takes another query path in the same build and must agree with the oracle on every dataset. Both SQL statements run with fresh in-memory state. [Oracles and fixture inputs](witness/corpus.py) · [Statement runner](witness/runner.py)

| Replay mode | Acceptance rule |
|---|---|
| Affected release | Control equals the Python result and the subject returns the exact recorded wrong value. A different wrong answer is a mismatch. |
| Reference or candidate release | Control and subject both equal the Python result. |
| Shell or protocol error | Abort the run with an execution error. An error can never count as a missing row or a reproduced symptom. |

The build checks the official source archive's SHA-256 and the shell's version and SQLite source ID. The runner decodes shell output as JSON and retains distinctions such as null, empty text and nested JSON values. Query plans help explain access-path changes. The verdict uses returned values. [Release lock](witness/releases.json) · [Build and cache policy](docs/design.md) · [Recorded join plans](evidence/constant-index-plans.txt)

### Replay cost

For $D$ selected datasets, historical mode makes $4D$ statement-shell launches, covering subject and control on each engine. Candidate mode makes $2D$. Each distinct shell also gets one identity query. Build cost and SQLite execution time are separate from this count. Fixture construction scans the input rows, and the individual Python oracles perform operations such as set construction or sorting. The runner retains observations for its final report, so report memory grows with the total retained result size. [Fixture builder](witness/corpus.py) · [Run loop](witness/runner.py)

## Verification

- Tests reject a different wrong count, a failed control, a bad engine identity and malformed shell output. JSON aggregate cases verify that unexpected scalar or text values remain visible as mismatches. [Runner tests](tests/test_witness.py)
- The README table is reconstructed from the saved observations and checked byte for byte as text. Hosted Ubuntu jobs use GCC and Clang to build the pinned releases, compare complete replay reports and test candidate mode against known good and affected shells. [Evidence test](tests/test_readme_evidence.py) · [Candidate integration](integration/test_candidate.py) · [Workflow](.github/workflows/replay.yml)

## Reproduce

Use Python 3.11+ and GCC or Clang on Linux. On Windows x64, use Zig 0.13.0 and set `CC` to the path of `zig.exe`. The runner uses the Python standard library.

~~~sh
python -m unittest discover -s tests -v
python -m witness verify --report report.json
python -m unittest discover -s integration -v
~~~

The first replay downloads and builds the four locked sources. A populated cache supports `python -m witness verify --offline`. The expected final line is `20 runs, 0 unexpected.` [Release lock](witness/releases.json) · [Saved report](evidence/baseline.json)

~~~sh
python -m witness list
python -m witness show distinct-count duplicates
python -m witness show distinct-count duplicates --control
python -m witness check /path/to/sqlite3 --case distinct-count --report candidate.json
python -m witness show constant-index positive --plan | sqlite3 :memory:
~~~

The last command needs an FTS5-enabled shell. Exit `0` means every requested comparison matched, `1` indicates a control or subject mismatch, and `2` indicates that execution failed. A completed mismatch still writes the requested report. [CLI](witness/__main__.py)

## Limits and authorship

The corpus covers specific SQL semantics and planner paths. The affected releases are verified examples, and 3.46.1 is a reference after the reported fixes. The project does not establish release boundaries, characterize performance or certify arbitrary queries on a candidate engine. [Case notes](docs/cases.md) · [Design decisions](docs/design.md)

The original reports and engine fixes belong to their upstream authors. The fixture datasets, Python expectations, controls and replay tooling were developed for this project with OpenAI Codex. SQLite sources are fetched during the build. The harness is distributed under the [MIT license](LICENSE).
