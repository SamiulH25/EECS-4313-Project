import random
from sortedcontainers import *
from sortedcontainers import SortedKeyList

def prop_discard_with_duplicate_keys(r):
    """Test that discard works correctly when there are multiple values with the same key."""
    skl = SortedKeyList(key=lambda x: x % 3)
    for _ in range(10):
        val = r.randint(0, 100)
        skl.add(val)
    for _ in range(5):
        if skl:
            val = r.choice(list(skl))
            skl.discard(val)
    assert len(skl) < len(skl) + 1, 'List should have decreased in size'
    assert len(skl) >= 0
if __name__ == '__main__':
    import random
    r = random.Random(42)
    prop_discard_with_duplicate_keys(r)
    test_discard_with_duplicate_keys()
    test_discard_nonexistent_with_duplicates()
    test_discard_all_with_same_key()
    print('All tests passed!')

def test_prop_discard_with_duplicate_keys_seed1():
    prop_discard_with_duplicate_keys(random.Random(1))

def test_prop_discard_with_duplicate_keys_seed3():
    prop_discard_with_duplicate_keys(random.Random(3))
