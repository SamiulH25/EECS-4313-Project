from sortedcontainers import *  # noqa: F401,F403
import warnings
from sortedcontainers import SortedDict
import pytest
from hypothesis import given, settings, strategies as st

def test_init_with_none_first_arg():
    """Test that None as first positional arg is treated as key=None."""
    sd = SortedDict(None)
    assert sd.key is None
    assert len(sd) == 0

def test_init_with_callable_key():
    """Test that callable as first positional arg sets the key function."""
    def mykey(x): return -x
    sd = SortedDict(mykey)
    assert sd.key == mykey
    # Adding items should use the key function for sorting
    sd[5] = 'five'
    sd[3] = 'three'
    sd[7] = 'seven'
    keys = list(sd.keys())
    assert keys == [5, 3, 7], f"Expected [5, 3, 7] but got {keys}"

def test_init_with_list_of_pairs():
    """Test initialization with a list of (key, value) pairs."""
    data = [('z', 1), ('a', 2), ('m', 3)]
    sd = SortedDict(data)
    assert len(sd) == 3
    assert sd['a'] == 2
    assert sd['m'] == 3
    assert sd['z'] == 1
    keys = list(sd.keys())
    assert keys == ['a', 'm', 'z'], f"Expected ['a', 'm', 'z'] but got {keys}"

def test_init_with_kwargs_only():
    """Test initialization with keyword arguments only."""
    sd = SortedDict(alpha=1, beta=2, gamma=3)
    assert len(sd) == 3
    assert sd['alpha'] == 1
    assert sd['beta'] == 2
    assert sd['gamma'] == 3
    keys = list(sd.keys())
    assert keys == ['alpha', 'beta', 'gamma']

def test_init_mixed_args_kwargs_last_wins():
    """Test that kwargs override args when key appears in both."""
    data = [('a', 1)]
    sd = SortedDict(data, a=999)
    assert sd['a'] == 999, "Keyword argument should override positional"
    assert len(sd) == 1

def test_clear_removes_all_items():
    """Test clear removes all items from dict and internal list."""
    sd = SortedDict([('z', 1), ('a', 2), ('m', 3)])
    assert len(sd) == 3
    sd.clear()
    assert len(sd) == 0
    assert sd.key is not None  # key function should persist
    # Verify internal list is also cleared by checking iteration
    assert list(sd.keys()) == []

def test_delitem_removes_from_both_dict_and_list():
    """Test __delitem__ removes item from both underlying structures."""
    sd = SortedDict([('a', 1), ('b', 2), ('c', 3)])
    del sd['b']
    assert 'b' not in sd
    assert len(sd) == 2
    assert sd['a'] == 1
    assert sd['c'] == 3
    keys = list(sd.keys())
    assert keys == ['a', 'c'], f"Expected ['a', 'c'] but got {keys}"

def test_delitem_raises_keyerror():
    """Test __delitem__ raises KeyError for missing key."""
    sd = SortedDict([('a', 1)])
    with pytest.raises(KeyError):
        del sd['z']

def test_iter_returns_sorted_keys():
    """Test __iter__ returns iterator over sorted keys."""
    sd = SortedDict([('c', 3), ('a', 1), ('b', 2)])
    result = list(sd)
    assert result == ['a', 'b', 'c'], f"Expected ['a', 'b', 'c'] but got {result}"

def test_reversed_returns_reverse_sorted_keys():
    """Test __reversed__ returns reverse iterator over sorted keys."""
    sd = SortedDict([('c', 3), ('a', 1), ('b', 2)])
    result = list(reversed(sd))
    assert result == ['c', 'b', 'a'], f"Expected ['c', 'b', 'a'] but got {result}"

@given(st.lists(st.integers(-100, 100), max_size=20))
@settings(max_examples=50)
def test_differential_init_with_reference(data):
    """Differential test: compare SortedDict init with plain dict then sort keys."""
    # Create reference: normal dict then extract items in sorted order
    ref_dict = {}
    for k, v in data:
        if isinstance(k, tuple):
            continue  # Skip invalid entries
        ref_dict[k] = v
    
    # Get items sorted by key
    ref_items = sorted(ref_dict.items(), key=lambda x: x[0])
    
    # Test against SortedDict
    sd = SortedDict(ref_items)
    
    # Check length matches
    assert len(sd) == len(ref_dict), f"Length mismatch: {len(sd)} vs {len(ref_dict)}"
    
    # Check all keys present and in correct order
    sd_keys = list(sd.keys())
    expected_keys = [k for k, v in ref_items]
    assert sd_keys == expected_keys, f"Keys mismatch: {sd_keys} vs {expected_keys}"
    
    # Check all values match
    for k in sd_keys:
        assert sd[k] == ref_dict[k], f"Value mismatch for key {k}: {sd[k]} vs {ref_dict[k]}"

@given(st.lists(st.text(), max_size=10))
@settings(max_examples=50)
def test_differential_clear_with_reference(keys):
    """Differential test: compare clear operation."""
    # Build initial state
    sd = SortedDict([(k, i) for i, k in enumerate(keys) if k])  # Filter empty strings
    ref = dict([(k, i) for i, k in enumerate(keys) if k])
    
    # Clear both
    sd.clear()
    ref.clear()
    
    # Check both are empty
    assert len(sd) == 0, f"SortedDict not empty after clear: {len(sd)}"
    assert len(ref) == 0, f"Reference dict not empty after clear: {len(ref)}"
    
    # Check both have same key function status (both None since no key provided)
    assert sd.key is None, f"Expected key to be None, got {sd.key}"
