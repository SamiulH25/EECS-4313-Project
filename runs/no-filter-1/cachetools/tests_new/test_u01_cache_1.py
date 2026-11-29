from cachetools import *
from cachetools import Cache

def test_cache_size_boundary():
    """Test that cache size boundary is handled correctly."""
    cache = Cache(maxsize=3)
    cache[1] = 10
    cache[2] = 20
    cache[3] = 30
    cache[4] = 40
    assert len(cache) == 4
    assert 4 in cache
    assert 1 not in cache
