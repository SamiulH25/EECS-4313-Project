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
    from sortedcontainers import *  # noqa: F401,F403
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



def test_doc_000_sortedcontainers_02():
    # from sortedcontainers, example 3
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'b', 'c', 'd', 'e'])\n")


def test_doc_000_sortedcontainers_04():
    # from sortedcontainers, example 5
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.count('c'))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '1000000\n')


def test_doc_000_sortedcontainers_05():
    # from sortedcontainers, example 6
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    sl.count('c')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl[-3:])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['e', 'e', 'e']\n")


def test_doc_000_sortedcontainers_08():
    # from sortedcontainers, example 9
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'a': 1, 'b': 2, 'c': 3})\n")


def test_doc_000_sortedcontainers_09():
    # from sortedcontainers, example 10
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.popitem(index=-1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")


def test_doc_000_sortedcontainers_12():
    # from sortedcontainers, example 13
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd
    sd.popitem(index=-1)
    from sortedcontainers import SortedSet
    ss = SortedSet('abracadabra')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedSet(['a', 'b', 'c', 'd', 'r'])\n")


def test_doc_000_sortedcontainers_13():
    # from sortedcontainers, example 14
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 1000000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd
    sd.popitem(index=-1)
    from sortedcontainers import SortedSet
    ss = SortedSet('abracadabra')
    ss
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.bisect_left('c'))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '2\n')


def test_doc_001_init_01():
    # from sortedcontainers.sorteddict.SortedDict.__init__, example 2
    d = {'alpha': 1, 'beta': 2}
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (SortedDict([('alpha', 1), ('beta', 2)]) == d)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_001_init_02():
    # from sortedcontainers.sorteddict.SortedDict.__init__, example 3
    d = {'alpha': 1, 'beta': 2}
    SortedDict([('alpha', 1), ('beta', 2)]) == d
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (SortedDict({'alpha': 1, 'beta': 2}) == d)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_001_init_03():
    # from sortedcontainers.sorteddict.SortedDict.__init__, example 4
    d = {'alpha': 1, 'beta': 2}
    SortedDict([('alpha', 1), ('beta', 2)]) == d
    SortedDict({'alpha': 1, 'beta': 2}) == d
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (SortedDict(alpha=1, beta=2) == d)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_002_delitem_02():
    # from sortedcontainers.sorteddict.SortedDict.__delitem__, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    del sd['b']
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'a': 1, 'c': 3})\n")


def test_doc_002_delitem_03():
    # from sortedcontainers.sorteddict.SortedDict.__delitem__, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    del sd['b']
    sd
    with pytest.raises(getattr(builtins, 'KeyError', Exception)):
        del sd['z']


def test_doc_003_setitem_04():
    # from sortedcontainers.sorteddict.SortedDict.__setitem__, example 5
    sd = SortedDict()
    sd['c'] = 3
    sd['a'] = 1
    sd['b'] = 2
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'a': 1, 'b': 2, 'c': 3})\n")


def test_doc_004_pop_01():
    # from sortedcontainers.sorteddict.SortedDict.pop, example 2
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.pop('c'))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')


def test_doc_004_pop_02():
    # from sortedcontainers.sorteddict.SortedDict.pop, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.pop('c')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.pop('z', 26))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '26\n')


def test_doc_004_pop_03():
    # from sortedcontainers.sorteddict.SortedDict.pop, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.pop('c')
    sd.pop('z', 26)
    with pytest.raises(getattr(builtins, 'KeyError', Exception)):
        sd.pop('y')


def test_doc_005_popitem_01():
    # from sortedcontainers.sorteddict.SortedDict.popitem, example 2
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.popitem())
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")


def test_doc_005_popitem_02():
    # from sortedcontainers.sorteddict.SortedDict.popitem, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.popitem()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.popitem(0))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('a', 1)\n")


def test_doc_005_popitem_03():
    # from sortedcontainers.sorteddict.SortedDict.popitem, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.popitem()
    sd.popitem(0)
    with pytest.raises(getattr(builtins, 'IndexError', Exception)):
        sd.popitem(100)


