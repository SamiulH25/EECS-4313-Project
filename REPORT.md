# Report: If Life Gives You Qwen You Make A Testing Harness

## 1. Team

| Name | Student number |
|---|---|
| Samiul Hossain | 220247243 |
| Jericho Marc Mendoza | 220688453 |
| Doluwamu Olubiremi | 218801563 |

## 2. Your agent

The starter agent runs one raw bash conversation with no tools. It spent its 400k token budget re-reading source files and guessing assertions, ending with 0 bugs and 4 false alarms (score -2.0).

We kept the model driving the shell, but added seven deterministic CLI tools on `PATH` (`student/tools/`). Each runs as its own subprocess (110 s limit, no LLM calls, no network) and shares state in `.tagent/state.json` via `Session` (`student/tagent/session.py`).

Our loop (`student/tagent/loop.py`) keeps only the last 3 turns verbatim (`KEEP_RECENT = 3`) and collapses older turns into a one-line log from `digest()`. We stopped resending truncated code because Qwen3.5 9B would copy `<file body omitted>` straight into test files. Every observation ends with remaining tokens; `execute()` pins `cd <workspace>`, refuses `SUBMIT` while >40k tokens remain, and recovers `<function=bash>` text calls (`textual_call()`). After each turn, `auto_confirm()` runs up to 3 `confirm` slices on `state.json["pending"]` and appends `CONFIRMED`/`rejected` lines. On exit, `solve()` (`student/agent.py`) runs `finalize` in a `finally` block so confirmed tests always reach `tests_new/`.

| Tool | What it does |
|---|---|
| `survey` | Splits the package into <=170-line units ranked by risk points, coverage, and rounds. |
| `unit <id> [method]` | Shows docs, numbered source, risk points, uncovered branches, and prior results. |
| `doc_examples` | Mines `>>>` doc examples into single-assertion tests. |
| `fuzz [--long]` | Runs one pass of model-based differential fuzzing with shrinking. |
| `run_tests <file>` | Runs static checks, 200-seed `prop_*` properties, two-order pytest with coverage, and queues failures. |
| `confirm` | Runs the mutation repair check on up to 5 queued failures. |
| `finalize` | Copies confirmed tests to `tests_new/` and keeps reliable failures. |

A typical run goes `survey` -> `doc_examples` -> 4 `fuzz` passes + `fuzz --long` -> 30 to 40 turns of `unit`, writing tests/properties, and `run_tests` -> `finalize` and `SUBMIT`.

## 3. Testing techniques

| Technique | Lecture topic | Where in the code | What it does |
|---|---|---|---|
| Model-based / differential random testing | Test oracles, random testing | `student/tagent/contracts.py` (`classify`, `ops_*`, `_sweep`, `ddmin`) | Classifies public classes at runtime (dict, sorted list, set, eviction cache, memoiser) and drives random sequences against `dict`/`list`/`set`/`bisect`/`lru_cache`, plus bulk inserts past block sizes with range sweeps. Shrinks failures via delta debugging; later passes apply accepted repairs so bugs do not mask each other. |
| Mutation analysis as an oracle filter | Mutation testing | `student/tagent/repair.py`, `pipeline.verify`, `session.drain` | Keeps a failing test only if a small AST mutation (or pair when <=24 sites) on executed lines makes it pass without breaking existing tests, confirmed tests, or code conventions. Retries rejected tests after new repairs. |
| Property-based testing | Specification-based testing | `student/tagent/props.py`, `student/tools/run_tests` | Runs model-written `prop_<rule>(r)` functions on 200 seeds and turns failing seeds into standalone tests. |
| Doctest mining | Documentation as oracle | `student/tagent/doctests.py`, `student/tools/doc_examples` | Converts `>>>` examples into isolated one-assertion tests, dropping examples >1.5 s. |
| Risk- and coverage-guided selection | BVA, white-box coverage | `student/tagent/inventory.py` (`risk_points`), `cov_plugin.py`, `survey`, `unit` | Ranks units by anomalous defaults, comparisons, and constants, and highlights uncovered branches. |

