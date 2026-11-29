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
    assert (6 in m) == (6 in ref), '6 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sortedkeylist_03():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(12, 1895)), lambda: _ins(ref, None, *range(12, 1895)), 'update(range(12, 1895))')
    for _v in range(12, 1897, 1):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, 85, -485), lambda: ref.index(_v, 85, -485), f'index({_v}, 85, -485)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_05():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update(range(32, 2590)), lambda: _ins(ref, _half, *range(32, 2590)), 'update(range(32, 2590))')
    for _a in range(568, 2592, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 760)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 760)), f'irange_key({_a // 2}, {_a // 2 + 760})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 760)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 760)), f'irange_key({-_a}, {-_a + 760})')
            _same(lambda: sorted(s.irange_key(_a, _a + 760, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 760)), f'irange_key({_a}, {_a + 760}, (False, False))')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_09():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.update(range(49, 2369)), lambda: _ins(ref, None, *range(49, 2369)), 'update(range(49, 2369))')
    for _a in range(970, 2371, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 502)), lambda: [v for v in ref if _a <= v <= _a + 502], f'irange({_a}, {_a + 502})')
            _same(lambda: list(s.irange(_a, _a + 502, (False, False))), lambda: [v for v in ref if _a < v < _a + 502], f'irange({_a}, {_a + 502}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 502, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 502][::-1], f'irange({_a}, {_a + 502}, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_10():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = _sorted([5, 1, 4, 1, 3], _neg)
    _same(lambda: s.__delitem__(slice(2, 6)), lambda: ref.__delitem__(slice(2, 6)), 'del s[2:6]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedlist_20():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.update(range(27, 2649)), lambda: _ins(ref, None, *range(27, 2649)), 'update(range(27, 2649))')
    for _v in range(28, 2651, 3):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_21():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.update(range(21, 2484)), lambda: _ins(ref, None, *range(21, 2484)), 'update(range(21, 2484))')
    for _v in range(21, 2486, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_23():
    s = sortedcontainers.SortedList()
    ref = []
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(3, 2)), lambda: ref[3:2], 'islice(3, 2)')
        _same(lambda: list(s.islice(3, 2, reverse=True)), lambda: ref[3:2][::-1], 'islice(3, 2, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_26():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_29():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([0]) is s, lambda: _ins(ref, _half, *[0]) is None, 's += [0]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedset_43():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s[2], lambda: sorted(ref, key=None)[2], 's[2]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(5), lambda: _bis(sorted(ref, key=None), None, 5, side), 'bisect_' + side + '(5)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_47():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: (lambda z: sorted(z, key=None))(s - {4, 7}), lambda: (lambda z: sorted(z, key=None))(ref - {4, 7}), 's - {4, 7}')
    _same(lambda: list(s - {4, 7}), lambda: sorted(ref - {4, 7}, key=None), 'order of s - {4, 7}')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_57():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: (lambda z: sorted(z))(s | {0, 3, 7}), lambda: (lambda z: sorted(z))(ref | {0, 3, 7}), 's | {0, 3, 7}')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedkeylist_58():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([0]), lambda: _ins(ref, _half, *[0]), 'update([0])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_59():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update(range(28, 2206)), lambda: _ins(ref, _half, *range(28, 2206)), 'update(range(28, 2206))')
    _n = len(ref)
    for _i in range(-_n, _n, 97):
        assert _half(s[_i]) == _half(sorted(ref, key=_half)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [_half(v) for v in s[_a:_b]] == [_half(v) for v in sorted(ref, key=_half)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.update([2, 2]), lambda: _ins(ref, _half, *[2, 2]), 'update([2, 2])')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.update([3, 4]), lambda: _ins(ref, _half, *[3, 4]), 'update([3, 4])')
    _check_seq(s, ref, _half, range(8))
