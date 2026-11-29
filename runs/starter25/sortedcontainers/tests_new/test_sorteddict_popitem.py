"""Test for SortedDict.popitem default index bug."""

import pytest
from sortedcontainers import SortedDict


def test_popitem_default_index():
    """popitem() should remove and return the last item (index=-1), not first (index=0).
    
    The docstring says "Optional argument `index` defaults to -1" but the code has
    default=-0 which equals 0.
    """
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    # According to docstring, popitem() should return ('c', 3) - the last item
    result = sd.popitem()
    assert result == ('c', 3), f"Expected ('c', 3) but got {result}"


def test_popitem_first_item():
    """popitem(0) should remove and return the first item."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    result = sd.popitem(0)
    assert result == ('a', 1), f"Expected ('a', 1) but got {result}"


def test_popitem_second_item():
    """popitem(1) should remove and return the second item."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    result = sd.popitem(1)
    assert result == ('b', 2), f"Expected ('b', 2) but got {result}"


def test_popitem_negative_index():
    """popitem(-1) should remove and return the last item."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    result = sd.popitem(-1)
    assert result == ('c', 3), f"Expected ('c', 3) but got {result}"


def test_popitem_empty_dict():
    """popitem() on empty dict should raise KeyError."""
    sd = SortedDict()
    with pytest.raises(KeyError):
        sd.popitem()