def test_doc_006_peekitem_01():
    # from sortedcontainers.sorteddict.SortedDict.peekitem, example 2
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.peekitem())
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")


def test_doc_006_peekitem_02():
    # from sortedcontainers.sorteddict.SortedDict.peekitem, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.peekitem()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.peekitem(0))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('a', 1)\n")


def test_doc_006_peekitem_03():
    # from sortedcontainers.sorteddict.SortedDict.peekitem, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    sd.peekitem()
    sd.peekitem(0)
    with pytest.raises(getattr(builtins, 'IndexError', Exception)):
        sd.peekitem(100)


def test_doc_007_setdefault_01():
    # from sortedcontainers.sorteddict.SortedDict.setdefault, example 2
    sd = SortedDict()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.setdefault('a', 1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '1\n')


def test_doc_007_setdefault_02():
    # from sortedcontainers.sorteddict.SortedDict.setdefault, example 3
    sd = SortedDict()
    sd.setdefault('a', 1)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.setdefault('a', 10))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '1\n')


def test_doc_007_setdefault_03():
    # from sortedcontainers.sorteddict.SortedDict.setdefault, example 4
    sd = SortedDict()
    sd.setdefault('a', 1)
    sd.setdefault('a', 10)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'a': 1})\n")


def test_doc_008_view_delitem_03():
    # from sortedcontainers.sorteddict._view_delitem, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    view = sd.keys()
    del view[0]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'b': 2, 'c': 3})\n")


def test_doc_008_view_delitem_05():
    # from sortedcontainers.sorteddict._view_delitem, example 6
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    view = sd.keys()
    del view[0]
    sd
    del view[-1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'b': 2})\n")


def test_doc_008_view_delitem_07():
    # from sortedcontainers.sorteddict._view_delitem, example 8
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    view = sd.keys()
    del view[0]
    sd
    del view[-1]
    sd
    del view[:]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedDict({})\n')


def test_doc_009_getitem_02():
    # from sortedcontainers.sorteddict.SortedKeysView.__getitem__, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    skv = sd.keys()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skv[0])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'a'\n")


def test_doc_009_getitem_03():
    # from sortedcontainers.sorteddict.SortedKeysView.__getitem__, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    skv = sd.keys()
    skv[0]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skv[-1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'c'\n")


def test_doc_009_getitem_04():
    # from sortedcontainers.sorteddict.SortedKeysView.__getitem__, example 5
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    skv = sd.keys()
    skv[0]
    skv[-1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skv[:])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['a', 'b', 'c']\n")


def test_doc_009_getitem_05():
    # from sortedcontainers.sorteddict.SortedKeysView.__getitem__, example 6
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    skv = sd.keys()
    skv[0]
    skv[-1]
    skv[:]
    with pytest.raises(getattr(builtins, 'IndexError', Exception)):
        skv[100]


def test_doc_010_getitem_02():
    # from sortedcontainers.sorteddict.SortedItemsView.__getitem__, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (siv[0])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('a', 1)\n")


def test_doc_010_getitem_03():
    # from sortedcontainers.sorteddict.SortedItemsView.__getitem__, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    siv[0]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (siv[-1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")


def test_doc_010_getitem_04():
    # from sortedcontainers.sorteddict.SortedItemsView.__getitem__, example 5
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    siv[0]
    siv[-1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (siv[:])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "[('a', 1), ('b', 2), ('c', 3)]\n")


def test_doc_010_getitem_05():
    # from sortedcontainers.sorteddict.SortedItemsView.__getitem__, example 6
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    siv = sd.items()
    siv[0]
    siv[-1]
    siv[:]
    with pytest.raises(getattr(builtins, 'IndexError', Exception)):
        siv[100]


def test_doc_011_getitem_02():
    # from sortedcontainers.sorteddict.SortedValuesView.__getitem__, example 3
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (svv[0])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '1\n')


