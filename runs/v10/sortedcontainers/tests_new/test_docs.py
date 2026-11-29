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
    assert checker.check_output(want, got, _FLAGS | flags), 'documented output differs\n--- expected ---\n' + want + '--- got ---\n' + got
try:
    from sortedcontainers import *
except ImportError:
    pass
try:
    from sortedcontainers import SortedDict
except ImportError:
    pass
try:
    from sortedcontainers import SortedList
except ImportError:
    pass
try:
    from sortedcontainers import SortedSet
except ImportError:
    pass
try:
    from sortedcontainers.sortedlist import SortedKeyList
except ImportError:
    pass

def test_doc_000_sortedcontainers_04():
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sl.count('c')
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '1000000\n')

def test_doc_005_popitem_01():
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sd.popitem()
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")

def test_doc_005_popitem_02():
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.popitem()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sd.popitem(0)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('a', 1)\n")

def test_doc_006_peekitem_01():
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sd.peekitem()
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")

def test_doc_016_contains_01():
    sl = SortedList([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = 3 in sl
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')

def test_doc_017_discard_03():
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(5)
    sl.discard(0)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sl == [1, 2, 3, 4]
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')

def test_doc_019_delitem_04():
    sl = SortedList('abcde')
    del sl[2]
    sl
    del sl[:2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sl
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['d', 'e'])\n")

def test_doc_025_count_01():
    sl = SortedList([1, 2, 2, 3, 3, 3, 4, 4, 4, 4])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sl.count(3)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')

def test_doc_050_contains_01():
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = 3 in ss
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')

def test_doc_052_delitem_04():
    ss = SortedSet('abcde')
    del ss[2]
    ss
    del ss[:2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = ss
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedSet(['d', 'e'])\n")

def test_doc_066_rst_04():
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10000000
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = sl.count('c')
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '10000000\n')
