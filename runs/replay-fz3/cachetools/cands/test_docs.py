"""Tests mined from documentation examples (expected outputs written by the project's authors)."""
import builtins
import contextlib
import doctest

import pytest


class _Out:
    def __init__(self):
        self.parts = []

    def write(self, text):
        self.parts.append(text)
        return len(text)

    def flush(self):
        pass


_FLAGS = doctest.ELLIPSIS | doctest.NORMALIZE_WHITESPACE


def _match(got, want, flags=0):
    checker = doctest.OutputChecker()
    assert checker.check_output(want, got, _FLAGS | flags), (
        "documented output differs\n--- expected ---\n" + want + "--- got ---\n" + got)


try:
    from cachetools import *  # noqa: F401,F403
except ImportError:
    pass

import time



def test_doc_000_rst_04():
    # from docs/index.rst, example 5
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        c['c'] = 3
    _match(''.join(_o.parts), 'Key "a" evicted with value "1"\n')


def test_doc_000_rst_07():
    # from docs/index.rst, example 8
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        c['a'] = 1
    _match(''.join(_o.parts), 'Expired items: []\n')


def test_doc_000_rst_08():
    # from docs/index.rst, example 9
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        c['b'] = 2
    _match(''.join(_o.parts), 'Expired items: []\n')


def test_doc_000_rst_10():
    # from docs/index.rst, example 11
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        c['c'] = 3
    _match(''.join(_o.parts), "Expired items: [('a', 1), ('b', 2)]\n")


def test_doc_000_rst_14():
    # from docs/index.rst, example 15
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    c['c'] = 3
    class PepStore(LRUCache):
        def __missing__(self, key):
            """Retrieve text of a Python Enhancement Proposal"""
            url = 'http://www.python.org/dev/peps/pep-%04d/' % key
            with urllib.request.urlopen(url) as s:
                pep = s.read()
                self[key] = pep  # store text in cache
                return pep
    peps = PepStore(maxsize=4)
    for n in 8, 9, 290, 308, 320, 8, 218, 320, 279, 289, 320:
        pep = peps[n]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (print(sorted(peps.keys())))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '[218, 279, 289, 320]\n')


def test_doc_000_rst_16():
    # from docs/index.rst, example 17
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    c['c'] = 3
    class PepStore(LRUCache):
        def __missing__(self, key):
            """Retrieve text of a Python Enhancement Proposal"""
            url = 'http://www.python.org/dev/peps/pep-%04d/' % key
            with urllib.request.urlopen(url) as s:
                pep = s.read()
                self[key] = pep  # store text in cache
                return pep
    peps = PepStore(maxsize=4)
    for n in 8, 9, 290, 308, 320, 8, 218, 320, 279, 289, 320:
        pep = peps[n]
    print(sorted(peps.keys()))
    @cached(cache={})
    def fib(n):
        'Compute the nth number in the Fibonacci sequence'
        return n if n < 2 else fib(n - 1) + fib(n - 2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (fib(42))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '267914296\n')


def test_doc_000_rst_19():
    # from docs/index.rst, example 20
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    c['c'] = 3
    class PepStore(LRUCache):
        def __missing__(self, key):
            """Retrieve text of a Python Enhancement Proposal"""
            url = 'http://www.python.org/dev/peps/pep-%04d/' % key
            with urllib.request.urlopen(url) as s:
                pep = s.read()
                self[key] = pep  # store text in cache
                return pep
    peps = PepStore(maxsize=4)
    for n in 8, 9, 290, 308, 320, 8, 218, 320, 279, 289, 320:
        pep = peps[n]
    print(sorted(peps.keys()))
    @cached(cache={})
    def fib(n):
        'Compute the nth number in the Fibonacci sequence'
        return n if n < 2 else fib(n - 1) + fib(n - 2)
    fib(42)
    @cached(cache=LRUCache(maxsize=32), info=True)
    def get_pep(num):
        url = 'http://www.python.org/dev/peps/pep-%04d/' % num
        with urllib.request.urlopen(url) as s:
            return s.read()
    for n in 8, 290, 308, 320, 8, 218, 320, 279, 289, 320, 9991:
        pep = get_pep(n)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (get_pep.cache_info())
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'CacheInfo(hits=3, misses=8, maxsize=32, currsize=8)\n')


