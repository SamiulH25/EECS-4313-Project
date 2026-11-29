import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict, SortedKeysView

class TestSortedKeysView:

    def test_large_keys(self):
        sd = SortedDict({f'key{i}': i for i in range(100)})
        skv = sd.keys()
        assert len(skv) == 100
        assert skv[0] == 'key0'
        assert skv[99] == 'key99'
        assert skv[50] == 'key50'

    def test_mixed_type_keys(self):
        sd = SortedDict({1: 'one', 'a': 'alpha', (1, 2): 'tuple'})
        skv = sd.keys()
        pass

    @given(st.lists(st.integers(-100, 100), min_size=0, max_size=30))
    def test_differential_int_keys(self, keys_list):
        sd = SortedDict({k: k for k in keys_list})
        skv = sd.keys()
        expected = sorted(keys_list)
        assert list(skv) == expected
        for i in range(len(expected)):
            assert skv[i] == expected[i]
        if len(expected) >= 1:
            assert skv[-1] == expected[-1]
        if len(expected) >= 2:
            assert skv[-2] == expected[-2]

    @given(st.lists(st.text(), min_size=0, max_size=10))
    def test_differential_string_keys(self, keys_list):
        sd = SortedDict({k: k for k in keys_list})
        skv = sd.keys()
        expected = sorted(keys_list)
        assert list(skv) == expected
        for i in range(len(expected)):
            assert skv[i] == expected[i]
        if len(expected) >= 1:
            assert skv[-1] == expected[-1]

    @given(st.lists(st.booleans(), min_size=0, max_size=30))
    def test_differential_bool_keys(self, keys_list):
        sd = SortedDict({k: k for k in keys_list})
        skv = sd.keys()
        expected = sorted(keys_list)
        assert list(skv) == expected
        for i in range(len(expected)):
            assert skv[i] == expected[i]
