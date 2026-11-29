import sortedcontainers
import bisect
import functools
import itertools

class _Clock:

    def __init__(self):
        self.t = 0

    def __call__(self):
        return self.t

def _neg(x):
    return -x

def _half(x):
    return x // 2

def _far(*args):
    nums = [a for a in args if isinstance(a, (int, float)) and (not isinstance(a, bool))]
    return (nums[-1] if nums else 0) + 10
_MISS = object()

def _outcome(f):
    try:
        return ('ok', f())
    except Exception as e:
        return ('raises', type(e).__name__)

def _same(f, g, what):
    a, b = (_outcome(f), _outcome(g))
    assert a == b, f'{what}: got {a!r}, reference {b!r}'

def _same_effect(f, g, what):
    a, b = (_outcome(f), _outcome(g))
    assert a[0] == b[0] and (a[0] == 'ok' or a == b), f'{what}: got {a!r}, reference {b!r}'

def _sorted(xs, key):
    return sorted(xs, key=key)

def _ins(ref, key, *xs):
    ref.extend(xs)
    ref.sort(key=key)

def _disc(ref, x):
    if x in ref:
        ref.remove(x)

def _rem(ref, x):
    ref.remove(x)

def _bis(ref, key, x, side):
    keys = [key(v) if key else v for v in ref]
    k = key(x) if key else x
    return bisect.bisect_left(keys, k) if side == 'left' else bisect.bisect_right(keys, k)

def _check_map(m, ref, key, ordered, probe):
    assert len(m) == len(ref), f'len {len(m)} != {len(ref)}'
    ks = list(m)
    if ordered:
        assert ks == sorted(ref, key=key), f'iteration order {ks}'
    else:
        assert sorted(ks) == sorted(ref), f'iteration {ks}'
    assert sorted(m.keys()) == sorted(ref.keys()), 'keys()'
    assert sorted(m.values()) == sorted(ref.values()), 'values()'
    assert sorted(m.items()) == sorted(ref.items()), 'items()'
    for k in probe:
        assert (k in m) == (k in ref), f'{k} in m'
        assert m.get(k, '?') == ref.get(k, '?'), f'get({k})'

def _cons_map(m, probe):
    for k in probe:
        a = k in m
        r = _outcome(lambda: m[k])
        assert (r[0] == 'ok') == a, f'{k} in m is {a} but m[{k}] gives {r}'
        b = m.get(k, _MISS) is not _MISS
        assert a == b, f'{k} in m is {a} but get() says {b}'
    ks = list(m)
    assert len(ks) == len(set(ks)), f'duplicate keys {ks}'
    for k in ks:
        assert k in m, f'iterated key {k} not in m'
    assert len(m) == len(ks), f'len {len(m)} but iteration gives {ks}'
    sz, mx = (getattr(m, 'currsize', None), getattr(m, 'maxsize', None))
    if isinstance(sz, (int, float)) and isinstance(mx, (int, float)):
        assert sz <= mx, f'currsize {sz} > maxsize {mx}'

def _c_set(m, k, v, probe):
    r = _outcome(lambda: m.__setitem__(k, v))
    if r[0] == 'ok':
        assert k in m, f'{k} missing right after m[{k}] = {v}'
        assert m[k] == v, f'm[{k}] is {m[k]} right after m[{k}] = {v}'
    _cons_map(m, probe)

def _c_get(m, k, probe):
    a = k in m
    r = _outcome(lambda: m[k])
    assert (r[0] == 'ok') == a, f'{k} in m was {a} but m[{k}] gives {r}'
    _cons_map(m, probe)

def _c_del(m, k, probe):
    a = k in m
    r = _outcome(lambda: m.__delitem__(k))
    assert (r[0] == 'ok') == a, f'{k} in m was {a} but del m[{k}] gives {r}'
    assert k not in m, f'{k} still in m after del'
    _cons_map(m, probe)

def _c_pop(m, k, probe):
    before = m.get(k, _MISS)
    r = m.pop(k, 'D')
    assert r == (before if before is not _MISS else 'D'), f'pop({k}) gave {r}, get() before gave {before}'
    assert k not in m, f'{k} still in m after pop'
    _cons_map(m, probe)

