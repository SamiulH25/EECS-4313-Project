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

def test_contract_sortedkeylist_02():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update(range(22, 2659)), lambda: _ins(ref, _half, *range(22, 2659)), 'update(range(22, 2659))')
    for _v in range(22, 2661, 3):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_05():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([3]) is s, lambda: _ins(ref, _half, *[3]) is None, 's += [3]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_14():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.add(6), lambda: _ins(ref, _half, 6), 'add(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_22():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.add(7), lambda: _ins(ref, _half, 7), 'add(7)')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.discard(6), lambda: _disc(ref, 6), 'discard(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_23():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update([6]), lambda: _ins(ref, _half, *[6]), 'update([6])')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.discard(7), lambda: _disc(ref, 7), 'discard(7)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_31():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.update(range(43, 2413)), lambda: _ins(ref, _half, *range(43, 2413)), 'update(range(43, 2413))')
    for _v in range(49, 2415, 7):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_32():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.update([1]), lambda: _ins(ref, _half, *[1]), 'update([1])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_33():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(30, 2140)), lambda: _ins(ref, _half, *range(30, 2140)), 'update(range(30, 2140))')
    for _a in range(43, 2142, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 1114)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 1114)), f'irange_key({_a // 2}, {_a // 2 + 1114})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 1114)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 1114)), f'irange_key({-_a}, {-_a + 1114})')
            _same(lambda: sorted(s.irange_key(_a, _a + 1114, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 1114)), f'irange_key({_a}, {_a + 1114}, (False, False))')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.update(range(16, 1626)), lambda: _ins(ref, _half, *range(16, 1626)), 'update(range(16, 1626))')
    for _v in range(16, 1628, 1):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_36():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([0, 2]) is s, lambda: _ins(ref, _half, *[0, 2]) is None, 's += [0, 2]')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.discard(3), lambda: _disc(ref, 3), 'discard(3)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_38():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.discard(1), lambda: _disc(ref, 1), 'discard(1)')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.update(range(11, 2399)), lambda: _ins(ref, _half, *range(11, 2399)), 'update(range(11, 2399))')
    _n = len(ref)
    for _i in range(-_n, _n, 13):
        assert _half(s[_i]) == _half(sorted(ref, key=_half)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [_half(v) for v in s[_a:_b]] == [_half(v) for v in sorted(ref, key=_half)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.update(range(41, 1983)), lambda: _ins(ref, _half, *range(41, 1983)), 'update(range(41, 1983))')
    for _v in range(43, 1985, 3):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))
