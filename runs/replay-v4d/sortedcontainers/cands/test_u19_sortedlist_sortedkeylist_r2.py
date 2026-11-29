from sortedcontainers import SortedKeyList
from sortedcontainers import *  # noqa: F401,F403

import random
import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedList, SortedKeyList


def modulo(val):
    return val % 10


class RefSortedKeyList:
    def __init__(self, iterable=None, key=None):
        self._iterable = list(iterable) if iterable is not None else []
        self._key = key or (lambda x: x)
        self._len = len(self._iterable)
        self._lists = [sorted(self._iterable, key=self._key)]
        self._keys = [[self._key(x) for x in self._lists[0]]]
        self._maxes = [self._keys[0][-1] if self._keys[0] else None]
        self._index = [0]
        self._offset = 0
        self._load = 1000

    def add(self, value):
        self._lists[0].append(value)
        self._keys[0].append(self._key(value))
        self._maxes[0] = self._keys[0][-1]
        self._len += 1

    def clear(self):
        self._lists.clear()
        self._keys.clear()
        self._maxes.clear()
        self._index.clear()
        self._len = 0

    def discard(self, value):
        found = False
        new_keys = []
        new_lists = []
        new_maxes = []
        for keys_pos, lists_pos, max_val in zip(self._keys, self._lists, self._maxes):
            filtered_keys = [k for k in keys_pos if k != self._key(value)]
            if filtered_keys:
                new_keys.append(filtered_keys)
                new_lists.append([v for v, k in zip(lists_pos, keys_pos) if k == self._key(value)])
                new_maxes.append(max(filtered_keys))
                found = True
            else:
                found = True
        if not found:
            raise ValueError(f"{value} not in list")
        self._lists = new_lists
        self._keys = new_keys
        self._maxes = new_maxes
        self._index = [0]
        self._len -= 1

    def remove(self, value):
        found = False
        new_keys = []
        new_lists = []
        new_maxes = []
        for keys_pos, lists_pos, max_val in zip(self._keys, self._lists, self._maxes):
            if self._key(value) in keys_pos:
                idx = keys_pos.index(self._key(value))
                new_keys.append(keys_pos[:idx] + keys_pos[idx+1:])
                new_lists.append(lists_pos[:idx] + lists_pos[idx+1:])
                new_maxes.append(new_keys[-1][-1] if new_keys[-1] else None)
                found = True
                break
        if not found:
            raise ValueError(f"{value} not in list")
        self._lists = new_lists
        self._keys = new_keys
        self._maxes = new_maxes
        self._index = [0]
        self._len -= 1

    def irange_key(self, min_key=None, max_key=None, inclusive=(True, True), reverse=False):
        result = []
        for val in self._lists[0]:
            k = self._key(val)
            if inclusive[0] and (min_key is None or k >= min_key):
                if inclusive[1] and (max_key is None or k <= max_key):
                    result.append(val)
        if reverse:
            result.reverse()
        return iter(result)

    def copy(self):
        return RefSortedKeyList(self._lists[0], self._key)


@given(st.lists(st.integers(), min_size=1, max_size=20))
def test_irange_with_key_function(given_list):
    """Test irange with a key function that has collisions."""
    skl = SortedKeyList(given_list, key=lambda x: x % 5)
    
    # Test default behavior (all items should be included)
    result = list(skl.irange())
    expected = sorted(given_list, key=lambda x: x % 5)
    assert result == expected
    
    # Test with minimum only
    result_min = list(skl.irange(minimum=0))
    expected_min = [x for x in given_list if x % 5 >= 0]
    assert sorted(result_min, key=lambda x: x % 5) == sorted(expected_min, key=lambda x: x % 5)


@given(st.lists(st.integers(), min_size=1, max_size=20))
def test_delete_then_irange_consistency(given_list):
    """Test that delete operations maintain irange consistency."""
    skl = SortedKeyList(given_list, key=lambda x: x % 5)
    ref = RefSortedKeyList(given_list, lambda x: x % 5)
    
    original_len = len(skl)
    
    # Delete some elements
    del_indices = set(random.sample(range(original_len), min(3, original_len)))
    for i in sorted(del_indices, reverse=True):
        del skl[i]
    
    # Verify irange matches reference after deletion
    skl_ref = RefSortedKeyList(list(skl), lambda x: x % 5)
    for start in range(len(skl)):
        for end in range(start, len(skl)):
            skl_range = list(skl.irange(minimum=start, maximum=end))
            ref_range = list(skl_ref.irange(minimum=start, maximum=end))
            assert skl_range == ref_range, f"Mismatch at {start}-{end}: {skl_range} vs {ref_range}"


def test_delete_load_factor_boundary():
    """Test delete when sublist length equals half the load factor."""
    # Create a list where one sublist has exactly half the load factor
    load_factor = 1000
    target_len = load_factor >> 1  # Should be 512
    
    # Build a list with multiple sublists
    values = list(range(600))
    skl = SortedKeyList(values)
    
    # Clear and rebuild to control structure
    skl.clear()
    for i in range(0, 600, 10):
        skl.update(range(i, i+10))
    
    # Now we have several sublists. Delete from one that might trigger the boundary.
    # The key test is that after delete, the index tracking remains correct
    initial_len = len(skl)
    skl.remove(500)
    assert len(skl) == initial_len - 1
    
    # Check that irange still works correctly
    result = list(skl.irange(0, 100))
    expected = sorted([x for x in range(0, 100) if x != 500])
    assert result == expected


