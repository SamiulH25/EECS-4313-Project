# Pre-Demo Cheat Sheet (Plain English)

**Team:** If Life Gives You Qwen You Make A Testing Harness  
**Members:** Samiul Hossain, Jericho Marc Mendoza, Doluwamu Olubiremi  
**Main Numbers to Remember:**
- **Dev projects (`cachetools` + `sortedcontainers`):** **38 / 40 bugs found, 0 false alarms** (score **38.0** vs. starter's **−2.0**), cost **$0.08**.
- **8 extra unseen test projects we built ourselves:** **29 / 40 bugs found** (score **26.5**).

---

## 1. The Whole Project in 4 Bullet Points

1. **The problem with the starter agent:** The starter just dropped a small AI (Qwen 3.5 9B) into a terminal with no help. It wasted all its tokens reading giant files, guessed wrong answers, and scored **−2.0 (0 bugs, 4 false alarms)**.
2. **What we built:** We kept the AI in control of the terminal (`AgentLoop` in `student/tagent/loop.py`), and put **7 custom command-line tools** (`student/tools/`) on its `PATH`.
3. **Who does what:**
   - **The AI (Qwen 9B)** decides which commands to run, reads summaries, writes targeted tests, fixes broken tests, and decides what to check next.
   - **Our 7 CLI tools** do the slow, heavy lifting (fuzzing, running pytest, checking mutations) with **no AI calls and no internet**.
4. **Shared memory:** Because each CLI tool is a separate command, they all share one save file called **`.tagent/state.json`**. That file remembers every confirmed bug, every waiting test, and every fix found so far.

---

## 2. How the AI Actually Calls Our Tools (Step by Step)

When the grading harness runs our agent (`student/agent.py`), here is the exact loop:

1. **Setup (`init_state`):** Creates `.tagent/state.json` (the shared save file).
2. **The Loop (`AgentLoop.run` in `student/tagent/loop.py`):**
   - We send the AI a prompt with the **last 3 turns** in full, the **current unit** it's looking at (pinned so it doesn't forget and keep running `cat`), and a **1-line summary** of older turns (so we don't blow the 400k token budget).
   - The AI replies with **one bash command**—for example `survey`, `fuzz`, `unit u03`, or `cat > _cand/test_u03_1.py ... && run_tests _cand/test_u03_1.py`.
   - Because `student/tools/` is on `PATH`, the AI calls our tools the exact same way you call `ls` or `git`.
   - Each tool script is a tiny Python wrapper that loads `.tagent/state.json`, runs its job (max 110 seconds), saves updated results back to `.tagent/state.json`, and prints a short text report to the terminal.
   - **Automatic background check (`auto_confirm`):** Right after *every* turn, our loop checks if any failing tests are waiting in `.tagent/state.json["pending"]`. If yes, the loop automatically runs `confirm` up to 3 times and attaches the `CONFIRMED` / `rejected` results to what the AI sees next.
   - **Safety guards:** Our loop refuses early `SUBMIT` if >40k tokens are still left, pins `cd <workspace>` so the AI doesn't get lost in folders, and always runs `finalize` at the very end (`finally:`) so confirmed tests never get lost.

---

## 3. Plain-English Guide to All 7 CLI Tools

### 1. `survey`
- **What the AI types:** `survey`
- **What it does:** Chunks the whole codebase into small pieces ("units", max 170 lines each) and prints a ranked table showing which pieces look riskiest (lots of comparisons, constants, weird defaults) and which ones haven't been tested yet.
- **Why it matters:** A small AI can't read a 2,000-line file at once. `survey` gives it a map of where to look first.

### 2. `unit`
- **What the AI types:** `unit u03` or `unit u03 popitem`
- **What it does:** Prints the documentation, file path, import line, numbered source code, risky lines, and uncovered branches for **just that one unit or method**—plus what tests the AI already tried there.
- **Why it matters:** Replaces `cat`/`grep` so the AI only reads what it needs and sees which branches are still untested.

### 3. `doc_examples`
- **What the AI types:** `doc_examples`
- **What it does:** Scans the README, `docs/`, and docstrings for `>>>` Python examples (written by the library authors on the *correct* code) and turns each one into a separate pytest test. Any example that fails on the buggy code gets queued as a bug.
- **Why it matters:** Free, trustworthy test cases straight from the docs (caught 2 unique bugs in `sortedcontainers`).

### 4. `fuzz`
- **What the AI types:** `fuzz` (up to 4 passes) and `fuzz --long`
- **What it does:** Automatically inspects the library's public classes/functions at runtime (zero hardcoding) to see if any act like a dict, set, sorted list, cache (LRU/LFU/FIFO), or memoizer. Then it throws random sequences of operations at them and compares the results against Python's built-in `dict`/`list`/`set`/`bisect`/`lru_cache`. When something fails, it shrinks the test down to the smallest failing steps (`ddmin`) and queues it.
- **Big trick (Progressive Repair):** Pass 2–4 run on a temporary copy of the code with **already-confirmed fixes applied**, so Bug A doesn't hide Bug B behind it. If a library has no container/cache classes, Pass 1 exits immediately so the AI doesn't waste turns.
- **Why it matters:** Found **+31 bugs** in our ablation (`38/40` vs. `7/40` without `fuzz`).

### 5. `run_tests`
- **What the AI types:** `run_tests _cand/test_u03_1.py`
- **What it does:** Takes a test file the AI just wrote and:
  1. Checks it's legal (no `os`/`sys`/file reads, no private `_` methods).
  2. Runs any `def prop_...(r):` property tests on **200 random seeds** and turns failing seeds into normal tests.
  3. Runs pytest twice in different orders to catch flaky tests and track branch coverage.
  4. Tells the AI which tests passed, which crashed (so the AI can fix its own mistakes), and queues real failures for `confirm`.
- **Why it matters:** Turns the AI's hand-written tests and properties into clean, checked candidates.

### 6. `confirm` *(the #1 reason we have 0 false alarms)*
- **What the AI types:** `confirm` *(also runs automatically after every turn via `auto_confirm`)*
- **What it does:** Checks queued failing tests using **inverted mutation testing**:
  1. Normally, mutation testing mutates *good* code to test tests. We flip it: we mutate the *buggy* code on the lines the failing test ran (tiny edits like `<` ↔ `<=`, `+` ↔ `-`, `*` ↔ `/`, `±1`).
  2. If **one tiny code change** makes the new test pass **AND** keeps every existing test green **AND** keeps every already-confirmed test green **AND** doesn't break code consistency, the test is **CONFIRMED** as a real bug.
  3. Otherwise, the AI probably guessed the wrong expected answer → **rejected**.
- **Why it matters:** Dropped false alarms from **30 → 0** (and **140 → 0** compared to our early LLM judge), AND the accepted fixes feed back into `fuzz` to unlock **+7 extra bugs**.

### 7. `finalize`
- **What the AI types:** `finalize` *(also runs automatically when the agent exits)*
- **What it does:** Copies every confirmed test into `tests_new/`, runs the whole suite twice to make sure nothing is flaky, and caps it at the 300-test limit.
- **Why it matters:** Guarantees a clean, deterministic final test suite in `tests_new/`.

---

## 4. Easy 3-Person Demo Split

- **Person 1 (Slides 1–3 — Overview, 7 Tools, & Loop):**
  - Open with the score: **38/40, 0 false alarms (38.0)** vs. starter **−2.0** for **$0.08**.
  - Explain the setup: AI runs the terminal (`AgentLoop`), calls our 7 CLI tools on `PATH`, tools share `.tagent/state.json`, `auto_confirm` drains the queue after every turn, and `finalize` runs in `finally`.
- **Person 2 (Slides 4–5 — How the Tools Actually Find & Filter Bugs):**
  - Explain `fuzz` (runtime classification + random ops vs Python built-ins + shrinking + progressive repair → **+31 bugs**).
  - Explain `confirm` (inverted mutation testing: tiny AST fix must make candidate pass + existing suite stay green → **30 → 0 false alarms** and **+7 bugs**).
  - Mention `survey`/`unit`/`run_tests`/`doc_examples` (and that the AI's own test uniquely caught `__init__-594`, while `doc_examples` caught `sorteddict-447` & `-483`).
- **Person 3 (Slides 6–7 — What Failed, What We Fixed, & Final Results):**
  - Mention what failed first: LLM-as-a-judge gave **140 false alarms**, 50M-item doctest timed out (fixed with 1.5s cap), stale `.pyc` bytecode broke mutation checks (fixed by disabling `.pyc`).
  - Show the final table + ablations (`no-contracts` = 7.0, `no-filter` = 16.0/16.5, `final-1` = 38.0, `final-2` = 37.0).
  - Mention we also tested on **8 completely unseen libraries** we built (parsers, cron, rate limiters, graphs, text tools, etc.) and went from 10/40 → **29/40** after fixing edge cases.

---

## 5. 5 Questions the Prof Will Probably Ask (Short Spoken Answers)

1. **"Is this actually an AI agent, or just a Python fuzzer?"**
   - *"It's a tool-using agent: Qwen 9B controls the shell loop, chooses which tools and units to run, writes its own targeted tests and 200-seed properties, and fixes crashes. On `cachetools`, the model's own hand-written test was the only thing that caught `__init__-594`. And on non-container libraries where `fuzz` finds 0 targets, `fuzz` exits right away and the LLM drives the whole run—we tested that on 8 unseen libraries and got 29/40 bugs."*

2. **"How do you know what the right answer is when the code is buggy?"**
   - *"We never trust the buggy code for expected values. Answers come from docs/doctests, standard Python container/cache rules (`dict`, `list`, `bisect`, `lru_cache`), or checking if two methods contradict each other (like `k in c` vs `c[k]`). Then `confirm` double-checks every failure with a small mutation repair."*

3. **"How did you get 0 false alarms?"**
   - *"First, `run_tests` throws away crashes, flaky tests, private-attribute tests, and slow tests (>1.5s). Then `confirm` only keeps a failing test if one tiny code repair makes it pass without breaking the existing test suite or code conventions. That took us from 140 false alarms with an LLM judge down to 0."*

4. **"Will this work on unseen projects?"**
   - *"Yes—there is zero hardcoding of `cachetools`, `sortedcontainers`, or any bug ID anywhere in `student/`. `fuzz` classifies classes dynamically at runtime and exits immediately if there are no container/cache classes, and `survey`, `unit`, `doc_examples`, `run_tests`, and `confirm` work on any Python library."*

5. **"Which 2 bugs did you miss?"**
   - *"Both missed bugs in `final-1` are in `SortedList._check`, which is a private `_`-prefixed method. In the trajectory the model actually saw `_check`, but our rules block calling private methods to avoid false alarms. In `final-2`, the model also missed `__init__-594` because it passed an `int` instead of a function to `TLRUCache`'s `ttu` parameter, so those tests crashed and it moved on."*

---

## 6. Live Demo Commands (Copy-Paste)

```bash
cd /home/bob2142/Work/School/EECS-4313-Project
source .venv/bin/activate

# Show final-1 score and ablations
python -m testagent.evaluate --run final-1
python -m testagent.compare --run final-1 --against starter
python -m testagent.compare --run final-1 --against no-contracts-1
python -m testagent.compare --run final-1 --against no-filter-1

# Fast smoke test of the CLI tools
python scripts/smoke_tools.py
```
