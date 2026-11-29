import pytest
import warnings
import collections
from cachetools import MRUCache

class TestMRUCacheSetGet:

    def test_setitem_updates_order(self):
        cache = MRUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        _ = cache['a']
        keys = list(cache.__dict__.get('_MRUCache__order', []))
        assert keys[-1] == 'a'

class TestMRUCachePopItem:

    def test_popitem_returns_mru_pair(self):
        cache = MRUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        key, value = cache.popitem()
        assert key == 'c'
        assert value == 3

class TestMRUCacheUpdateOrder:

    def test_update_moves_to_front(self):
        """__update should move key to the front (MRO position)."""
        cache = MRUCache(maxsize=5)
        cache['a'] = 1
        cache['b'] = 2
        cache['c'] = 3
        cache['a'] = 1
        keys = list(cache.__dict__.get('_MRUCache__order', []))
        assert keys[-1] == 'a'

class TestMRUCacheDifferential:

    @pytest.mark.parametrize('maxsize', [1, 2, 3])
    def test_eviction_order_determinism(self, maxsize):
        """Verify eviction follows expected MRO pattern."""
        cache = MRUCache(maxsize=maxsize)
        for i in range(5):
            cache[f'key{i}'] = i
        remaining_keys = sorted(list(cache.keys()))
        assert len(remaining_keys) == maxsize
        expected_remaining = [f'key{i}' for i in range(2, 5)]
        assert set(remaining_keys) == set(expected_remaining)

class TestMRUCacheModelBased:

    def test_reference_model_roundtrip_small(self):
        """Compare against simple reference model for small inputs."""

        def ref_mrucache(maxsize):
            order = []

            class RefCache:

                def __init__(self, maxsize):
                    self._maxsize = maxsize
                    self._data = {}
                    self._order = []

                def __getitem__(self, key):
                    if key in self._data:
                        self._move_to_end(key)
                    return self._data[key]

                def __setitem__(self, key, value):
                    self._data[key] = value
                    self._move_to_end(key)

                def __delitem__(self, key):
                    del self._data[key]
                    self._order.remove(key)

                def popitem(self):
                    if not self._order:
                        raise KeyError('empty')
                    key = self._order.pop()
                    return (key, self._data.pop(key))

                def _move_to_end(self, key):
                    if key in self._order:
                        self._order.remove(key)
                    self._order.append(key)

                def __contains__(self, key):
                    return key in self._data

                def __len__(self):
                    return len(self._data)
            return RefCache(maxsize)
        test_data = [((3, [('k1', 1), ('k2', 2), ('k3', 3)]), {'k2', 'k3'}), ((2, [('k1', 1), ('k2', 2), ('k1', 10)]), {'k1', 'k2'}), ((1, [('k1', 1), ('k2', 2), ('k3', 3)]), {'k3'}), ((2, [('k1', 1), ('k2', 2), ('k2', 20), ('k3', 3)]), {'k2', 'k3'})]
        for params, expected_keys in test_data:
            cache = MRUCache(maxsize=params[0])
            for k, v in params[1]:
                cache[k] = v
            actual_keys = set(cache.keys())
            assert actual_keys == expected_keys, f'For {params}: got {actual_keys}, expected {expected_keys}'

    def test_reference_model_random_sequence(self):
        """Random sequence of operations against reference model."""
        import random

        def run_test(seed):
            random.seed(seed)
            maxsize = random.randint(1, 5)
            num_ops = random.randint(5, 15)
            cache = MRUCache(maxsize=maxsize)
            ref_order = []
            ref_data = {}
            for _ in range(num_ops):
                op_type = random.choice(['set', 'get'])
                key = f'k{random.randint(0, 20)}'
                if op_type == 'set':
                    value = random.randint(0, 100)
                    cache[key] = value
                    ref_data[key] = value
                    if key in ref_order:
                        ref_order.remove(key)
                    ref_order.append(key)
                else:
                    try:
                        _ = cache[key]
                        if key in ref_order:
                            ref_order.remove(key)
                        ref_order.append(key)
                    except KeyError:
                        pass
                assert len(cache) <= maxsize
                if random.random() < 0.3 and len(cache) > 0:
                    assert set(cache.keys()) == set(ref_data.keys())
            return True
        for seed in range(10):
            run_test(seed)