def _c_popitem(m, probe):
    n = len(m)
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        k, v = r[1]
        assert k not in m, f'popped key {k} still in m'
        assert len(m) == n - 1, f'len {len(m)} after popitem from {n}'
    else:
        assert n == 0, f'popitem raised {r} with {n} items'
    _cons_map(m, probe)

def _c_setdefault(m, k, v, probe):
    before = m.get(k, _MISS)
    r = _outcome(lambda: m.setdefault(k, v))
    if r[0] == 'ok':
        assert r[1] == (before if before is not _MISS else v), f'setdefault({k}) gave {r[1]}, before {before}'
    _cons_map(m, probe)

def _c_clear(m, probe):
    m.clear()
    assert len(m) == 0 and list(m) == [], 'not empty after clear()'
    _cons_map(m, probe)

def _check_seq(s, ref, key, probe):
    if key is _half:
        assert [key(v) for v in s] == sorted((key(v) for v in ref)), f'key order {list(s)}'
        assert sorted(s) == sorted(ref), f'contents {list(s)} != {ref}'
        assert len(s) == len(ref), f'len {len(s)} != {len(ref)}'
        for x in probe:
            assert (x in s) == (x in ref), f'{x} in s'
            if hasattr(s, 'count'):
                assert s.count(x) == ref.count(x), f'count({x})'
            if hasattr(s, 'index'):
                o = _outcome(lambda: s.index(x))
                assert o[0] == ('ok' if x in ref else 'raises'), f'index({x}) gives {o}'
                if o[0] == 'ok':
                    assert s[o[1]] == x, f'index({x}) = {o[1]} but s[{o[1]}] = {s[o[1]]}'
        return
    assert list(s) == ref, f'contents {list(s)} != {ref}'
    assert len(s) == len(ref), f'len {len(s)} != {len(ref)}'
    n = len(ref)
    for i in range(-n, n):
        assert s[i] == ref[i], f's[{i}]'
    for a, b, c in ((None, None, -1), (1, -1, None), (0, n, 2), (-2, None, None), (n // 2, None, -1)):
        assert list(s[a:b:c]) == ref[a:b:c], f's[{a}:{b}:{c}]'
    assert list(reversed(s)) == ref[::-1], 'reversed'
    for x in probe:
        assert (x in s) == (x in ref), f'{x} in s'
        if hasattr(s, 'count'):
            assert s.count(x) == ref.count(x), f'count({x})'
        if hasattr(s, 'index'):
            assert _outcome(lambda: s.index(x)) == _outcome(lambda: ref.index(x)), f'index({x})'
        for side in ('left', 'right'):
            f = getattr(s, 'bisect_' + side, None)
            if f is not None:
                assert f(x) == _bis(ref, key, x, side), f'bisect_{side}({x})'

def _check_set(s, ref, key, ordered, probe):
    if ordered:
        assert list(s) == sorted(ref, key=key), f'contents {list(s)}'
    else:
        assert sorted(s) == sorted(ref), f'contents {sorted(s)}'
    assert len(s) == len(ref), f'len {len(s)} != {len(ref)}'
    for x in probe:
        assert (x in s) == (x in ref), f'{x} in s'

def _memo_info(g):
    i = g.cache_info()
    return (i.hits, i.misses, i.currsize)

def _spop(ref, i, key):
    v = sorted(ref, key=key)[i]
    ref.remove(v)
    return v

def test_contract_sorteddict_00():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_01():
    m = sortedcontainers.SortedDict()
    ref = {}
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_02():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_03():
    m = sortedcontainers.SortedDict()
    ref = {}
    assert (4 in m) == (4 in ref), '4 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sortedkeylist_04():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(8, 1616)), lambda: _ins(ref, None, *range(8, 1616)), 'update(range(8, 1616))')
    for _v in range(10, 1618, 3):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, -855, None), lambda: ref.index(_v, -855, None), f'index({_v}, -855, None)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_05():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(20, 2633)), lambda: _ins(ref, None, *range(20, 2633)), 'update(range(20, 2633))')
    for _v in range(20, 2635, 1):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, -855, None), lambda: ref.index(_v, -855, None), f'index({_v}, -855, None)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_06():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([5, 2, 3]), lambda: _ins(ref, _half, *[5, 2, 3]), 'update([5, 2, 3])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_07():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.add(3), lambda: _ins(ref, _half, 3), 'add(3)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_08():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.add(6), lambda: _ins(ref, _half, 6), 'add(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_09():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([4, 4]), lambda: _ins(ref, _half, *[4, 4]), 'update([4, 4])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_10():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.__delitem__(slice(0, 3)), lambda: ref.__delitem__(slice(0, 3)), 'del s[0:3]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_11():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.add(6), lambda: _ins(ref, _half, 6), 'add(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_12():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.discard(6), lambda: _disc(ref, 6), 'discard(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_13():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.add(5), lambda: _ins(ref, _half, 5), 'add(5)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_14():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.discard(2), lambda: _disc(ref, 2), 'discard(2)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_15():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.__iadd__([7, 0]) is s, lambda: _ins(ref, _half, *[7, 0]) is None, 's += [7, 0]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_16():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update([1, 1, 0]), lambda: _ins(ref, _half, *[1, 1, 0]), 'update([1, 1, 0])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_17():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(18, 2510)), lambda: _ins(ref, _half, *range(18, 2510)), 'update(range(18, 2510))')
    for _a in range(198, 2512, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 112)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 112)), f'irange_key({_a // 2}, {_a // 2 + 112})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 112)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 112)), f'irange_key({-_a}, {-_a + 112})')
            _same(lambda: sorted(s.irange_key(_a, _a + 112, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 112)), f'irange_key({_a}, {_a + 112}, (False, False))')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_18():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.__iadd__([1]) is s, lambda: _ins(ref, _half, *[1]) is None, 's += [1]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_19():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(25, 2621)), lambda: _ins(ref, _half, *range(25, 2621)), 'update(range(25, 2621))')
    for _v in range(27, 2623, 7):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_20():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.__iadd__([6, 5]) is s, lambda: _ins(ref, None, *[6, 5]) is None, 's += [6, 5]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_21():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_22():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_23():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.update(range(0, 2214)), lambda: _ins(ref, None, *range(0, 2214)), 'update(range(0, 2214))')
    for _v in range(0, 2216, 1):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, None, None), lambda: ref.index(_v, None, None), f'index({_v}, None, None)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_24():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.__delitem__(slice(-4, -4)), lambda: ref.__delitem__(slice(-4, -4)), 'del s[-4:-4]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_25():
    s = sortedcontainers.SortedList()
    ref = []
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_26():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s == [0, 3, 6], lambda: ref == [0, 3, 6], 's == [0, 3, 6]')
    _same(lambda: s != [0, 3, 6], lambda: ref != [0, 3, 6], 's != [0, 3, 6]')
    _same(lambda: s < [0, 3, 6], lambda: ref < [0, 3, 6], 's < [0, 3, 6]')
    _same(lambda: s <= [0, 3, 6], lambda: ref <= [0, 3, 6], 's <= [0, 3, 6]')
    _same(lambda: s > [0, 3, 6], lambda: ref > [0, 3, 6], 's > [0, 3, 6]')
    _same(lambda: s >= [0, 3, 6], lambda: ref >= [0, 3, 6], 's >= [0, 3, 6]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_27():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.__delitem__(slice(5, 3)), lambda: ref.__delitem__(slice(5, 3)), 'del s[5:3]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_28():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_29():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.add(5), lambda: _ins(ref, _half, 5), 'add(5)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_30():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([1]) is s, lambda: _ins(ref, _half, *[1]) is None, 's += [1]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_31():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.add(6), lambda: _ins(ref, _half, 6), 'add(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_32():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([3]) is s, lambda: _ins(ref, _half, *[3]) is None, 's += [3]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_33():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.update([4, 4, 7]), lambda: _ins(ref, _half, *[4, 4, 7]), 'update([4, 4, 7])')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, _half, 6), 'add(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_34():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([7, 1]) is s, lambda: _ins(ref, _half, *[7, 1]) is None, 's += [7, 1]')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.discard(1), lambda: _disc(ref, 1), 'discard(1)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_35():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.update(range(23, 2604)), lambda: _ins(ref, None, *range(23, 2604)), 'update(range(23, 2604))')
    for _v in range(23, 2606, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_36():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.discard(3), lambda: _disc(ref, 3), 'discard(3)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_37():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.__delitem__(slice(5, -1)), lambda: ref.__delitem__(slice(5, -1)), 'del s[5:-1]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_38():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    if hasattr(s, 'index'):
        _same(lambda: s.index(7, -1, -3), lambda: ref.index(7, -1, -3), 'index(7, -1, -3)')
        _same(lambda: s.index(7, -1), lambda: ref.index(7, -1), 'index(7, -1)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_39():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.pop(-4), lambda: ref.pop(-4), 'pop(-4)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_40():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_41():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = _sorted([5, 1, 4, 1, 3], _neg)
    _same(lambda: s.__delitem__(slice(-5, 1)), lambda: ref.__delitem__(slice(-5, 1)), 'del s[-5:1]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedlist_42():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(18, 1926)), lambda: _ins(ref, _half, *range(18, 1926)), 'update(range(18, 1926))')
    for _a in range(640, 1928, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 1001)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 1001)), f'irange_key({_a // 2}, {_a // 2 + 1001})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 1001)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 1001)), f'irange_key({-_a}, {-_a + 1001})')
            _same(lambda: sorted(s.irange_key(_a, _a + 1001, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 1001)), f'irange_key({_a}, {_a + 1001}, (False, False))')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_43():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.discard(4), lambda: _disc(ref, 4), 'discard(4)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedset_44():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: (lambda z: sorted(z, key=None))(s | {3}), lambda: (lambda z: sorted(z, key=None))(ref | {3}), 's | {3}')
    _same(lambda: list(s | {3}), lambda: sorted(ref | {3}, key=None), 'order of s | {3}')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_45():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ {3, 5}), lambda: (lambda z: sorted(z, key=None))(ref ^ {3, 5}), 's ^ {3, 5}')
    _same(lambda: list(s ^ {3, 5}), lambda: sorted(ref ^ {3, 5}, key=None), 'order of s ^ {3, 5}')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_46():
    s = sortedcontainers.SortedSet()
    ref = set()
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_47():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_48():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(7), lambda: 1 if 7 in ref else 0, 'count(7)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_49():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([0, 6])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([0, 6])), 'symmetric_difference([0, 6])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_50():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([2, 4])), lambda: (lambda z: sorted(z, key=None))(ref.difference([2, 4])), 'difference([2, 4])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_51():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([1, 2])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([1, 2])), 'intersection([1, 2])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_52():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s == {1, 6}, lambda: ref == {1, 6}, 's == {1, 6}')
    _same(lambda: s != {1, 6}, lambda: ref != {1, 6}, 's != {1, 6}')
    _same(lambda: s < {1, 6}, lambda: ref < {1, 6}, 's < {1, 6}')
    _same(lambda: s <= {1, 6}, lambda: ref <= {1, 6}, 's <= {1, 6}')
    _same(lambda: s > {1, 6}, lambda: ref > {1, 6}, 's > {1, 6}')
    _same(lambda: s >= {1, 6}, lambda: ref >= {1, 6}, 's >= {1, 6}')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_53():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: s == {0}, lambda: ref == {0}, 's == {0}')
    _same(lambda: s != {0}, lambda: ref != {0}, 's != {0}')
    _same(lambda: s < {0}, lambda: ref < {0}, 's < {0}')
    _same(lambda: s <= {0}, lambda: ref <= {0}, 's <= {0}')
    _same(lambda: s > {0}, lambda: ref > {0}, 's > {0}')
    _same(lambda: s >= {0}, lambda: ref >= {0}, 's >= {0}')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_54():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([]), lambda: ref.issuperset([]), 'issuperset([])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_55():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_56():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([3, 6])), lambda: (lambda z: sorted(z))(ref.difference([3, 6])), 'difference([3, 6])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_57():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: (lambda z: sorted(z))(s | {5}), lambda: (lambda z: sorted(z))(ref | {5}), 's | {5}')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_58():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z))(s.union([6])), lambda: (lambda z: sorted(z))(ref.union([6])), 'union([6])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_59():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([1]), lambda: ref.issubset([1]), 'issubset([1])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_60():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: s.discard(6), lambda: ref.discard(6), 'discard(6)')
    _check_set(s, ref, None, False, range(8))
