import sortedcontainers

def test_bisect_left_empty():
    """bisect_left on empty list should return 0, not 1."""
    s = sortedcontainers.SortedList()
    result = s.bisect_left(5)
    assert result == 0, f'Expected 0 for empty list, got {result}'
if __name__ == '__main__':
    test_bisect_left_empty()
    test_bisect_right_empty()
    print('All tests passed')
