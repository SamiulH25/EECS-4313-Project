# How Our Testing Agent Works (Plain-English Demo Guide)

**Team:** Samiul Hossain (220247243) & Jericho Marc Mendoza (220688453)  
**Result:** **38/40 bugs found, 0 false alarms (score 38.0)** vs. starter agent **0/40, 4 false alarms (score −2.0)**

---

## 1. The 30-Second Explanation

Imagine dropping a junior developer (a small 9B LLM) into an unfamiliar Python library and saying:  
*"Find the bugs, write tests for them, don't guess wrong (false alarms cost −0.5), and you only get 400k tokens."*

- **The starter agent** gave the model nothing but a raw terminal. It wasted its budget re-reading huge files, guessed expected values from buggy code, and scored **−2.0 (0 bugs, 4 false alarms)**.
- **Our agent** keeps the **exact same setup** — the model is still in the driver's seat choosing every shell command — but we gave it **7 custom command-line tools** on its `PATH`. The tools handle the slow, mechanical work (fuzzing, running tests, checking mutations), while the model decides what to run, reads the reports, inspects risky functions, writes targeted tests/properties, and reacts to feedback.

---

## 2. What Happens Step-by-Step During a Run

1. **Start (`student/agent.py`)**: Creates a shared notebook (`.tagent/state.json`) so all tools remember what's been found, then starts the conversation loop.
2. **Map the codebase (`survey`)**: Splits the project into small chunks (≤170 lines each) and ranks them by how risky they look (lots of comparisons, constants, weird defaults).
3. **Grab easy wins from docs (`doc_examples`)**: Turns every `>>>` example in the README/docs into a test.
4. **Run smart random testing (`fuzz`, then `fuzz --long`)**: Tests public classes/functions against standard Python reference models (`dict`, `list`, `set`, `bisect`, `lru_cache`). Any failure gets shrunk to the smallest possible failing test and queued for verification.
5. **Model hunts remaining bugs (`unit` → write test → `run_tests`)**: For the next 30–40 turns, the model picks risky or uncovered units, reads one method at a time with `unit`, writes its own tests or random properties (`prop_*`), and runs them with `run_tests`.
6. **Verify every failure (`confirm` — runs automatically after every turn)**: Before any failing test is kept, our mutation repair check proves it's a real bug and **not** a false alarm.
7. **Package (`finalize`)**: Writes all confirmed tests cleanly into `tests_new/` and submits.

---

## 3. Plain-English Guide to Every File & Function

### The Brain & Loop
| File | Key Functions | What It Does (Simple Version) |
|---|---|---|
| `student/agent.py` | `solve(task, model, env)` | Entry point called by the grading harness. Sets up `.tagent/state.json`, loads the prompt (`prompts/agent.md`), runs `AgentLoop`, and always runs `finalize` at the end so confirmed tests are never lost. |
| `student/tagent/loop.py` | `AgentLoop.run()`, `messages()`, `digest()`, `execute()`, `auto_confirm()`, `textual_call()` | Runs the 1-command-per-turn conversation with Qwen 9B. **Key tricks:**<br>• `messages()` + `digest()`: Only sends the last **3 turns** in full; older turns shrink to 1-line summaries so the 400k token budget doesn't blow up.<br>• `execute()`: Pins `cd <workspace>` and blocks `SUBMIT` if >40k tokens are still left.<br>• `textual_call()`: If the 9B model accidentally prints a bash command as plain text instead of a tool call, we still catch and run it.<br>• `auto_confirm()`: Automatically runs 3 slices of `confirm` after every turn so verification keeps moving even if the model forgets. |
| `student/tagent/session.py` | `init_state()`, `Session`, `save()` | The shared memory between the 7 CLI tools. Because each tool runs as its own shell command, `Session` loads and saves `.tagent/state.json` (kept tests, accepted repairs, coverage, pending queue) and makes sure every tool finishes within the 120 s command limit. |

### The 5 Testing Techniques (Real Code, Not Just Prompts)
| File | Key Functions | What It Does (Simple Version) |
|---|---|---|
| `student/tagent/contracts.py` *(Model-Based Fuzzing)* | `classify()`, `ops_*()`, `_sweep()`, `ddmin()` | **Automatically figures out what a class acts like** (a dict? a sorted list? a set? an LRU/LFU/FIFO cache? a memoizing decorator?) by probing it at runtime — **zero hardcoding**.<br>• Runs random sequences of operations and compares the result against Python's built-in `dict`, `list`, `set`, `bisect`, or `lru_cache`, plus consistency checks (e.g., `k in c` must agree with `c[k]`).<br>• `_sweep()` inserts thousands of items to cross internal block boundaries and checks slices/ranges.<br>• `ddmin()` shrinks a long failing sequence down to a tiny, clean pytest test.<br>• **Progressive repair**: Later passes run with already-confirmed fixes applied so Bug A doesn't hide Bug B. |
| `student/tagent/repair.py` *(Mutation Oracle Filter)* | `mutation_sites()`, `comparison_profile()`, `verify()` | **The #1 reason we have 0 false alarms.** Normally, mutation testing mutates *good* code to test a test suite. We flip it around: when a new test fails on *buggy* code, we try making **1 tiny code change** (like `<` → `<=`, `+` → `-`, `±1`, or a pair of changes) on the lines that test executed.<br>• If a tiny change makes the new test **pass**, keeps **all existing tests green**, keeps all **previously confirmed tests green**, and doesn't violate **code consistency** (e.g., changing `<` to `<=` when every sibling method uses `<`), then the failing test is **CONFIRMED** as a real bug.<br>• Otherwise, the test probably had a wrong expectation → **REJECTED**.<br>• Also disables `.pyc` bytecode caching (so mutants never run stale bytecode) and retries rejected tests whenever new repairs are accepted. |
| `student/tagent/inventory.py` & `cov_plugin.py` *(Risk & Coverage Selection)* | `risk_points()`, `survey`, `unit` | Breaks the project into small ≤170-line units so the model never has to read a 2,000-line file. `risk_points()` flags lines with comparisons, constants, and unusual defaults; `cov_plugin.py` tracks which branches haven't been hit yet. |
| `student/tagent/props.py` *(Property-Based Testing)* | `run()` | Lets the model write a rule once as `def prop_something(r):`. This tool runs it on **200 random seeds** (2 s timeout each), tells the model if the property itself crashed vs. found a real assertion failure, and turns failing seeds into regular deterministic tests. |
| `student/tagent/doctests.py` *(Doctest Mining)* | `mine()` | Scans READMEs, `docs/`, and docstrings for `>>>` Python examples and turns them into isolated 1-assertion tests. |
| `student/tagent/runner.py` & `pipeline.py` *(Test Hygiene)* | `salvage()`, `static_problem()`, `triage_auto()` | Checks every candidate file for forbidden imports (`os`, `sys`, etc.), salvages valid tests if another test in the file has a syntax error, runs tests 3 times to catch flakiness, drops tests slower than 1.5 s, and caps at 2 tests per repaired bug site. |

