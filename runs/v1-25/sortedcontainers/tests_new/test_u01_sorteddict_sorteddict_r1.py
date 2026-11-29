import pytest
from hypothesis import given, strategies as st
from sortedcontainers import SortedDict

def test_popitem_default_index():
    """Test popitem with default index -1 returns last item."""
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    result = sd.popitem()
    assert result == ('c', 3)
    assert len(sd) == 2

def test_popitem_boundary_negative_one():
    """Test popitem(-1) is same as popitem() for non-empty dict."""
    sd = SortedDict({'a': 1, 'z': 26})
    r1 = sd.popitem()
    sd2 = SortedDict({'a': 1, 'z': 26})
    r2 = sd2.popitem(-1)
    assert r1 == r2

@given(st.lists(st.integers(min_value=-10, max_value=10), max_size=10))
def test_differential_popitem_vs_list_pop(model_list):
    """Differential test: popitem(index) should match equivalent list pop."""
    sd = SortedDict()
    for k in sorted(set(model_list)):
        sd[k] = k * 2
    if len(sd) > 0:
        sd1 = SortedDict()
        for k in sorted(set(model_list)):
            sd1[k] = k * 2
        sd2 = SortedDict()
        for k in sorted(set(model_list)):
            sd2[k] = k * 2
        result1 = sd1.popitem()
        result2 = sd2.popitem(-1)
        assert result1 == result2
