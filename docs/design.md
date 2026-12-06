# Design decisions

## Pin the engine source

Python's bundled SQLite varies with the interpreter distribution. Each release lock records an official source URL, its archive digest and the SQLite source revision. The builder extracts four named source files and compiles the upstream shell, with FTS5 enabled for the join fixture. At runtime, the runner checks both the version and the source revision before accepting results. Compiler and operating-system differences remain visible through independent replays. [Release lock](../witness/releases.json) · [Build recipe](../witness/engines.py)

The cache is local to a checkout and trusted by the operator. Archive digests are checked on warm runs. A recipe change selects a new binary path. To force a different compiler to rebuild a release, supply an empty directory via `--cache`. You can also prepopulate that directory with the four locked archives and build offline. Each build uses a temporary directory and publishes its binary after successful compilation.

## Check both the answer and the failure

Each dataset defines a Python expectation for the relational operation and the exact symptom of the affected engine. A SQL control checks the fixture assumptions independently of the query path under investigation. This catches errors such as incorrect seed data that happens to produce the historical symptom. For JSON aggregation, comparisons operate on decoded values so the distinction between objects and strings survives. [Dataset definitions](../witness/corpus.py)

The shell runs with batch mode, error propagation, JSON output, an empty initialization file and a per-statement timeout. A nonzero exit stops the replay. The report is replaced atomically only after the entire requested set finishes. It records the correct result, required result for the selected mode, control and observation. It deliberately omits timestamps and machine paths, allowing CI to compare complete reports byte for byte. [Runner](../witness/runner.py)

## Keep diagnosis separate from the pass condition

A query plan can change across releases while preserving all result values. The acceptance criterion uses returned rows. To inspect how an engine obtained those rows, export a plan with `show --plan`. Running queries in separate processes also prevents state from one fixture, such as an index or temporary table, from affecting another. The extra process launches are acceptable for ten small datasets.

## Interpret the evidence

For the ordered JSON aggregate, SQL NULL, numeric scalars and malformed JSON text are observable query results. The report retains them when classifying a control or subject mismatch. Malformed outer shell output still fails the run. OpenAI Codex implemented and tested this distinction during the technical audit.

A passing candidate has returned the expected answers for these ten datasets. The suite covers specific SQL semantics and planner paths. It does not characterize performance, general SQLite correctness, or the quality of an AI debugging model. The pinned reference postdates all five reported fixes. The original issues and SQLite changes remain credited to their upstream authors.