def test_doc_011_getitem_03():
    # from sortedcontainers.sorteddict.SortedValuesView.__getitem__, example 4
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    svv[0]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (svv[-1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')


def test_doc_011_getitem_04():
    # from sortedcontainers.sorteddict.SortedValuesView.__getitem__, example 5
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    svv[0]
    svv[-1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (svv[:])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '[1, 2, 3]\n')


def test_doc_011_getitem_05():
    # from sortedcontainers.sorteddict.SortedValuesView.__getitem__, example 6
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    svv = sd.values()
    svv[0]
    svv[-1]
    svv[:]
    with pytest.raises(getattr(builtins, 'IndexError', Exception)):
        svv[100]


def test_doc_012_init_01():
    # from sortedcontainers.sortedlist.SortedList.__init__, example 2
    sl = SortedList()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedList([])\n')


def test_doc_012_init_03():
    # from sortedcontainers.sortedlist.SortedList.__init__, example 4
    sl = SortedList()
    sl
    sl = SortedList([3, 1, 2, 5, 4])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedList([1, 2, 3, 4, 5])\n')


def test_doc_013_new_01():
    # from sortedcontainers.sortedlist.SortedList.__new__, example 2
    sl = SortedList()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (isinstance(sl, SortedList))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_013_new_03():
    # from sortedcontainers.sortedlist.SortedList.__new__, example 4
    sl = SortedList()
    isinstance(sl, SortedList)
    sl = SortedList(key=lambda x: -x)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (isinstance(sl, SortedList))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_013_new_04():
    # from sortedcontainers.sortedlist.SortedList.__new__, example 5
    sl = SortedList()
    isinstance(sl, SortedList)
    sl = SortedList(key=lambda x: -x)
    isinstance(sl, SortedList)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (isinstance(sl, SortedKeyList))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_014_add_04():
    # from sortedcontainers.sortedlist.SortedList.add, example 5
    sl = SortedList()
    sl.add(3)
    sl.add(1)
    sl.add(2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedList([1, 2, 3])\n')


def test_doc_015_update_02():
    # from sortedcontainers.sortedlist.SortedList.update, example 3
    sl = SortedList()
    sl.update([3, 1, 2])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedList([1, 2, 3])\n')


def test_doc_016_contains_01():
    # from sortedcontainers.sortedlist.SortedList.__contains__, example 2
    sl = SortedList([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (3 in sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_017_discard_03():
    # from sortedcontainers.sortedlist.SortedList.discard, example 4
    sl = SortedList([1, 2, 3, 4, 5])
    sl.discard(5)
    sl.discard(0)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl == [1, 2, 3, 4])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_018_remove_02():
    # from sortedcontainers.sortedlist.SortedList.remove, example 3
    sl = SortedList([1, 2, 3, 4, 5])
    sl.remove(5)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl == [1, 2, 3, 4])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_018_remove_03():
    # from sortedcontainers.sortedlist.SortedList.remove, example 4
    sl = SortedList([1, 2, 3, 4, 5])
    sl.remove(5)
    sl == [1, 2, 3, 4]
    with pytest.raises(getattr(builtins, 'ValueError', Exception)):
        sl.remove(0)


def test_doc_019_delitem_02():
    # from sortedcontainers.sortedlist.SortedList.__delitem__, example 3
    sl = SortedList('abcde')
    del sl[2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'b', 'd', 'e'])\n")


def test_doc_019_delitem_04():
    # from sortedcontainers.sortedlist.SortedList.__delitem__, example 5
    sl = SortedList('abcde')
    del sl[2]
    sl
    del sl[:2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['d', 'e'])\n")


def test_doc_020_getitem_01():
    # from sortedcontainers.sortedlist.SortedList.__getitem__, example 2
    sl = SortedList('abcde')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl[1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'b'\n")


def test_doc_020_getitem_02():
    # from sortedcontainers.sortedlist.SortedList.__getitem__, example 3
    sl = SortedList('abcde')
    sl[1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl[-1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'e'\n")


def test_doc_020_getitem_03():
    # from sortedcontainers.sortedlist.SortedList.__getitem__, example 4
    sl = SortedList('abcde')
    sl[1]
    sl[-1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl[2:5])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['c', 'd', 'e']\n")


def test_doc_021_islice_02():
    # from sortedcontainers.sortedlist.SortedList.islice, example 3
    sl = SortedList('abcdefghij')
    it = sl.islice(2, 6)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (list(it))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['c', 'd', 'e', 'f']\n")


def test_doc_022_irange_02():
    # from sortedcontainers.sortedlist.SortedList.irange, example 3
    sl = SortedList('abcdefghij')
    it = sl.irange('c', 'f')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (list(it))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['c', 'd', 'e', 'f']\n")


def test_doc_023_bisect_left_01():
    # from sortedcontainers.sortedlist.SortedList.bisect_left, example 2
    sl = SortedList([10, 11, 12, 13, 14])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.bisect_left(12))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '2\n')


def test_doc_024_bisect_right_01():
    # from sortedcontainers.sortedlist.SortedList.bisect_right, example 2
    sl = SortedList([10, 11, 12, 13, 14])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.bisect_right(12))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')


def test_doc_025_count_01():
    # from sortedcontainers.sortedlist.SortedList.count, example 2
    sl = SortedList([1, 2, 2, 3, 3, 3, 4, 4, 4, 4])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.count(3))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')


def test_doc_026_pop_01():
    # from sortedcontainers.sortedlist.SortedList.pop, example 2
    sl = SortedList('abcde')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.pop())
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'e'\n")


def test_doc_026_pop_02():
    # from sortedcontainers.sortedlist.SortedList.pop, example 3
    sl = SortedList('abcde')
    sl.pop()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.pop(2))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'c'\n")


