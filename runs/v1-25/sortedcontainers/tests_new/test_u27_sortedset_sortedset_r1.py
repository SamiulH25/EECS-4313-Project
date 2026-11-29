"""Focused pytest tests for SortedSet union, update, __reduce__, __repr__, and _check."""
import pickle
import random
from hypothesis import given, strategies as st
from sortedcontainers import SortedSet

def test_reduces_pickle_roundtrip():
    """__reduce__ should support proper pickling."""
    original = SortedSet([1, 2, 3, 'a', 'b'])
    pickled = pickle.dumps(original)
    restored = pickle.loads(pickled)
    assert restored == original
    assert restored._key is None

def test_check_invariants_equal_sizes():
    """_check should pass when _set and _list have equal lengths."""
    ss = SortedSet([3, 1, 2])
    ss._reset(len(ss))
    ss._check()

def test_random_operations_agree_with_reference():
    """Random sequence of operations should agree with reference implementation."""

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_case(values):
        ref_set = set()
        ref_list = []
        ss = SortedSet()
        ss._reset(0)
        for op in ['add', 'remove', 'discard', 'union', 'update']:
            if op == 'add':
                if values:
                    val = random.choice(values)
                    ss.add(val)
                    ref_set.add(val)
                    ref_list.append(val)
            elif op == 'remove':
                if ref_set:
                    val = random.choice(list(ref_set))
                    ss.remove(val)
                    ref_set.remove(val)
                    ref_list.remove(val)
            elif op == 'discard':
                if values:
                    val = random.choice(values)
                    ss.discard(val)
                    if val in ref_set:
                        ref_set.remove(val)
                        ref_list.remove(val)
            elif op == 'union':
                if values:
                    subset = random.sample(values, min(5, len(values)))
                    ss = ss.union(subset)
                    ref_set.update(subset)
                    ref_list.extend(subset)
            elif op == 'update':
                if values:
                    subset = random.sample(values, min(5, len(values)))
                    ss.update(subset)
                    ref_set.update(subset)
                    ref_list.extend(subset)
        sorted_ss = sorted(ss)
        sorted_ref = sorted(ref_list)
        assert sorted_ss == sorted_ref, f'Mismatch: {sorted_ss} vs {sorted_ref}'
    test_case()

def test_random_operations_complex_sequence():
    """More complex random operations including pop, intersection, difference."""

    @given(st.lists(st.integers(-50, 50), min_size=5, max_size=20))
    def test_case(values):
        ref_set = set()
        ref_list = []
        ss = SortedSet(values)
        ss._reset(len(ss))
        for _ in range(20):
            if not ss:
                break
            choice = random.randint(0, 5)
            if choice == 0 and len(ss) > 1:
                idx = random.randint(-len(ss), -1)
                popped = ss.pop(idx)
                ref_set.remove(popped)
                ref_list.remove(popped)
            elif choice == 1:
                if ref_set:
                    val = random.choice(list(ref_set))
                    ss.remove(val)
                    ref_set.remove(val)
                    ref_list.remove(val)
            elif choice == 2:
                other = set(random.sample(values, min(5, len(values))))
                diff = ss.difference(other)
                ref_diff = ref_set - other
                assert sorted(diff) == sorted(ref_diff)
                ss = diff
                ref_set = ref_diff
                ref_list = list(ref_set)
            elif choice == 3:
                other = set(random.sample(values, min(5, len(values))))
                inter = ss.intersection(other)
                ref_inter = ref_set & other
                assert sorted(inter) == sorted(ref_inter)
                ss = inter
                ref_set = ref_inter
                ref_list = list(ref_set)
            elif choice == 4:
                other = set(random.sample(values, min(5, len(values))))
                sym_diff = ss.symmetric_difference(other)
                ref_sym_diff = ref_set ^ other
                assert sorted(sym_diff) == sorted(ref_sym_diff)
                ss = sym_diff
                ref_set = ref_sym_diff
                ref_list = list(ref_set)
            elif values:
                new_val = random.choice(values)
                ss.add(new_val)
                ref_set.add(new_val)
                ref_list.append(new_val)
        assert sorted(ss) == sorted(ref_list)
    test_case()