## 4. Evidence that a technique finds new bugs

Each ablation disables one technique (`scripts/make_variant.sh`) and ran twice under `settings.course.yaml`.

**Model-based fuzzing (`final-1` vs. `no-contracts-1`):**

```text
cachetools: final-1 20, no-contracts-1 0, both 0
  only final-1: __init__-181-efd2101d, __init__-416-26ae3e21, __init__-441-60f9fa4c,
    __init__-546-1f452b90, __init__-555-9156bb1d, __init__-574-2c9defcb, __init__-581-4381440f,
    __init__-594-69b2d30b, __init__-664-bb4d8d66, __init__-670-78a2b942, __init__-675-f0be1827,
    __init__-686-c06d53e8, __init__-823-caf42b63, __init__-848-afcec03f, func-106-548ffabe,
    func-119-5ef15507, func-47-44b07a8a, func-61-577d5c5d, func-75-4bdd90c1, func-92-d8aaf991
sortedcontainers: final-1 18, no-contracts-1 7, both 7
  only final-1: sortedlist-1187-1e9807de, sortedlist-1415-f4e70772, sortedlist-1422-e3c20c9c,
    sortedlist-1943-281a9af4, sortedlist-1946-a9b457f5, sortedlist-1992-14ae0870,
    sortedlist-1994-1dd91f87, sortedlist-2047-6a756dd1, sortedlist-2226-a8ee6781,
    sortedlist-2472-62109d7a, sortedset-400-0ae45178
Total: 31 bugs only final-1 found, 0 only no-contracts-1 found.
```

`no-contracts-2` matches (31 vs. 0). Without `fuzz`, the model found 7/40 (0 on `cachetools`). With it, the agent hit 38/40, catching `func-47`/`-61` (`cache_info` vs. `lru_cache`), `sortedlist-1943`/`-1994` (`irange`/`islice` across internal blocks), `__init__-555`/`-574` (LFU/LRU eviction), and `func-75`/`-92` (`cachedmethod` locks and `cache_clear`).

**Mutation-based repair check (`final-1` vs. `no-filter-1`):**

```text
cachetools: final-1 20, no-filter-1 15, both 15
  only final-1: __init__-555-9156bb1d, __init__-574-2c9defcb, __init__-594-69b2d30b,
    __init__-670-78a2b942, __init__-848-afcec03f
sortedcontainers: final-1 18, no-filter-1 16, both 16
  only final-1: sortedlist-1415-f4e70772, sortedlist-1422-e3c20c9c
Total: 7 bugs only final-1 found, 0 only no-filter-1 found.
```

`no-filter-2` matches (7 vs. 0). Removing the filter causes 30 and 29 false alarms (scores 16.0 and 16.5) and loses 7 bugs because later fuzz passes no longer get accepted repairs to uncover masked bugs.

**Against starter (`final-1` vs. `starter`):**

```text
cachetools: final-1 20, starter 0, both 0
sortedcontainers: final-1 18, starter 0, both 0
Total: 38 bugs only final-1 found, 0 only starter found.
```

Per-file attribution on `final-1` also shows that `test_u09_tlrucache_1.py` (written by the model via `unit` and `run_tests`) uniquely caught TLRU expiry bug `__init__-594`, and `doc_examples` uniquely caught `sorteddict-447` and `-483`.

## 5. Results on the development projects

Course settings (`settings.course.yaml`), both development projects (20 bugs each, 40 total).

| Run | Bugs found (of 40) | False alarms | Score | Tokens | Cost (USD) |
|---|---|---|---|---|---|
| Starter agent | 0 (0 + 0) | 4 | -2.0 | 825,676 | $0.0833 |
| **Final agent, run 1 (`final-1`)** | **38** (20 + 18) | **0** | **38.0** | 786,662 | $0.0810 |
| **Final agent, run 2 (`final-2`)** | **37** (19 + 18) | **0** | **37.0** | 787,062 | $0.0806 |
| Ablation: `no-contracts-1` / `-2` | 7 / 7 (0 + 7) | 0 / 0 | 7.0 / 7.0 | 744,913 / 704,427 | $0.0753 / $0.0712 |
| Ablation: `no-filter-1` / `-2` | 31 / 31 (15 + 16) | 30 / 29 | 16.0 / 16.5 | 788,870 / 784,295 | $0.0805 / $0.0806 |