def test_doc_026_pop_03():
    # from sortedcontainers.sortedlist.SortedList.pop, example 4
    sl = SortedList('abcde')
    sl.pop()
    sl.pop(2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'b', 'd'])\n")


def test_doc_027_index_01():
    # from sortedcontainers.sortedlist.SortedList.index, example 2
    sl = SortedList('abcde')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.index('d'))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')


def test_doc_027_index_02():
    # from sortedcontainers.sortedlist.SortedList.index, example 3
    sl = SortedList('abcde')
    sl.index('d')
    with pytest.raises(getattr(builtins, 'ValueError', Exception)):
        sl.index('z')


def test_doc_028_add_02():
    # from sortedcontainers.sortedlist.SortedList.__add__, example 3
    sl1 = SortedList('bat')
    sl2 = SortedList('cat')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl1 + sl2)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'a', 'b', 'c', 't', 't'])\n")


def test_doc_029_iadd_02():
    # from sortedcontainers.sortedlist.SortedList.__iadd__, example 3
    sl = SortedList('bat')
    sl += 'cat'
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'a', 'b', 'c', 't', 't'])\n")


def test_doc_030_mul_01():
    # from sortedcontainers.sortedlist.SortedList.__mul__, example 2
    sl = SortedList('abc')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl * 3)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'a', 'a', 'b', 'b', 'b', 'c', 'c', 'c'])\n")


def test_doc_031_imul_02():
    # from sortedcontainers.sortedlist.SortedList.__imul__, example 3
    sl = SortedList('abc')
    sl *= 3
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'a', 'a', 'b', 'b', 'b', 'c', 'c', 'c'])\n")


def test_doc_032_SortedKeyList_01():
    # from sortedcontainers.sortedlist.SortedKeyList, example 2
    from operator import neg
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (neg)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '<built-in function neg>\n')


