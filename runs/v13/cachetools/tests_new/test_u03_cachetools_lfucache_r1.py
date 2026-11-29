from cachetools import *
import pytest
from hypothesis import given, strategies as st
import random
from collections import Counter
from cachetools import LFUCache

@given(st.data())
def test_lfu_evicts_least_frequent(data):
    """LFU cache should evict the item with the lowest frequency count."""
    n = data.draw(st.integers(1, 10))
    maxsize = data.draw(st.integers(2, 5))
    keys = [data.draw(st.integers(0, 100)) for _ in range(n)]
    values = [data.draw(st.integers(0, 100)) for _ in range(n)]
    cache = LFUCache(maxsize=maxsize)
    ref_counter = Counter()
    for k, v in zip(keys, values):
        cache[k] = v
        ref_counter[k] = 0
    for k in keys:
        if k in cache:
            ref_counter[k] += 1
            _ = cache[k]
    while len(cache) > 0:
        try:
            k, v = cache.popitem()
        except KeyError:
            break
        ref_counter[k] -= 1
    ref_cache = LFUCache(maxsize=maxsize)
    ref_counter2 = Counter()
    for k, v in zip(keys, values):
        ref_cache[k] = v
        ref_counter2[k] = 0
    for k in keys:
        if k in ref_cache:
            ref_counter2[k] += 1
            _ = ref_cache[k]
    eviction_order = []
    while len(ref_cache) > 0:
        try:
            k, v = ref_cache.popitem()
            eviction_order.append((k, ref_counter2[k]))
        except KeyError:
            break
    for i in range(len(eviction_order) - 1):
        evicted_count = eviction_order[i][1]
        remaining_count = eviction_order[i + 1][1]
        assert remaining_count <= evicted_count, f'Eviction order wrong: item with count {remaining_count} evicted before item with count {evicted_count}'
