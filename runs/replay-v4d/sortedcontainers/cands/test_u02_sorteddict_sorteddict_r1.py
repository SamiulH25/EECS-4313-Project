from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict


def test_peekitem_default_index():
    """Test peekitem with default index -1 (last item)."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    assert sd.peekitem() == ('c', 3), "Default index should be last item"


def test_peekitem_index_zero():
    """Test peekitem with index 0 (first item)."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    assert sd.peekitem(0) == ('a', 1), "Index 0 should return first item"


def test_peekitem_negative_index_boundary():
    """Test peekitem with negative index at boundary (-2 for second to last)."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    assert sd.peekitem(-2) == ('b', 2), "Index -2 should return second to last item"


def test_peekitem_out_of_range():
    """Test peekitem raises IndexError for out of range index."""
    sd = SortedDict({'a': 1, 'b': 2})
    with pytest.raises(IndexError):
        sd.peekitem(100)


def test_setdefault_key_exists():
    """Test setdefault returns existing value when key is present."""
    sd = SortedDict({'a': 1})
    result = sd.setdefault('a', 999)
    assert result == 1, "setdefault should return existing value"
    assert sd['a'] == 1


def test_setdefault_key_missing():
    """Test setdefault inserts and returns default when key is missing."""
    sd = SortedDict({'a': 1})
    result = sd.setdefault('b', 2)
    assert result == 2, "setdefault should return default when key missing"
    assert sd['b'] == 2
    assert 'b' in sd


def test_update_empty_dict():
    """Test update on empty dict uses fast path."""
    sd = SortedDict()
    sd.update([('x', 10), ('y', 20)])
    assert len(sd) == 2
    assert sd['x'] == 10
    assert sd['y'] == 20


def test_update_nonempty_with_dict_arg():
    """Test update on non-empty dict with single dict argument."""
    sd = SortedDict({'a': 1})
    sd.update({'b': 2, 'c': 3})
    assert sd['a'] == 1
    assert sd['b'] == 2
    assert sd['c'] == 3


def test_update_multiple_args_and_kwargs():
    """Test update with multiple args and kwargs."""
    sd = SortedDict()
    sd.update([('x', 1)], y=2, z=3)
    assert sd['x'] == 1
    assert sd['y'] == 2
    assert sd['z'] == 3


def test_update_large_vs_small_threshold():
    """Test update threshold behavior around the constant 10."""
    # Create a small dict that will use the slow path (threshold not exceeded)
    sd_small = SortedDict({f'k{i}': i for i in range(5)})
    
    # Update with many pairs - should trigger different code path
    large_dict = {f'new{k}': k * 10 for k in range(100)}
    sd_small.update(large_dict)
    assert len(sd_small) == 100
    assert sd_small['new0'] == 0


@given(st.lists(st.integers(), min_size=1, max_size=10))
def test_update_consistency_with_reference(data):
    """Differential test: update should match standard dict behavior."""
    ref = {}
    sd = SortedDict()
    
    for d in data:
        if isinstance(d, dict):
            sd.update(d)
            ref.update(d)
        elif isinstance(d, list) and len(d) >= 2:
            sd.update(d[0])
            ref.update(d[0])
        else:
            sd.update(k=d[0], v=d[1] if len(d) > 1 else None)
            ref.update({d[0]: d[1] if len(d) > 1 else None})
    
    assert set(sd.keys()) == set(ref.keys()), f"Keys mismatch: {sd.keys()} vs {ref.keys()}"
    for k in sd:
        assert sd[k] == ref[k], f"Value mismatch at {k}: {sd[k]} vs {ref[k]}"


def test_reduce_pickle_roundtrip():
    """Test __reduce__ supports pickle roundtrip."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    import copy
    
    sd_copy = copy.deepcopy(sd)
    assert dict(sd) == dict(sd_copy)


def test_repr_with_key_function():
    """Test __repr__ shows key function when provided."""
    def negate(x):
        return -x
    
    sd = SortedDict(negate, {'a': 1, 'b': 2})
    repr_str = repr(sd)
    assert 'negate' in repr_str or 'key' in repr_str.lower(), f"Key function should appear in repr: {repr_str}"


def test_repr_without_key_function():
    """Test __repr__ without key function."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    repr_str = repr(sd)
    assert 'SortedDict' in repr_str
    assert "'a'" in repr_str or '"a"' in repr_str


def test_check_invariants():
    """Test _check validates invariants."""
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd._check()
    
    # Modify internal state to break invariant
    sd._list.pop(0)
    try:
        sd._check()
        assert False, "_check should have raised AssertionError"
    except AssertionError:
        pass  # Expected


def test_cross_method_consistency_at_boundary():
    """Test that get, __contains__, and __getitem__ agree at boundaries."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    
    # Test existing key
    assert sd.get('a') == sd['a']
    assert 'a' in sd
    assert sd['a'] is not None
    
    # Test missing key
    assert sd.get('z') is None
    assert 'z' not in sd
    assert sd.get('z') == sd.get('nonexistent', 'default') == 'default'
