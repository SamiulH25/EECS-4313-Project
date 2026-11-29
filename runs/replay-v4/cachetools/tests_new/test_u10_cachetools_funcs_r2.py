from cachetools import cached
from cachetools import *
import pytest
from cachetools import LRUCache, TTLCache, cached, keys
import hypothesis
from hypothesis import given, strategies as st

def reference_cached(cache=None, key=lambda *a: a, lock=None, info=False):
    """Reference implementation of the cached decorator."""

    def decorator(func):
        if cache is None:

            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            def cache_clear():
                pass
            cache_info = None
        elif lock is None:

            def wrapper(*args, **kwargs):
                k = key(*args, **kwargs)
                try:
                    return cache[k]
                except KeyError:
                    pass
                v = func(*args, **kwargs)
                try:
                    cache[k] = v
                except ValueError:
                    pass
                return v

            def cache_clear():
                cache.clear()
            cache_info = None
        else:

            def wrapper(*args, **kwargs):
                k = key(*args, **kwargs)
                try:
                    with lock:
                        return cache[k]
                except KeyError:
                    pass
                v = func(*args, **kwargs)
                try:
                    with lock:
                        return cache.setdefault(k, v)
                except ValueError:
                    return v

            def cache_clear():
                with lock:
                    cache.clear()
            cache_info = None
        wrapper.cache = cache
        wrapper.cache_key = key
        wrapper.cache_lock = lock
        wrapper.cache_clear = cache_clear
        wrapper.cache_info = cache_info
        return wrapper
    return decorator

def reference_cached_with_hits_misses(cache=None, key=lambda *a: a, lock=None, info=False):
    """Reference implementation tracking hits and misses."""

    def decorator(func):
        hits = misses = 0
        if info:

            def getinfo():
                if isinstance(cache, object) and hasattr(cache, 'maxsize'):
                    return (hits, misses, cache.maxsize, len(cache))
                elif isinstance(cache, dict):
                    return (hits, misses, None, len(cache))
                else:
                    return (hits, misses, 0, 0)
            if cache is None:

                def wrapper(*args, **kwargs):
                    nonlocal misses
                    misses += 1
                    return func(*args, **kwargs)

                def cache_clear():
                    nonlocal hits, misses
                    hits = misses = 0
                cache_info = getinfo
            elif lock is None:

                def wrapper(*args, **kwargs):
                    nonlocal hits, misses
                    k = key(*args, **kwargs)
                    try:
                        result = cache[k]
                        return result
                    except KeyError:
                        misses += 1
                    v = func(*args, **kwargs)
                    try:
                        cache[k] = v
                    except ValueError:
                        pass
                    return v

                def cache_clear():
                    nonlocal hits, misses
                    cache.clear()
                    hits = misses = 0
                cache_info = getinfo
            else:

                def wrapper(*args, **kwargs):
                    nonlocal hits, misses
                    k = key(*args, **kwargs)
                    try:
                        with lock:
                            result = cache[k]
                            hits += 1
                            return result
                    except KeyError:
                        with lock:
                            misses += 1
                    v = func(*args, **kwargs)
                    try:
                        with lock:
                            return cache.setdefault(k, v)
                    except ValueError:
                        return v

                def cache_clear():
                    nonlocal hits, misses
                    with lock:
                        cache.clear()
                        hits = misses = 0
                cache_info = lambda: getinfo()
        elif cache is None:

            def wrapper(*args, **kwargs):
                return func(*args, **kwargs)

            def cache_clear():
                pass
            cache_info = None
        elif lock is None:

            def wrapper(*args, **kwargs):
                k = key(*args, **kwargs)
                try:
                    return cache[k]
                except KeyError:
                    pass
                v = func(*args, **kwargs)
                try:
                    cache[k] = v
                except ValueError:
                    pass
                return v

            def cache_clear():
                cache.clear()
            cache_info = None
        else:

            def wrapper(*args, **kwargs):
                k = key(*args, **kwargs)
                try:
                    with lock:
                        return cache[k]
                except KeyError:
                    pass
                v = func(*args, **kwargs)
                try:
                    with lock:
                        return cache.setdefault(k, v)
                except ValueError:
                    return v

            def cache_clear():
                with lock:
                    cache.clear()
            cache_info = None
        wrapper.cache = cache
        wrapper.cache_key = key
        wrapper.cache_lock = lock
        wrapper.cache_clear = cache_clear
        wrapper.cache_info = cache_info
        return wrapper
    return decorator

class TestInfoMethod:
    """Tests for cache_info() method at risk points L666, L736."""

    def test_cache_info_with_dict_cache(self):
        """cache_info should report correct values for dict cache."""
        cache = {}

        @cached(cache=cache, info=True)
        def f(x):
            return x * 2
        f(1)
        f(1)
        info = f.cache_info()
        assert info.hits == 1
        assert info.misses == 1
        assert info.currsize == 1

    def test_cache_info_after_clear(self):
        """cache_info should reset after cache_clear()."""
        cache = LRUCache(maxsize=5)

        @cached(cache=cache, info=True)
        def f(x):
            return x * 2
        f(1)
        f(1)
        info_before = f.cache_info()
        assert info_before.hits == 1
        assert info_before.misses == 1
        f.cache_clear()
        info_after = f.cache_info()
        assert info_after.hits == 0
        assert info_after.misses == 0
