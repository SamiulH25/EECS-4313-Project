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

def test_contract_sortedkeylist_01():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(13, 2473)), lambda: _ins(ref, None, *range(13, 2473)), 'update(range(13, 2473))')
    for _v in range(13, 2475, 1):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, -596, None), lambda: ref.index(_v, -596, None), f'index({_v}, -596, None)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_02():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([4]), lambda: _ins(ref, _half, *[4]), 'update([4])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_05():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([2, 5, 5]), lambda: _ins(ref, _half, *[2, 5, 5]), 'update([2, 5, 5])')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, _half, 0), 'add(0)')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.__iadd__([1, 5, 5]) is s, lambda: _ins(ref, _half, *[1, 5, 5]) is None, 's += [1, 5, 5]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_09():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.discard(3), lambda: _disc(ref, 3), 'discard(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-4, -2)), lambda: ref.__delitem__(slice(-4, -2)), 'del s[-4:-2]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_10():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.update(range(27, 2205)), lambda: _ins(ref, None, *range(27, 2205)), 'update(range(27, 2205))')
    for _a in range(869, 2207, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 943)), lambda: [v for v in ref if _a <= v <= _a + 943], f'irange({_a}, {_a + 943})')
            _same(lambda: list(s.irange(_a, _a + 943, (False, False))), lambda: [v for v in ref if _a < v < _a + 943], f'irange({_a}, {_a + 943}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 943, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 943][::-1], f'irange({_a}, {_a + 943}, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_22():
    s = sortedcontainers.SortedList()
    ref = []
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(4, 3)), lambda: ref[4:3], 'islice(4, 3)')
        _same(lambda: list(s.islice(4, 3, reverse=True)), lambda: ref[4:3][::-1], 'islice(4, 3, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_25():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.__iadd__([4, 4, 7]) is s, lambda: _ins(ref, None, *[4, 4, 7]) is None, 's += [4, 4, 7]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_29():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.add(1), lambda: _ins(ref, _half, 1), 'add(1)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_33():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.update(range(13, 2535)), lambda: _ins(ref, None, *range(13, 2535)), 'update(range(13, 2535))')
    for _v in range(13, 2537, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_37():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = _sorted([5, 1, 4, 1, 3], _neg)
    _same(lambda: s.__delitem__(slice(-5, -4)), lambda: ref.__delitem__(slice(-5, -4)), 'del s[-5:-4]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedset_43():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([4, 5]), lambda: ref.symmetric_difference_update([4, 5]), 'symmetric_difference_update([4, 5])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_44():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s[-1], lambda: sorted(ref, key=None)[-1], 's[-1]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(5), lambda: _bis(sorted(ref, key=None), None, 5, side), 'bisect_' + side + '(5)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_56():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([1])), lambda: (lambda z: sorted(z))(ref.difference([1])), 'difference([1])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_57():
    s = sortedcontainers.SortedSet(iterable=[5, 1, 4, 1, 3])
    ref = set([5, 1, 4, 1, 3])
    if hasattr(s, 'count'):
        _same(lambda: s.count(2), lambda: 1 if 2 in ref else 0, 'count(2)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sorteddict_61():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(5), lambda: _bis(sorted(ref, key=None), None, 5, 'left'), 'bisect_left(5)')
    _check_map(m, ref, None, True, range(8))