def test_doc_000_rst_25():
    # from docs/index.rst, example 26
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    c['c'] = 3
    class PepStore(LRUCache):
        def __missing__(self, key):
            """Retrieve text of a Python Enhancement Proposal"""
            url = 'http://www.python.org/dev/peps/pep-%04d/' % key
            with urllib.request.urlopen(url) as s:
                pep = s.read()
                self[key] = pep  # store text in cache
                return pep
    peps = PepStore(maxsize=4)
    for n in 8, 9, 290, 308, 320, 8, 218, 320, 279, 289, 320:
        pep = peps[n]
    print(sorted(peps.keys()))
    @cached(cache={})
    def fib(n):
        'Compute the nth number in the Fibonacci sequence'
        return n if n < 2 else fib(n - 1) + fib(n - 2)
    fib(42)
    @cached(cache=LRUCache(maxsize=32), info=True)
    def get_pep(num):
        url = 'http://www.python.org/dev/peps/pep-%04d/' % num
        with urllib.request.urlopen(url) as s:
            return s.read()
    for n in 8, 290, 308, 320, 8, 218, 320, 279, 289, 320, 9991:
        pep = get_pep(n)
    get_pep.cache_info()
    from cachetools.keys import hashkey
    from functools import partial
    numcache = {}
    @cached(numcache, key=partial(hashkey, 'fib'))
    def fib(n):
       return n if n < 2 else fib(n - 1) + fib(n - 2)
    @cached(numcache, key=partial(hashkey, 'luc'))
    def luc(n):
       return 2 - n if n < 2 else luc(n - 1) + luc(n - 2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (fib(42))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '267914296\n')


def test_doc_000_rst_26():
    # from docs/index.rst, example 27
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    c['c'] = 3
    class PepStore(LRUCache):
        def __missing__(self, key):
            """Retrieve text of a Python Enhancement Proposal"""
            url = 'http://www.python.org/dev/peps/pep-%04d/' % key
            with urllib.request.urlopen(url) as s:
                pep = s.read()
                self[key] = pep  # store text in cache
                return pep
    peps = PepStore(maxsize=4)
    for n in 8, 9, 290, 308, 320, 8, 218, 320, 279, 289, 320:
        pep = peps[n]
    print(sorted(peps.keys()))
    @cached(cache={})
    def fib(n):
        'Compute the nth number in the Fibonacci sequence'
        return n if n < 2 else fib(n - 1) + fib(n - 2)
    fib(42)
    @cached(cache=LRUCache(maxsize=32), info=True)
    def get_pep(num):
        url = 'http://www.python.org/dev/peps/pep-%04d/' % num
        with urllib.request.urlopen(url) as s:
            return s.read()
    for n in 8, 290, 308, 320, 8, 218, 320, 279, 289, 320, 9991:
        pep = get_pep(n)
    get_pep.cache_info()
    from cachetools.keys import hashkey
    from functools import partial
    numcache = {}
    @cached(numcache, key=partial(hashkey, 'fib'))
    def fib(n):
       return n if n < 2 else fib(n - 1) + fib(n - 2)
    @cached(numcache, key=partial(hashkey, 'luc'))
    def luc(n):
       return 2 - n if n < 2 else luc(n - 1) + luc(n - 2)
    fib(42)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (luc(42))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '599074578\n')


def test_doc_000_rst_27():
    # from docs/index.rst, example 28
    class MyCache(LRUCache):
        def popitem(self):
            key, value = super().popitem()
            print('Key "%s" evicted with value "%s"' % (key, value))
            return key, value
    c = MyCache(maxsize=2)
    c['a'] = 1
    c['b'] = 2
    c['c'] = 3
    class ExpCache(TTLCache):
        def expire(self, time=None):
            items = super().expire(time)
            print(f"Expired items: {items}")
            return items
    c = ExpCache(maxsize=10, ttl=1.0)
    c['a'] = 1
    c['b'] = 2
    time.sleep(1.5)
    c['c'] = 3
    class PepStore(LRUCache):
        def __missing__(self, key):
            """Retrieve text of a Python Enhancement Proposal"""
            url = 'http://www.python.org/dev/peps/pep-%04d/' % key
            with urllib.request.urlopen(url) as s:
                pep = s.read()
                self[key] = pep  # store text in cache
                return pep
    peps = PepStore(maxsize=4)
    for n in 8, 9, 290, 308, 320, 8, 218, 320, 279, 289, 320:
        pep = peps[n]
    print(sorted(peps.keys()))
    @cached(cache={})
    def fib(n):
        'Compute the nth number in the Fibonacci sequence'
        return n if n < 2 else fib(n - 1) + fib(n - 2)
    fib(42)
    @cached(cache=LRUCache(maxsize=32), info=True)
    def get_pep(num):
        url = 'http://www.python.org/dev/peps/pep-%04d/' % num
        with urllib.request.urlopen(url) as s:
            return s.read()
    for n in 8, 290, 308, 320, 8, 218, 320, 279, 289, 320, 9991:
        pep = get_pep(n)
    get_pep.cache_info()
    from cachetools.keys import hashkey
    from functools import partial
    numcache = {}
    @cached(numcache, key=partial(hashkey, 'fib'))
    def fib(n):
       return n if n < 2 else fib(n - 1) + fib(n - 2)
    @cached(numcache, key=partial(hashkey, 'luc'))
    def luc(n):
       return 2 - n if n < 2 else luc(n - 1) + luc(n - 2)
    fib(42)
    luc(42)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (list(sorted(numcache.items())))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "[..., (('fib', 42), 267914296), ..., (('luc', 42), 599074578)]\n")