def test_doc_032_SortedKeyList_02():
    # from sortedcontainers.sortedlist.SortedKeyList, example 3
    from operator import neg
    neg
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (neg(1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '-1\n')


def test_doc_033_init_02():
    # from sortedcontainers.sortedlist.SortedKeyList.__init__, example 3
    from operator import neg
    skl = SortedKeyList(key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedKeyList([], key=<built-in function neg>)\n')


def test_doc_033_init_04():
    # from sortedcontainers.sortedlist.SortedKeyList.__init__, example 5
    from operator import neg
    skl = SortedKeyList(key=neg)
    skl
    skl = SortedKeyList([3, 1, 2], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedKeyList([3, 2, 1], key=<built-in function neg>)\n')


def test_doc_034_add_05():
    # from sortedcontainers.sortedlist.SortedKeyList.add, example 6
    from operator import neg
    skl = SortedKeyList(key=neg)
    skl.add(3)
    skl.add(1)
    skl.add(2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedKeyList([3, 2, 1], key=<built-in function neg>)\n')


def test_doc_035_update_03():
    # from sortedcontainers.sortedlist.SortedKeyList.update, example 4
    from operator import neg
    skl = SortedKeyList(key=neg)
    skl.update([3, 1, 2])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedKeyList([3, 2, 1], key=<built-in function neg>)\n')


def test_doc_036_contains_02():
    # from sortedcontainers.sortedlist.SortedKeyList.__contains__, example 3
    from operator import neg
    skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (3 in skl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_037_discard_04():
    # from sortedcontainers.sortedlist.SortedKeyList.discard, example 5
    from operator import neg
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    skl.discard(1)
    skl.discard(0)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl == [5, 4, 3, 2])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_038_remove_03():
    # from sortedcontainers.sortedlist.SortedKeyList.remove, example 4
    from operator import neg
    skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
    skl.remove(5)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl == [4, 3, 2, 1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_038_remove_04():
    # from sortedcontainers.sortedlist.SortedKeyList.remove, example 5
    from operator import neg
    skl = SortedKeyList([1, 2, 3, 4, 5], key=neg)
    skl.remove(5)
    skl == [4, 3, 2, 1]
    with pytest.raises(getattr(builtins, 'ValueError', Exception)):
        skl.remove(0)


def test_doc_039_irange_03():
    # from sortedcontainers.sortedlist.SortedKeyList.irange, example 4
    from operator import neg
    skl = SortedKeyList([11, 12, 13, 14, 15], key=neg)
    it = skl.irange(14.5, 11.5)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (list(it))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '[14, 13, 12]\n')


def test_doc_040_irange_key_03():
    # from sortedcontainers.sortedlist.SortedKeyList.irange_key, example 4
    from operator import neg
    skl = SortedKeyList([11, 12, 13, 14, 15], key=neg)
    it = skl.irange_key(-14, -12)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (list(it))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '[14, 13, 12]\n')


def test_doc_041_bisect_left_02():
    # from sortedcontainers.sortedlist.SortedKeyList.bisect_left, example 3
    from operator import neg
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl.bisect_left(1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '4\n')


def test_doc_042_bisect_right_02():
    # from sortedcontainers.sortedlist.SortedKeyList.bisect_right, example 3
    from operator import neg
    skl = SortedList([5, 4, 3, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl.bisect_right(1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '5\n')


def test_doc_043_bisect_key_left_02():
    # from sortedcontainers.sortedlist.SortedKeyList.bisect_key_left, example 3
    from operator import neg
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl.bisect_key_left(-1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '4\n')


def test_doc_044_bisect_key_right_02():
    # from sortedcontainers.sortedlist.SortedKeyList.bisect_key_right, example 3
    from operator import neg
    skl = SortedList([5, 4, 3, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl.bisect_key_right(-1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '5\n')


def test_doc_045_count_02():
    # from sortedcontainers.sortedlist.SortedKeyList.count, example 3
    from operator import neg
    skl = SortedKeyList([4, 4, 4, 4, 3, 3, 3, 2, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl.count(2))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '2\n')


def test_doc_046_index_02():
    # from sortedcontainers.sortedlist.SortedKeyList.index, example 3
    from operator import neg
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl.index(2))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '3\n')


def test_doc_046_index_03():
    # from sortedcontainers.sortedlist.SortedKeyList.index, example 4
    from operator import neg
    skl = SortedKeyList([5, 4, 3, 2, 1], key=neg)
    skl.index(2)
    with pytest.raises(getattr(builtins, 'ValueError', Exception)):
        skl.index(0)


def test_doc_047_add_03():
    # from sortedcontainers.sortedlist.SortedKeyList.__add__, example 4
    from operator import neg
    skl1 = SortedKeyList([5, 4, 3], key=neg)
    skl2 = SortedKeyList([2, 1, 0], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl1 + skl2)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedKeyList([5, 4, 3, 2, 1, 0], key=<built-in function neg>)\n')


def test_doc_048_mul_02():
    # from sortedcontainers.sortedlist.SortedKeyList.__mul__, example 3
    from operator import neg
    skl = SortedKeyList([3, 2, 1], key=neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (skl * 2)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedKeyList([3, 3, 2, 2, 1, 1], key=<built-in function neg>)\n')


def test_doc_049_init_01():
    # from sortedcontainers.sortedset.SortedSet.__init__, example 2
    ss = SortedSet([3, 1, 2, 5, 4])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3, 4, 5])\n')


def test_doc_049_init_04():
    # from sortedcontainers.sortedset.SortedSet.__init__, example 5
    ss = SortedSet([3, 1, 2, 5, 4])
    ss
    from operator import neg
    ss = SortedSet([3, 1, 2, 5, 4], neg)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([5, 4, 3, 2, 1], key=<built-in function neg>)\n')


def test_doc_050_contains_01():
    # from sortedcontainers.sortedset.SortedSet.__contains__, example 2
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (3 in ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_051_getitem_01():
    # from sortedcontainers.sortedset.SortedSet.__getitem__, example 2
    ss = SortedSet('abcde')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss[2])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'c'\n")


def test_doc_051_getitem_02():
    # from sortedcontainers.sortedset.SortedSet.__getitem__, example 3
    ss = SortedSet('abcde')
    ss[2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss[-1])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'e'\n")


def test_doc_051_getitem_03():
    # from sortedcontainers.sortedset.SortedSet.__getitem__, example 4
    ss = SortedSet('abcde')
    ss[2]
    ss[-1]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss[2:5])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['c', 'd', 'e']\n")


def test_doc_052_delitem_02():
    # from sortedcontainers.sortedset.SortedSet.__delitem__, example 3
    ss = SortedSet('abcde')
    del ss[2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedSet(['a', 'b', 'd', 'e'])\n")


def test_doc_052_delitem_04():
    # from sortedcontainers.sortedset.SortedSet.__delitem__, example 5
    ss = SortedSet('abcde')
    del ss[2]
    ss
    del ss[:2]
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedSet(['d', 'e'])\n")


def test_doc_053_add_04():
    # from sortedcontainers.sortedset.SortedSet.add, example 5
    ss = SortedSet()
    ss.add(3)
    ss.add(1)
    ss.add(2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3])\n')


def test_doc_054_count_01():
    # from sortedcontainers.sortedset.SortedSet.count, example 2
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.count(3))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '1\n')


def test_doc_055_discard_03():
    # from sortedcontainers.sortedset.SortedSet.discard, example 4
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.discard(5)
    ss.discard(0)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss == set([1, 2, 3, 4]))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_056_pop_01():
    # from sortedcontainers.sortedset.SortedSet.pop, example 2
    ss = SortedSet('abcde')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.pop())
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'e'\n")