### The 7 CLI Tools in `student/tools/`
- `survey` — Prints the ranked table of units, risk points, coverage, and bugs found so far.
- `unit <id> [method]` — Prints docs, numbered source code, risk points, and uncovered branches for one unit/method.
- `doc_examples` — Runs `doctests.py` and queues failing doc examples.
- `fuzz [--long]` — Runs one pass of `contracts.py` and queues shrunk failing tests.
- `run_tests <file>` — Runs a model-written file (3× flakiness check + 200-seed property check), reports crashes with correct signatures, and queues failing tests.
- `confirm` — Runs one time-bounded slice of `repair.py` on queued failing tests.
- `finalize` — Writes all confirmed tests into `tests_new/`.
- *(Plus `check_tests`, kept unchanged from the course starter kit.)*

---

## 4. How We Got Such a High Score (38/40, 0 False Alarms)

Three design decisions did almost all the heavy lifting:

1. **Differential Fuzzing + Progressive Repair (+31 bugs)**  
   Without `fuzz`, the model alone only found **7/40** bugs (0 on `cachetools`). With `fuzz`, it jumped to **38/40** — because random sequences + bulk sweeps reach deep states (like multi-block sorted lists and cache eviction order) that a 9B model rarely writes by hand, and applying confirmed repairs between passes peels back bugs that were hiding behind earlier bugs.

2. **Mutation Repair Check (30 False Alarms → 0, AND +7 more bugs)**  
   A small 9B model *will* write wrong assertions when looking at buggy code. Earlier, when we used an LLM judge to filter bad tests, we got **140 false alarms**. Without any filter (`no-filter`), we got **29–30 false alarms** (cutting our score in half from 38.0 to 16.0). The mutation repair check cut false alarms to **0 in every single final run** — and because accepted repairs unlock deeper fuzz passes, it also found **7 extra bugs**.

3. **Designing Around a 9B Model's Real Limits**  
   - Compressing old turns into a 1-line progress log kept 50+ turns inside the 400k token limit.
   - Blocking early `SUBMIT` stopped the model from quitting after 3 turns.
   - Letting the model focus on targeted units still paid off: the model's own two-observer test (`test_u09_tlrucache_1.py`) was the **only** thing that caught the exact TLRU expiry boundary bug (`__init__-594`).

---

## 5. How This Still 100% Fits the Course Criteria

If the professor or TA asks *"Is this still a real agent, or did you just hardcode a fuzzer?"*, here is why our design satisfies **every single rule** in `README.md`:

| Course Requirement | How Our Agent Meets It |
|---|---|
| **"The agent itself is yours: you can change the loop, not only the prompts and tools."** | The model **is** the agent. In Phase A we had a rigid Python pipeline — we threw it away specifically so the model drives every single step in `AgentLoop` (choosing tools, reading `unit` reports, writing tests/properties, fixing crashes, and deciding when to move on). |
| **"Implement at least two testing techniques from the lectures in real code (not only in the prompt)."** | We implemented **5** real techniques in code: (1) model-based/differential random testing, (2) mutation analysis as an oracle filter, (3) property-based testing, (4) doctest mining, and (5) risk- & coverage-guided selection. |
| **"Show that at least one technique finds bugs that the starter and existing tests did not find, using `testagent.compare`."** | Proved with two runs each of `no-contracts` (+31 bugs), `no-filter` (+7 bugs, −30 false alarms), and `starter` (+38 bugs). |
| **"Every model call goes through `model`. No other LLM, no network access in tools."** | 100% of LLM calls go through the provided `model` in `loop.py`. Every tool in `student/tools/` uses zero LLM calls and zero network access, prints `--help`, and uses only stdlib + `pyproject.toml` packages. |
| **"No hard-coded knowledge of particular bugs; must work on held-out projects."** | Zero references to `cachetools`, `sortedcontainers`, or any bug ID anywhere in `student/`. `contracts.py` discovers classes and classifies protocols dynamically at runtime; `repair.py` uses only general AST mutations and internal consistency; `inventory.py`, `props.py`, and `doctests.py` work on any Python package. |
| **"Change only `student/`; do not read `data/` or outside the workspace; tests must test behaviour."** | Only `student/` is packaged for grading; all generated tests pass `check_tests` and the evaluator's guard (no `os`/`sys`/`inspect`/file reads) and test only public behaviour (which is also why we intentionally missed the 2 bugs in private `SortedList._check`). |
