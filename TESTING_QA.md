# Testing methods: questions and answers

The three main testing methods in the agent:

| Method | Job in the agent | Code |
|---|---|---|
| Model-based / differential random testing | Finds bugs | `student/tagent/contracts.py` |
| Mutation analysis | Decides which failures to trust | `student/tagent/repair.py` |
| Property-based testing | Lets the model test a rule on many inputs | `student/tagent/props.py` |

## 1. Model-based / differential random testing

**Q: What is it?**
Run random sequences of operations on the code under test and on a trusted reference, then compare.

**Q: How does the agent use it?**
1. `fuzz` inspects each public class and works out how it behaves (dictionary, sorted list, set, cache, memoizing decorator).
2. It generates random operations such as add, delete and slice.
3. It compares results with `dict`, `list`, `set`, `bisect` or `functools.lru_cache`.
4. A failing sequence is shrunk to a short test (delta debugging).

**Q: Is there metamorphic testing in it?**
Yes. Where related operations must agree, it checks them against each other. For example, `k in c` must agree with `c[k]`. This needs no reference implementation.

**Q: Did it matter?**
It mattered most. The agent found 38 of 40 bugs with it and 7 without it.

## 2. Mutation analysis

**Q: What is it normally?**
Make small changes to correct code and see whether the tests notice.

**Q: How is ours different?**
We use it in reverse. A new test fails on suspect code, so we make small changes to that code and see whether one makes the test pass.

**Q: How does the agent use it?**
1. `confirm` takes a failing test.
2. It tries small changes on the lines the test ran, such as `<` to `<=`. In small cases it also tries pairs.
3. The test is kept if a change makes it pass without breaking existing or confirmed tests, and passes consistency rules.
4. Otherwise it is rejected.

**Q: Example?**
In `TLRUCache.expire`, changing `time is not None` back to `time is None` made the model's test pass, so the test was kept.

**Q: Did it matter?**
Without it there were about 30 false alarms (29 and 30 in two runs) and 31 bugs found instead of 38.

**Q: Can it be wrong?**
Yes. A real bug that needs a larger fix is rejected, and a wrong test could pass by chance. We saw no false alarms in our two final runs, which does not guarantee none elsewhere.

## 3. Property-based testing

**Q: What is it?**
State a rule that should always hold, then try it on many generated inputs.

**Q: How does the agent use it?**
1. The model writes a function `prop_<rule>(r)`, where `r` is a seeded random generator.
2. `run_tests` runs it on up to 200 seeds, within a time limit.
3. It separates a broken rule (failed assertion) from a broken test (crash in the test itself).
4. A failing seed becomes an ordinary repeatable test, which then goes to `confirm`.

**Q: How is it different from the fuzzer?**
The fuzzer's rules are built into our code. Properties are written by the model for the unit it is studying.

**Q: Did it matter?**
Less than the other two. We did not measure it on its own, and the submitted run's final tests include no property-based test, so do not claim a bug count for it.
