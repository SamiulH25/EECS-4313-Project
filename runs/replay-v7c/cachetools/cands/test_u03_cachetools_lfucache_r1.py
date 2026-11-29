from cachetools import *  # noqa: F401,F403
import pytest
from hypothesis import given, strategies as st
from collections import Counter

from cachetools import LFUCache


class TestLFUInit:
    def test_init_default(self):
        c = LFUCache(maxsize=5)
        assert c.maxsize == 5
        assert c.currsize == 0
        assert len(c) == 0

    def test_init_with_getsizeof(self):
        c = LFUCache(maxsize=5, getsizeof=lambda x: x)
        assert c.maxsize == 5
        assert c.currsize == 0

    def test_init_maxsize_zero(self):
        with pytest.raises(ValueError):
            LFUCache(maxsize=0)

    def test_init_maxsize_one(self):
        c = LFUCache(maxsize=1)
        assert c.maxsize == 1
        c['a'] = 1
        assert c.currsize == 1


class TestLFUGetItem:
    def test_getitem_basic(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        assert c['a'] == 1

    def test_getitem_increments_counter(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        # Access 'a' twice to increment its count
        c['a']
        c['a']
        # Access 'b' once
        c['b']
        # 'a' should have count 2, 'b' should have count 1
        assert c._LFUCache__counter['a'] == 2
        assert c._LFUCache__counter['b'] == 1

    def test_getitem_key_not_present_raises_keyerror(self):
        c = LFUCache(maxsize=10)
        with pytest.raises(KeyError):
            c['nonexistent']

    def test_getitem_key_not_in_cache_no_crash(self):
        c = LFUCache(maxsize=10)
        # Try to access a key that's not in cache - should raise KeyError, not crash
        with pytest.raises(KeyError):
            c['missing']

    def test_getitem_after_deletion(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        del c['a']
        with pytest.raises(KeyError):
            c['a']


class TestLFUSetItem:
    def test_setitem_basic(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        assert c['a'] == 1

    def test_setitem_initially_creates_entry_with_count_1(self):
        c = LFUCache(maxsize=10)
        c['new'] = 42
        # First set of a new item should give it frequency 1
        assert c._LFUCache__counter['new'] == 1

    def test_setitem_existing_item_resets_count(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        c['a']  # Increment 'a' count
        c['a']  # Increment 'a' count again
        assert c._LFUCache__counter['a'] == 2
        # Now update 'a' - this should reset its count to 1
        c['a'] = 100
        assert c._LFUCache__counter['a'] == 1

    def test_setitem_updates_value(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['a'] = 2
        assert c['a'] == 2


class TestLFUDelItem:
    def test_delitem_basic(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        del c['a']
        assert 'a' not in c

    def test_delitem_removes_from_counter(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        del c['a']
        assert 'a' not in c._LFUCache__counter
        assert 'b' in c._LFUCache__counter

    def test_delitem_on_empty_cache_raises_keyerror(self):
        c = LFUCache(maxsize=10)
        with pytest.raises(KeyError):
            del c['a']

    def test_delitem_then_get_raises_keyerror(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        del c['a']
        with pytest.raises(KeyError):
            c['a']


class TestLFUPopitem:
    def test_popitem_basic(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        result = c.popitem()
        assert result == ('a', 1)

    def test_popitem_returns_least_frequently_used(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        # Access 'a' more times than 'b'
        for _ in range(3):
            c['a']
        c['b']  # Only once
        # popitem should return 'b' since it's less frequently used
        result = c.popitem()
        assert result[0] == 'b'

    def test_popitem_empty_cache_raises_keyerror(self):
        c = LFUCache(maxsize=10)
        with pytest.raises(KeyError):
            c.popitem()

    def test_popitem_single_item(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        result = c.popitem()
        assert result == ('a', 1)
        assert len(c) == 0

    def test_popitem_multiple_items(self):
        c = LFUCache(maxsize=10)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3
        # All items have same frequency, first inserted should be popped (or any with min freq)
        result1 = c.popitem()
        result2 = c.popitem()
        result3 = c.popitem()
        assert len(result1) == 2
        assert len(result2) == 2
        assert len(result3) == 2


class TestLFUReferenceModel:
    @pytest.fixture
    def reference_model(self):
        """A simple reference implementation using OrderedDict and Counter."""
        from collections import OrderedDict
        
        class RefLFU:
            def __init__(self, maxsize):
                self.maxsize = maxsize
                self.data = OrderedDict()
                self.counter = Counter()
            
            def __setitem__(self, key, value):
                if key in self.data:
                    self.counter[key] -= 1
                    self.data.move_to_end(key)
                else:
                    self.counter[key] = 1
                if key not in self.data or self.counter[key] >= 1:
                    self.data[key] = value
                    while len(self.data) > self.maxsize:
                        # Find least frequent
                        min_freq = min(self.counter.values())
                        candidates = [k for k, v in self.counter.items() if v == min_freq]
                        # Remove oldest among candidates
                        for k in list(self.data.keys()):
                            if k in candidates:
                                del self.data[k]
                                del self.counter[k]
                                break
            
            def __getitem__(self, key):
                if key not in self.data:
                    raise KeyError(key)
                self.counter[key] += 1
                self.data.move_to_end(key)
                return self.data[key]
            
            def __delitem__(self, key):
                if key in self.data:
                    del self.data[key]
                    del self.counter[key]
                else:
                    raise KeyError(key)
            
            def __contains__(self, key):
                return key in self.data
            
            def __len__(self):
                return len(self.data)
            
            def __iter__(self):
                return iter(self.data)
            
            def popitem(self):
                if not self.data:
                    raise KeyError("LFU is empty")
                # Find least frequent
                min_freq = min(self.counter.values())
                candidates = [k for k, v in self.counter.items() if v == min_freq]
                # Pick the one that was added earliest among candidates
                candidates.sort(key=lambda k: next(iter(self.data[k]) if isinstance(self.data.get(k, ()), dict) else []))
                # Actually just find the first one in insertion order
                for k in self.data:
                    if self.counter[k] == min_freq:
                        val = self.data.pop(k)
                        del self.counter[k]
                        return (k, val)
                raise KeyError("LFU is empty")
        
        return RefLFU

    @given(st.integers(min_value=1, max_value=10), st.lists(st.integers(), max_size=10))
    def test_lfu_equivalence_setitem_sequence(self, maxsize, ops):
        """Test that LFUCache and reference model agree on setitem sequences."""
        ref = self.reference_model(maxsize)
        lfu = LFUCache(maxsize=maxsize)
        
        for op in ops:
            if op == 'SET':
                # Generate random key-value pair
                key = str(len(lfu))
                value = op[1] if len(op) > 1 else 1
                ref[key] = value
                lfu[key] = value
            elif op == 'GET':
                key = str(len(lfu))
                try:
                    ref[key]
                    lfu[key]
                except KeyError:
                    pass
            elif op == 'DEL':
                key = str(len(lfu))
                try:
                    del ref[key]
                    del lfu[key]
                except KeyError:
                    pass
        
        # Check lengths match
        assert len(ref) == len(lfu)
        # Check all keys present
        assert set(ref.keys()) == set(lfu.keys())
        # Check all values match
        for k in ref:
            assert ref[k] == lfu[k]

    @given(st.integers(min_value=1, max_value=8), st.lists(st.integers(), max_size=6))
    def test_lfu_popitem_agrees(self, maxsize, ops):
        """Test that popitem returns correct items."""
        ref = self.reference_model(maxsize)
        lfu = LFUCache(maxsize=maxsize)
        
        # Build up cache
        for i in range(min(len(ops), maxsize * 2)):
            key = str(i)
            ref[key] = i
            lfu[key] = i
        
        # Perform popitem operations
        for _ in range(min(len(ops), len(ref))):
            ref_result = ref.popitem()
            lfu_result = lfu.popitem()
            assert ref_result == lfu_result


class TestLFUBoundaryConditions:
    def test_maxsize_two_boundary(self):
        """Test with exactly maxsize items."""
        c = LFUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        assert len(c) == 2
        
        # Add third item, should evict one
        c['c'] = 3
        assert len(c) == 2
        assert 'c' in c

    def test_access_all_items_same_frequency(self):
        """Test when all items have same frequency."""
        c = LFUCache(maxsize=3)
        c['a'] = 1
        c['b'] = 2
        c['c'] = 3
        # All have frequency 1, accessing them equally
        c['a']
        c['b']
        c['c']
        # Now all have frequency 2, popitem should pick one consistently
        result = c.popitem()
        assert len(result) == 2
        assert result[1] in [1, 2, 3]

    def test_eviction_order_with_different_frequencies(self):
        """Test eviction respects frequency differences."""
        c = LFUCache(maxsize=2)
        c['a'] = 1
        c['b'] = 2
        # Make 'a' more frequent
        c['a']
        c['a']
        # Add 'c', should evict 'b' (freq 1) over 'a' (freq 2)
        c['c'] = 3
        assert 'b' not in c
        assert 'a' in c
        assert 'c' in c