def test_doc_056_pop_02():
    # from sortedcontainers.sortedset.SortedSet.pop, example 3
    ss = SortedSet('abcde')
    ss.pop()
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.pop(2))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "'c'\n")


def test_doc_056_pop_03():
    # from sortedcontainers.sortedset.SortedSet.pop, example 4
    ss = SortedSet('abcde')
    ss.pop()
    ss.pop(2)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedSet(['a', 'b', 'd'])\n")


def test_doc_057_remove_02():
    # from sortedcontainers.sortedset.SortedSet.remove, example 3
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.remove(5)
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss == set([1, 2, 3, 4]))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'True\n')


def test_doc_057_remove_03():
    # from sortedcontainers.sortedset.SortedSet.remove, example 4
    ss = SortedSet([1, 2, 3, 4, 5])
    ss.remove(5)
    ss == set([1, 2, 3, 4])
    with pytest.raises(getattr(builtins, 'KeyError', Exception)):
        ss.remove(0)


def test_doc_058_difference_01():
    # from sortedcontainers.sortedset.SortedSet.difference, example 2
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.difference([4, 5, 6, 7]))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3])\n')


def test_doc_059_difference_update_02():
    # from sortedcontainers.sortedset.SortedSet.difference_update, example 3
    ss = SortedSet([1, 2, 3, 4, 5])
    _ = ss.difference_update([4, 5, 6, 7])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3])\n')


