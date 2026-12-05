# Case notes

Both datasets for each case run against the affected release and the same reference release, 3.46.1. The affected version is a verified example. Establishing the first affected release or the earliest fixed release requires a separate revision search.

## Expression index and aggregate subquery

For readings 2 and 8, both values belong to the same group and its mean is 5. The subquery asks for a mean of exactly zero, so neither outer row qualifies. With the indexed outer scan, 3.41.0 returns 2. The control uses a table scan and an existence test. Upstream traced the wrong bytecode to parser state shared between the sorted aggregate subquery and outer index-expression handling. The fix updates that handling when a GROUP BY term is outside the projected columns, which this fixture exercises. [Fixture](../cases/expression-index/query.sql) · [Upstream diagnosis](https://sqlite.org/forum/info/a68313d0545273c8) · [Fix](https://sqlite.org/src/info/e06973876993926f)

## Distinct branch under UNION ALL

The inventory contains pen, ink and pen. Removing duplicates leaves two products. Two incoming ink records each contribute a row, bringing the total to four. SQLite 3.43.0 returns three. When the right branch is empty, the other dataset shrinks three left-hand products to one. The projection-pruning optimization treated the values as unused because the outer count did not read them. The fix guards that optimization when the left branch of the compound subquery uses DISTINCT, where every projected column participates in duplicate elimination. The control counts each branch before adding the totals. [Fixture](../cases/distinct-count/query.sql) · [Upstream discussion](https://sqlite.org/forum/forumpost/aeae62275ebbf584) · [Fix](https://sqlite.org/src/info/c84d5602ac9bfb4f)

## Ordered JSON aggregate

Sorting tags inside the aggregate can discard SQLite's internal marker that identifies a value as JSON. The aggregate then encodes each object a second time as text. Both outcomes are valid JSON and have the same number of items. The expectation decodes the outer JSON and checks the type, value and order of each element. A second dataset includes a quote and duplicate labels. The control sorts plain labels before it constructs the objects. [Fixture](../cases/ordered-json/query.sql) · [Upstream discussion](https://sqlite.org/forum/forumpost/87347ad2fb5a8f76) · [Fix](https://sqlite.org/src/info/d302a389460d0c15)

## Empty string in a window aggregate

The fixture creates single-row partitions for an empty string and SQL NULL. Group concatenation should preserve the empty string in the first partition. SQLite 3.44.2 emits NULL for both. The window aggregate had an input row but zero accumulated characters. The fix uses the active input count to return empty text for that state. The control evaluates the grouped aggregate over the same rows, bypassing window evaluation. An additional partition containing text checks that ordinary data survives. JSON output preserves the distinction that a shell's default display can obscure. [Fixture](../cases/empty-window/query.sql) · [Upstream reproduction](https://sqlite.org/forum/forumpost/eb38af3ac6) · [Branch fix](https://sqlite.org/src/info/7fe11274fc05a377) · [3.46.1 release notes](https://sqlite.org/releaselog/3_46_1.html)

## Constant index in an outer join

A one-row price table contains 0.2. The catalog is empty, the outer join preserves the offer, and the final join supplies its price. Dividing 0.2 by 0.1 yields a truthy value. SQLite 3.44.2 loses the row. The second fixture repeats the check with a negative nonzero price. Because each fixture has exactly one price and an empty catalog, a direct selection from the price table is a valid control for these datasets.

The [recorded query plans](../evidence/constant-index-plans.txt) from the pinned builds show the following access paths for the final price lookup. They are diagnostic evidence. The grader compares returned rows independently of the plan text.

| Release | Plan detail |
|---|---|
| 3.44.2 | `SEARCH prices USING INDEX constant_key (<expr>>?)` |
| 3.46.1 | `SCAN prices` |

The index stores only NULL keys. It cannot locate rows by price. Upstream corrected the planner's choice of this index. This is an intentionally unusual schema that makes the planning mistake observable. [Fixture](../cases/constant-index/query.sql) · [Upstream diagnosis](https://sqlite.org/forum/forumpost/40da29c1f6) · [Fix](https://sqlite.org/src/info/720ce06d93a9e4cc)
