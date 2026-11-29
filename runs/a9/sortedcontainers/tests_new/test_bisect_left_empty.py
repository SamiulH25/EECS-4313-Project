import sortedcontainers

def test_bisect_left_empty():
    sl = sortedcontainers.SortedList()
    result = sl.bisect_left(42)
    expected = 0
    assert result == expected, f'Expected {expected}, got {result}'
if __name__ == '__main__':
    test_bisect_left_empty()
    test_bisect_left_single_element()
    test_bisect_left_with_duplicates()
    print('All tests passed!')