def test_doc_060_intersection_01():
    # from sortedcontainers.sortedset.SortedSet.intersection, example 2
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.intersection([4, 5, 6, 7]))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([4, 5])\n')


def test_doc_061_intersection_update_02():
    # from sortedcontainers.sortedset.SortedSet.intersection_update, example 3
    ss = SortedSet([1, 2, 3, 4, 5])
    _ = ss.intersection_update([4, 5, 6, 7])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([4, 5])\n')


def test_doc_062_symmetric_difference_01():
    # from sortedcontainers.sortedset.SortedSet.symmetric_difference, example 2
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.symmetric_difference([4, 5, 6, 7]))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3, 6, 7])\n')


def test_doc_063_symmetric_difference_update_02():
    # from sortedcontainers.sortedset.SortedSet.symmetric_difference_update, example 3
    ss = SortedSet([1, 2, 3, 4, 5])
    _ = ss.symmetric_difference_update([4, 5, 6, 7])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3, 6, 7])\n')


def test_doc_064_union_01():
    # from sortedcontainers.sortedset.SortedSet.union, example 2
    ss = SortedSet([1, 2, 3, 4, 5])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.union([4, 5, 6, 7]))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3, 4, 5, 6, 7])\n')


def test_doc_065_update_02():
    # from sortedcontainers.sortedset.SortedSet.update, example 3
    ss = SortedSet([1, 2, 3, 4, 5])
    _ = ss.update([4, 5, 6, 7])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), 'SortedSet([1, 2, 3, 4, 5, 6, 7])\n')


def test_doc_066_rst_02():
    # from README.rst, example 3
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedList(['a', 'b', 'c', 'd', 'e'])\n")


def test_doc_066_rst_04():
    # from README.rst, example 5
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10_000_000
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl.count('c'))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '10000000\n')


def test_doc_066_rst_05():
    # from README.rst, example 6
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10_000_000
    sl.count('c')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sl[-3:])
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "['e', 'e', 'e']\n")


def test_doc_066_rst_08():
    # from README.rst, example 9
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10_000_000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedDict({'a': 1, 'b': 2, 'c': 3})\n")


def test_doc_066_rst_09():
    # from README.rst, example 10
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10_000_000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (sd.popitem(index=-1))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "('c', 3)\n")


def test_doc_066_rst_12():
    # from README.rst, example 13
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10_000_000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd
    sd.popitem(index=-1)
    from sortedcontainers import SortedSet
    ss = SortedSet('abracadabra')
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss)
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), "SortedSet(['a', 'b', 'c', 'd', 'r'])\n")


def test_doc_066_rst_13():
    # from README.rst, example 14
    from sortedcontainers import SortedList
    sl = SortedList(['e', 'a', 'c', 'd', 'b'])
    sl
    sl *= 10_000_000
    sl.count('c')
    sl[-3:]
    from sortedcontainers import SortedDict
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    sd
    sd.popitem(index=-1)
    from sortedcontainers import SortedSet
    ss = SortedSet('abracadabra')
    ss
    _o = _Out()
    with contextlib.redirect_stdout(_o):
        _v = (ss.bisect_left('c'))
        if _v is not None:
            print(repr(_v))
    _match(''.join(_o.parts), '2\n')