def test_delete_first_sublist_merges_correctly():
    """Test deleting from first sublist triggers proper merge."""
    skl = SortedKeyList([1, 2, 3, 4, 5, 6, 7, 8, 9, 10])
    
    # Delete first element
    skl.remove(1)
    
    # Check that list is still sorted
    result = list(skl)
    assert result == [2, 3, 4, 5, 6, 7, 8, 9, 10]
    
    # Check irange
    assert list(skl.irange(2, 10)) == [2, 3, 4, 5, 6, 7, 8, 9, 10]


def test_delete_last_sublist_merges_correctly():
    """Test deleting from last sublist triggers proper merge."""
    # Create list with multiple sublists by using large values
    skl = SortedKeyList(range(0, 1000, 100))  # Creates ~10 sublists
    
    # Delete last element
    skl.remove(990)
    
    # Check that list is still sorted
    result = list(skl)
    assert result == [0, 100, 200, 300, 400, 500, 600, 700, 800]
    
    # Check irange
    assert list(skl.irange(0, 800)) == [0, 100, 200, 300, 400, 500, 600, 700, 800]


def test_index_tracking_after_multiple_deletes():
    """Test that internal index tracking remains correct after multiple deletes."""
    skl = SortedKeyList(range(100))
    
    # Perform multiple deletes from different positions
    indices_to_delete = [50, 25, 75, 10, 90, 30, 60, 80, 40, 15]
    
    for idx in sorted(indices_to_delete, reverse=True):
        skl.remove(idx)
    
    # After all deletes, verify the list is still correct
    remaining = [i for i in range(100) if i not in indices_to_delete]
    assert list(skl) == remaining
    
    # Verify irange works on remaining elements
    for start in range(min(remaining)):
        for end in range(start, len(remaining)):
            result = list(skl.irange(minimum=start, maximum=end))
            expected = sorted([x for x in remaining if start <= x <= end])
            assert result == expected


@given(st.lists(st.integers(-100, 100), min_size=5, max_size=30))
def test_irange_with_negative_values_and_key(given_list):
    """Test irange with negative values and custom key function."""
    skl = SortedKeyList(given_list, key=lambda x: abs(x))
    
    # Default irange should include all
    result = list(skl.irange())
    expected = sorted(given_list, key=lambda x: abs(x))
    assert result == expected
    
    # Test with specific bounds
    result = list(skl.irange(minimum=-50, maximum=50))
    expected = [x for x in given_list if -50 <= x <= 50]
    assert sorted(result, key=lambda x: abs(x)) == sorted(expected, key=lambda x: abs(x))


def test_delete_empty_list_raises():
    """Test that deleting from empty list raises appropriate error."""
    skl = SortedKeyList()
    with pytest.raises(ValueError):
        skl.remove(1)


def test_delete_single_element_list():
    """Test delete on a single-element list."""
    skl = SortedKeyList([42])
    skl.remove(42)
    assert len(skl) == 0
    assert list(skl) == []
    assert list(skl.irange()) == []


def test_irange_with_inclusive_false():
    """Test irange with exclusive bounds."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    
    # Exclusive both ends
    result = list(skl.irange(2, 4, inclusive=(False, False)))
    assert result == [3]
    
    # Exclusive minimum only
    result = list(skl.irange(2, inclusive=(False, True)))
    assert result == [3, 4, 5]
    
    # Exclusive maximum only
    result = list(skl.irange(4, inclusive=(True, False)))
    assert result == [1, 2, 3]


def test_delete_preserves_order_with_key_function():
    """Test that delete preserves order when using a key function."""
    skl = SortedKeyList([3, 1, 4, 1, 5, 9, 2, 6], key=lambda x: x % 3)
    
    # Original order based on key
    original = list(skl)
    
    # Remove an element
    skl.remove(4)
    
    # Remaining elements should still be in correct order
    result = list(skl)
    expected = [x for x in original if x != 4]
    assert result == expected
    
    # Verify sorting is maintained
    for i in range(1, len(result)):
        assert skl.key(result[i-1]) <= skl.key(result[i])


@given(st.lists(st.integers(), min_size=1, max_size=15))
def test_delete_from_middle_preserves_structure(given_list):
    """Test deleting from middle of list maintains structure."""
    skl = SortedKeyList(given_list)
    
    mid_idx = len(skl) // 2
    original_mid = list(skl)[mid_idx]
    
    del skl[mid_idx]
    
    # Verify list is still sorted
    result = list(skl)
    assert result == sorted(given_list)
    
    # Verify irange around the deleted position
    before_count = sum(1 for x in given_list if x < original_mid)
    after_count = sum(1 for x in given_list if x > original_mid)
    
    # Elements before should still be accessible
    before_result = list(skl.irange(minimum=min(x for x in given_list if x < original_mid)))
    assert len(before_result) == before_count
    
    # Elements after should still be accessible  
    after_result = list(skl.irange(maximum=max(x for x in given_list if x > original_mid)))
    assert len(after_result) == after_count


def test_irange_default_bounds():
    """Test irange with default None bounds includes everything."""
    skl = SortedKeyList([5, 2, 8, 1, 9])
    
    result = list(skl.irange())
    expected = sorted([5, 2, 8, 1, 9])
    assert result == expected
    
    # With reverse
    result_rev = list(skl.irange(reverse=True))
    assert result_rev == reversed(expected)


def test_delete_all_elements():
    """Test deleting all elements from list."""
    skl = SortedKeyList([1, 2, 3, 4, 5])
    
    while len(skl) > 0:
        skl.remove(list(skl)[0])
    
    assert len(skl) == 0
    assert list(skl) == []
    assert list(skl.irange()) == []
    assert list(skl.irange(minimum=0, maximum=100)) == []