from sortedcontainers import *
from sortedcontainers import SortedKeyList

def test_discard_single_value():
    """Test discard removes exactly one value."""
    skl = SortedKeyList([1, 2, 3, 4], key=lambda x: x % 2)
    skl.discard(1)
    assert len(skl) == 3
    assert 1 not in skl
    assert 2 in skl
    assert 3 in skl
    assert 4 in skl

def test_remove_single_value():
    """Test remove removes exactly one value."""
    skl = SortedKeyList([1, 2, 3, 4], key=lambda x: x % 2)
    skl.remove(1)
    assert len(skl) == 3
    assert 1 not in skl
    assert 2 in skl
    assert 3 in skl
    assert 4 in skl

def test_discard_value_not_present():
    """Test discard does nothing if value not present."""
    skl = SortedKeyList([1, 2, 3, 4], key=lambda x: x % 2)
    skl.discard(5)
    assert len(skl) == 4
    assert 1 in skl

def test_remove_value_not_present():
    """Test remove raises ValueError if value not present."""
    skl = SortedKeyList([1, 2, 3, 4], key=lambda x: x % 2)
    try:
        skl.remove(5)
        assert False, 'Should have raised ValueError'
    except ValueError:
        pass
    assert len(skl) == 4
    assert 1 in skl
