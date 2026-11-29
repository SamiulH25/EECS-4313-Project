from sortedcontainers import SortedList

def test_count_value_between_maxes():
    """Test count for value between maxes."""
    sl = SortedList([1, 2, 2, 3, 3, 3, 4, 4, 4, 4])
    assert sl.count(3) == 3

def test_count_value_between_maxes_3():
    """Test count for value between maxes."""
    sl = SortedList([1, 2, 2, 3, 3, 3, 4, 4, 4, 4])
    assert sl.count(1) == 1