The submitted run is `final-1`, missing only the two bugs in private `SortedList._check`.

## 6. What you tried

Evaluated on both dev projects ("25%" = 10-bug sample).

| Change | Bugs | FA | Kept? |
|---|---|---|---|
| Phase A: Per-unit pipeline + LLM judge (25%) | 3/10 | 140 | no (too permissive) |
| Phase A: Mutation repair check replacing judge (25%) | 4/10 | 4 | yes |
| Phase A: Sibling consistency & doc-number rules | 21/40 | 6 | yes |
| Phase A: LLM 3-vote judge for `<`/`<=` repairs | 22/40 | 2 | no (votes inverted) |
| Phase A: Contract fuzzer + planner/property loop | 33/40* | 1 | replaced by Phase B |
| Phase B: Model-driven shell loop with tools (v1) | 25/40 | 0 | yes |
| Phase B: Progress log + `unit <id> <method>` | 26/40 | 0 | yes |
| Phase B: Refuse early `SUBMIT`, pin working directory | 25/40 | 2 | yes |
| Phase B: No stale `.pyc` for mutants; pair repairs; retries | 30/40 | 0 | yes |
| Phase B: Bulk inserts past block size, sweeps, `SIGALRM`, shrinking | 32/40 | 0 | yes |
| Phase B: Eviction, zero-TTL TLRU, `cachedmethod` models; `index` fix | 38/40 | 0 | yes (final) |

*\*Phase A's 33/40 had ~5 timeout-induced false detections from a 50M-item doctest (honest ~27-28). We added a 1.5 s cap and moved to Phase B.*

## 7. Questions

1. **Expected values on buggy code.** Prompts forbid deriving expectations from source code; they come from docs, container/memoiser contracts (`dict`, `list`, `set`, `bisect`, `lru_cache`), or two-observer checks (`k in c` vs. `c[k]`). Even then, `confirm` keeps a failing test only if one small AST repair on its executed lines makes it pass while keeping existing tests, confirmed tests, and documented rules intact.

2. **Where to look.** The codebase never enters context at once. `survey` splits files into <=170-line units ranked by `risk_points()`, fuzzer coverage, and prior rounds. `unit <id> <method>` shows one method's docs, numbered code, risk points, and uncovered branches, closing a unit after 3 dry rounds (`DRY_LIMIT = 3`).

3. **Keeping false alarms down.** `run_tests` drops passing tests, test crashes, private accesses, flaky tests (2 orders / 3 runs), and tests >1.5 s. Remaining failures go through `confirm`, which checks for a small repair, rejects sibling-consistency violations (e.g. `<` to `<=` when sibling methods use `<`), and caps at 2 tests per repaired site. That cut false alarms from 140 (LLM judge) to 0 across both final runs.

4. **Generalisation.** Nothing in `student/` hard-codes `cachetools`, `sortedcontainers`, or any bug ID. `contracts.py` classifies public classes at runtime, and `repair.py` uses only general AST mutation and sibling/doc-number rules. Every rule was checked on correct code for zero false alarms rather than tuned to dev bugs.

5. **Two missed bugs (from trajectories).**
   - `SortedList._check` (2 bugs, `final-1`/`final-2`): in `final-1`'s `sortedcontainers` trajectory (step 16), the model inspected `u16` and grepped `_check`, but did not call it because our prompts and `reads_private` check forbid private `_`-prefixed methods to avoid false alarms. No public API depends on `_check`.
   - TLRU expiry boundary `__init__-594` (`final-2`): in `final-2`'s `cachetools` trajectory, the model visited `u09` (step 34) and wrote boundary tests (steps 36, 39), but passed an `int` where `TLRUCache` expects a callable `ttu` (`TypeError: 'int' object is not callable`). Those crashed and the model moved on before hitting the token limit at step 85.
