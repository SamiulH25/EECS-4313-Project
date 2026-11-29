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

def test_contract_sorteddict_01():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 40), (3, 6)]), lambda: ref.update([(0, 40), (3, 6)]), 'update(list)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4, None), lambda: ref.pop(4, None), 'pop(4, None)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 25), lambda: ref.__setitem__(4, 25), 'm[4] = 25')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 45), lambda: ref.__setitem__(0, 45), 'm[0] = 45')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 28), lambda: ref.__setitem__(3, 28), 'm[3] = 28')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(6, 10), lambda: ref.setdefault(6, 10), 'setdefault(6, 10)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {4, 7}) == set(ref.keys() & {4, 7}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({4: 39}), lambda: ref.update({4: 39}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 89), lambda: ref.__setitem__(1, 89), 'm[1] = 89')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    assert (0 in m) == (0 in ref), '0 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    _check_map(m, ref, None, True, range(8))
    assert (4 in m) == (4 in ref), '4 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(1), lambda: ref.get(1), 'get(1)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 64), lambda: ref.setdefault(2, 64), 'setdefault(2, 64)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6, None), lambda: ref.pop(6, None), 'pop(6, None)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({4: 22, 3: 11}), lambda: ref.update({4: 22, 3: 11}), 'update')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 64), (0, 56)]), lambda: ref.update([(5, 64), (0, 56)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7), lambda: ref.pop(7), 'pop(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 26), lambda: ref.__setitem__(3, 26), 'm[3] = 26')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 2), lambda: ref.__setitem__(4, 2), 'm[4] = 2')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 93), lambda: ref.__setitem__(1, 93), 'm[1] = 93')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 47}), lambda: ref.update({6: 47}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6), lambda: ref.pop(6), 'pop(6)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 0), lambda: ref.__setitem__(1, 0), 'm[1] = 0')
    _check_map(m, ref, None, True, range(8))
    assert (4 in m) == (4 in ref), '4 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(0), lambda: ref.__delitem__(0), 'del m[0]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 62), (3, 61)]), lambda: ref.update([(0, 62), (3, 61)]), 'update(list)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 99), lambda: ref.__setitem__(3, 99), 'm[3] = 99')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 27), (0, 77), (3, 19)]), lambda: ref.update([(0, 27), (0, 77), (3, 19)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {5, 0}) == set(ref.keys() & {5, 0}), 'keys() &'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(5), lambda: _bis(sorted(ref, key=None), None, 5, 'left'), 'bisect_left(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 98), lambda: ref.__setitem__(2, 98), 'm[2] = 98')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0, None), lambda: ref.pop(0, None), 'pop(0, None)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sortedset_18():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.discard(2), lambda: ref.discard(2), 'discard(2)')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s |= {5}
    ref |= {5}
    assert s is s_before, 's |= {5} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(7), lambda: ref.add(7), 'add(7)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= set()
    ref ^= set()
    assert s is s_before, 's ^= set() rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([3, 4]), lambda: ref.issubset([3, 4]), 'issubset([3, 4])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - set()), lambda: (lambda z: sorted(z, key=None))(ref - set()), 's - set()')
    _same(lambda: list(s - set()), lambda: sorted(ref - set(), key=None), 'order of s - set()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([0, 5, 6])), lambda: (lambda z: sorted(z, key=None))(ref.union([0, 5, 6])), 'union([0, 5, 6])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(2), lambda: ref.add(2), 'add(2)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.isdisjoint([3]), lambda: ref.isdisjoint([3]), 'isdisjoint')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(0), lambda: 1 if 0 in ref else 0, 'count(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([]), lambda: ref.symmetric_difference_update([]), 'symmetric_difference_update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([1, 6]), lambda: ref.intersection_update([1, 6]), 'intersection_update([1, 6])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([6])), lambda: (lambda z: sorted(z, key=None))(ref.union([6])), 'union([6])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(7), lambda: ref.add(7), 'add(7)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([0, 4, 6]), lambda: ref.issubset([0, 4, 6]), 'issubset([0, 4, 6])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([7]), lambda: ref.intersection_update([7]), 'intersection_update([7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([0]), lambda: ref.symmetric_difference_update([0]), 'symmetric_difference_update([0])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(-2), lambda: _spop(ref, -2, None), 'pop(-2)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.isdisjoint([]), lambda: ref.isdisjoint([]), 'isdisjoint')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.isdisjoint([3, 5]), lambda: ref.isdisjoint([3, 5]), 'isdisjoint')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s[-1], lambda: sorted(ref, key=None)[-1], 's[-1]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(2), lambda: _bis(sorted(ref, key=None), None, 2, side), 'bisect_' + side + '(2)')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s -= set()
    ref -= set()
    assert s is s_before, 's -= set() rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s == {1, 3, 6}, lambda: ref == {1, 3, 6}, 's == {1, 3, 6}')
    _same(lambda: s != {1, 3, 6}, lambda: ref != {1, 3, 6}, 's != {1, 3, 6}')
    _same(lambda: s < {1, 3, 6}, lambda: ref < {1, 3, 6}, 's < {1, 3, 6}')
    _same(lambda: s <= {1, 3, 6}, lambda: ref <= {1, 3, 6}, 's <= {1, 3, 6}')
    _same(lambda: s > {1, 3, 6}, lambda: ref > {1, 3, 6}, 's > {1, 3, 6}')
    _same(lambda: s >= {1, 3, 6}, lambda: ref >= {1, 3, 6}, 's >= {1, 3, 6}')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([3]), lambda: ref.difference_update([3]), 'difference_update([3])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.discard(0), lambda: ref.discard(0), 'discard(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([]), lambda: ref.difference_update([]), 'difference_update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([0]), lambda: ref.issuperset([0]), 'issuperset([0])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {0, 7}
    ref -= {0, 7}
    assert s is s_before, 's -= {0, 7} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s | {6}), lambda: (lambda z: sorted(z, key=None))(ref | {6}), 's | {6}')
    _same(lambda: list(s | {6}), lambda: sorted(ref | {6}, key=None), 'order of s | {6}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ set()), lambda: (lambda z: sorted(z, key=None))(ref ^ set()), 's ^ set()')
    _same(lambda: list(s ^ set()), lambda: sorted(ref ^ set(), key=None), 'order of s ^ set()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(3), lambda: ref.add(3), 'add(3)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(1), lambda: _spop(ref, 1, None), 'pop(1)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([])), lambda: (lambda z: sorted(z, key=None))(ref.difference([])), 'difference([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([3, 4, 6])), lambda: (lambda z: sorted(z, key=None))(ref.difference([3, 4, 6])), 'difference([3, 4, 6])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(3), lambda: ref.add(3), 'add(3)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s & set()), lambda: (lambda z: sorted(z, key=None))(ref & set()), 's & set()')
    _same(lambda: list(s & set()), lambda: sorted(ref & set(), key=None), 'order of s & set()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.remove(1), lambda: ref.remove(1), 'remove(1)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(1), lambda: _spop(ref, 1, None), 'pop(1)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s |= {3, 4, 6}
    ref |= {3, 4, 6}
    assert s is s_before, 's |= {3, 4, 6} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([]), lambda: ref.intersection_update([]), 'intersection_update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([2, 4, 6]), lambda: ref.symmetric_difference_update([2, 4, 6]), 'symmetric_difference_update([2, 4, 6])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s | {2, 3}), lambda: (lambda z: sorted(z, key=None))(ref | {2, 3}), 's | {2, 3}')
    _same(lambda: list(s | {2, 3}), lambda: sorted(ref | {2, 3}, key=None), 'order of s | {2, 3}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s & {2, 4}), lambda: (lambda z: sorted(z, key=None))(ref & {2, 4}), 's & {2, 4}')
    _same(lambda: list(s & {2, 4}), lambda: sorted(ref & {2, 4}, key=None), 'order of s & {2, 4}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(-2), lambda: _spop(ref, -2, None), 'pop(-2)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - set()), lambda: (lambda z: sorted(z, key=None))(ref - set()), 's - set()')
    _same(lambda: list(s - set()), lambda: sorted(ref - set(), key=None), 'order of s - set()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {0, 4, 5}), lambda: (lambda z: sorted(z, key=None))(ref - {0, 4, 5}), 's - {0, 4, 5}')
    _same(lambda: list(s - {0, 4, 5}), lambda: sorted(ref - {0, 4, 5}, key=None), 'order of s - {0, 4, 5}')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([7])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([7])), 'intersection([7])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_19():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(0), lambda: 1 if 0 in ref else 0, 'count(0)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s == set(), lambda: ref == set(), 's == set()')
    _same(lambda: s != set(), lambda: ref != set(), 's != set()')
    _same(lambda: s < set(), lambda: ref < set(), 's < set()')
    _same(lambda: s <= set(), lambda: ref <= set(), 's <= set()')
    _same(lambda: s > set(), lambda: ref > set(), 's > set()')
    _same(lambda: s >= set(), lambda: ref >= set(), 's >= set()')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s == {0, 5}, lambda: ref == {0, 5}, 's == {0, 5}')
    _same(lambda: s != {0, 5}, lambda: ref != {0, 5}, 's != {0, 5}')
    _same(lambda: s < {0, 5}, lambda: ref < {0, 5}, 's < {0, 5}')
    _same(lambda: s <= {0, 5}, lambda: ref <= {0, 5}, 's <= {0, 5}')
    _same(lambda: s > {0, 5}, lambda: ref > {0, 5}, 's > {0, 5}')
    _same(lambda: s >= {0, 5}, lambda: ref >= {0, 5}, 's >= {0, 5}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(-2), lambda: _spop(ref, -2, None), 'pop(-2)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([0, 5]), lambda: ref.issubset([0, 5]), 'issubset([0, 5])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([4, 6]), lambda: ref.update([4, 6]), 'update([4, 6])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([])), lambda: (lambda z: sorted(z, key=None))(ref.union([])), 'union([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([])), lambda: (lambda z: sorted(z, key=None))(ref.difference([])), 'difference([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(6), lambda: 1 if 6 in ref else 0, 'count(6)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s & set()), lambda: (lambda z: sorted(z, key=None))(ref & set()), 's & set()')
    _same(lambda: list(s & set()), lambda: sorted(ref & set(), key=None), 'order of s & set()')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {0, 2, 6}
    ref -= {0, 2, 6}
    assert s is s_before, 's -= {0, 2, 6} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.remove(0), lambda: ref.remove(0), 'remove(0)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.discard(3), lambda: ref.discard(3), 'discard(3)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([0, 3]), lambda: ref.difference_update([0, 3]), 'difference_update([0, 3])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([0])), lambda: (lambda z: sorted(z, key=None))(ref.difference([0])), 'difference([0])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {0, 2, 5}
    ref &= {0, 2, 5}
    assert s is s_before, 's &= {0, 2, 5} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([4])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([4])), 'intersection([4])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s | set()), lambda: (lambda z: sorted(z, key=None))(ref | set()), 's | set()')
    _same(lambda: list(s | set()), lambda: sorted(ref | set(), key=None), 'order of s | set()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([2]), lambda: ref.difference_update([2]), 'difference_update([2])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([]), lambda: ref.issuperset([]), 'issuperset([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([7]), lambda: ref.intersection_update([7]), 'intersection_update([7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([1, 2, 4])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([1, 2, 4])), 'symmetric_difference([1, 2, 4])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s & {3}), lambda: (lambda z: sorted(z, key=None))(ref & {3}), 's & {3}')
    _same(lambda: list(s & {3}), lambda: sorted(ref & {3}, key=None), 'order of s & {3}')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {4, 6, 7}
    ref -= {4, 6, 7}
    assert s is s_before, 's -= {4, 6, 7} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s | {5, 7}), lambda: (lambda z: sorted(z, key=None))(ref | {5, 7}), 's | {5, 7}')
    _same(lambda: list(s | {5, 7}), lambda: sorted(ref | {5, 7}, key=None), 'order of s | {5, 7}')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([5, 7])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([5, 7])), 'symmetric_difference([5, 7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([1, 3, 7])), lambda: (lambda z: sorted(z, key=None))(ref.difference([1, 3, 7])), 'difference([1, 3, 7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(3), lambda: ref.add(3), 'add(3)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([]), lambda: ref.intersection_update([]), 'intersection_update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([3, 7])), lambda: (lambda z: sorted(z, key=None))(ref.difference([3, 7])), 'difference([3, 7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(0), lambda: 1 if 0 in ref else 0, 'count(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([3, 4, 7]), lambda: ref.symmetric_difference_update([3, 4, 7]), 'symmetric_difference_update([3, 4, 7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([7])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([7])), 'intersection([7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {4, 6}
    ref &= {4, 6}
    assert s is s_before, 's &= {4, 6} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(0), lambda: _spop(ref, 0, None), 'pop(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([])), lambda: (lambda z: sorted(z, key=None))(ref.union([])), 'union([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([7])), lambda: (lambda z: sorted(z, key=None))(ref.difference([7])), 'difference([7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([3, 5])), lambda: (lambda z: sorted(z, key=None))(ref.difference([3, 5])), 'difference([3, 5])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([0, 2, 3]), lambda: ref.update([0, 2, 3]), 'update([0, 2, 3])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([0, 4, 7])), lambda: (lambda z: sorted(z, key=None))(ref.difference([0, 4, 7])), 'difference([0, 4, 7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s[1], lambda: sorted(ref, key=None)[1], 's[1]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(7), lambda: _bis(sorted(ref, key=None), None, 7, side), 'bisect_' + side + '(7)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(1), lambda: _spop(ref, 1, None), 'pop(1)')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {2, 6}
    ref &= {2, 6}
    assert s is s_before, 's &= {2, 6} rebinds s'
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_20():
    s = sortedcontainers.SortedSet(key=_neg)
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s ^ {5}), lambda: (lambda z: sorted(z, key=_neg))(ref ^ {5}), 's ^ {5}')
    _same(lambda: list(s ^ {5}), lambda: sorted(ref ^ {5}, key=_neg), 'order of s ^ {5}')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.discard(7), lambda: ref.discard(7), 'discard(7)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(2), lambda: ref.add(2), 'add(2)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(7), lambda: ref.add(7), 'add(7)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([3, 7]), lambda: ref.symmetric_difference_update([3, 7]), 'symmetric_difference_update([3, 7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([2])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([2])), 'union([2])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([6]), lambda: ref.issubset([6]), 'issubset([6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {0, 2}), lambda: (lambda z: sorted(z, key=_neg))(ref & {0, 2}), 's & {0, 2}')
    _same(lambda: list(s & {0, 2}), lambda: sorted(ref & {0, 2}, key=_neg), 'order of s & {0, 2}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(3), lambda: ref.remove(3), 'remove(3)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([2, 3, 6])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([2, 3, 6])), 'union([2, 3, 6])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= {6}
    ref ^= {6}
    assert s is s_before, 's ^= {6} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= set()
    ref &= set()
    assert s is s_before, 's &= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {0, 7}), lambda: (lambda z: sorted(z, key=_neg))(ref | {0, 7}), 's | {0, 7}')
    _same(lambda: list(s | {0, 7}), lambda: sorted(ref | {0, 7}, key=_neg), 'order of s | {0, 7}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s[-2], lambda: sorted(ref, key=_neg)[-2], 's[-2]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(7), lambda: sorted(ref, key=_neg).index(7), 'index(7)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(7), lambda: _bis(sorted(ref, key=_neg), _neg, 7, side), 'bisect_' + side + '(7)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([1, 3, 7]), lambda: ref.issubset([1, 3, 7]), 'issubset([1, 3, 7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([]), lambda: ref.symmetric_difference_update([]), 'symmetric_difference_update([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([0, 4, 6]), lambda: ref.intersection_update([0, 4, 6]), 'intersection_update([0, 4, 6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s[-1], lambda: sorted(ref, key=_neg)[-1], 's[-1]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(5), lambda: sorted(ref, key=_neg).index(5), 'index(5)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(5), lambda: _bis(sorted(ref, key=_neg), _neg, 5, side), 'bisect_' + side + '(5)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([]), lambda: ref.update([]), 'update([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([0, 1, 7]), lambda: ref.update([0, 1, 7]), 'update([0, 1, 7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.symmetric_difference([0, 1])), lambda: (lambda z: sorted(z, key=_neg))(ref.symmetric_difference([0, 1])), 'symmetric_difference([0, 1])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([5])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([5])), 'union([5])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([]), lambda: ref.update([]), 'update([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([]), lambda: ref.update([]), 'update([])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= set()
    ref &= set()
    assert s is s_before, 's &= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([1, 5, 7])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([1, 5, 7])), 'intersection([1, 5, 7])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.isdisjoint([3]), lambda: ref.isdisjoint([3]), 'isdisjoint')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & set()), lambda: (lambda z: sorted(z, key=_neg))(ref & set()), 's & set()')
    _same(lambda: list(s & set()), lambda: sorted(ref & set(), key=_neg), 'order of s & set()')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {2, 3, 7}
    ref &= {2, 3, 7}
    assert s is s_before, 's &= {2, 3, 7} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s ^ set()), lambda: (lambda z: sorted(z, key=_neg))(ref ^ set()), 's ^ set()')
    _same(lambda: list(s ^ set()), lambda: sorted(ref ^ set(), key=_neg), 'order of s ^ set()')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([2, 4, 6])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([2, 4, 6])), 'intersection([2, 4, 6])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= {1, 2, 5}
    ref |= {1, 2, 5}
    assert s is s_before, 's |= {1, 2, 5} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s - {1, 2, 7}), lambda: (lambda z: sorted(z, key=_neg))(ref - {1, 2, 7}), 's - {1, 2, 7}')
    _same(lambda: list(s - {1, 2, 7}), lambda: sorted(ref - {1, 2, 7}, key=_neg), 'order of s - {1, 2, 7}')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([0, 2, 3]), lambda: ref.issuperset([0, 2, 3]), 'issuperset([0, 2, 3])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))

def test_contract_sortedset_21():
    s = sortedcontainers.SortedSet(key=_neg)
    ref = set()
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([3]), lambda: ref.difference_update([3]), 'difference_update([3])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([])), 'union([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([2, 6, 7]), lambda: ref.issubset([2, 6, 7]), 'issubset([2, 6, 7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([5])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([5])), 'intersection([5])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {2, 3}
    ref -= {2, 3}
    assert s is s_before, 's -= {2, 3} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([7]), lambda: ref.symmetric_difference_update([7]), 'symmetric_difference_update([7])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {7}
    ref -= {7}
    assert s is s_before, 's -= {7} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([5, 7]), lambda: ref.difference_update([5, 7]), 'difference_update([5, 7])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.symmetric_difference([])), lambda: (lambda z: sorted(z, key=_neg))(ref.symmetric_difference([])), 'symmetric_difference([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([3, 6]), lambda: ref.intersection_update([3, 6]), 'intersection_update([3, 6])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([0, 2, 4])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([0, 2, 4])), 'intersection([0, 2, 4])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([]), lambda: ref.difference_update([]), 'difference_update([])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {0, 4, 5}), lambda: (lambda z: sorted(z, key=_neg))(ref | {0, 4, 5}), 's | {0, 4, 5}')
    _same(lambda: list(s | {0, 4, 5}), lambda: sorted(ref | {0, 4, 5}, key=_neg), 'order of s | {0, 4, 5}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s - {2, 4}), lambda: (lambda z: sorted(z, key=_neg))(ref - {2, 4}), 's - {2, 4}')
    _same(lambda: list(s - {2, 4}), lambda: sorted(ref - {2, 4}, key=_neg), 'order of s - {2, 4}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {0, 3, 6}), lambda: (lambda z: sorted(z, key=_neg))(ref & {0, 3, 6}), 's & {0, 3, 6}')
    _same(lambda: list(s & {0, 3, 6}), lambda: sorted(ref & {0, 3, 6}, key=_neg), 'order of s & {0, 3, 6}')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([1, 7])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([1, 7])), 'intersection([1, 7])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s ^ {1}), lambda: (lambda z: sorted(z, key=_neg))(ref ^ {1}), 's ^ {1}')
    _same(lambda: list(s ^ {1}), lambda: sorted(ref ^ {1}, key=_neg), 'order of s ^ {1}')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([])), 'intersection([])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.discard(0), lambda: ref.discard(0), 'discard(0)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s[0], lambda: sorted(ref, key=_neg)[0], 's[0]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(3), lambda: sorted(ref, key=_neg).index(3), 'index(3)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(3), lambda: _bis(sorted(ref, key=_neg), _neg, 3, side), 'bisect_' + side + '(3)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s -= set()
    ref -= set()
    assert s is s_before, 's -= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.discard(0), lambda: ref.discard(0), 'discard(0)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(-1), lambda: _spop(ref, -1, _neg), 'pop(-1)')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.symmetric_difference([])), lambda: (lambda z: sorted(z, key=_neg))(ref.symmetric_difference([])), 'symmetric_difference([])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= {1}
    ref ^= {1}
    assert s is s_before, 's ^= {1} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {1, 6}), lambda: (lambda z: sorted(z, key=_neg))(ref & {1, 6}), 's & {1, 6}')
    _same(lambda: list(s & {1, 6}), lambda: sorted(ref & {1, 6}, key=_neg), 'order of s & {1, 6}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(4), lambda: ref.remove(4), 'remove(4)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([7]), lambda: ref.update([7]), 'update([7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s ^ {0}), lambda: (lambda z: sorted(z, key=_neg))(ref ^ {0}), 's ^ {0}')
    _same(lambda: list(s ^ {0}), lambda: sorted(ref ^ {0}, key=_neg), 'order of s ^ {0}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.discard(1), lambda: ref.discard(1), 'discard(1)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([7]), lambda: ref.update([7]), 'update([7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([2, 3]), lambda: ref.intersection_update([2, 3]), 'intersection_update([2, 3])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(6), lambda: ref.remove(6), 'remove(6)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([2, 5, 7]), lambda: ref.issubset([2, 5, 7]), 'issubset([2, 5, 7])')
    _check_set(s, ref, _neg, True, range(8))

def test_contract_sortedset_22():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([2, 3, 4]), lambda: ref.difference_update([2, 3, 4]), 'difference_update([2, 3, 4])')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s -= {2, 6}
    ref -= {2, 6}
    assert s is s_before, 's -= {2, 6} rebinds s'
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s & {0}), lambda: (lambda z: sorted(z))(ref & {0}), 's & {0}')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(7), lambda: 1 if 7 in ref else 0, 'count(7)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(2), lambda: ref.add(2), 'add(2)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.discard(1), lambda: ref.discard(1), 'discard(1)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.isdisjoint([1, 5]), lambda: ref.isdisjoint([1, 5]), 'isdisjoint')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([3])), lambda: (lambda z: sorted(z))(ref.difference([3])), 'difference([3])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.discard(1), lambda: ref.discard(1), 'discard(1)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(5), lambda: ref.add(5), 'add(5)')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([2, 3]), lambda: ref.issubset([2, 3]), 'issubset([2, 3])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s | set()), lambda: (lambda z: sorted(z))(ref | set()), 's | set()')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z))(s.intersection([0, 5])), lambda: (lambda z: sorted(z))(ref.intersection([0, 5])), 'intersection([0, 5])')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s ^= {5}
    ref ^= {5}
    assert s is s_before, 's ^= {5} rebinds s'
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([2]), lambda: ref.symmetric_difference_update([2]), 'symmetric_difference_update([2])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([]), lambda: ref.issubset([]), 'issubset([])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(5), lambda: 1 if 5 in ref else 0, 'count(5)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(5), lambda: ref.add(5), 'add(5)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s ^ {3, 5, 6}), lambda: (lambda z: sorted(z))(ref ^ {3, 5, 6}), 's ^ {3, 5, 6}')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s ^ {1, 3}), lambda: (lambda z: sorted(z))(ref ^ {1, 3}), 's ^ {1, 3}')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s & set()), lambda: (lambda z: sorted(z))(ref & set()), 's & set()')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s &= {1, 2}
    ref &= {1, 2}
    assert s is s_before, 's &= {1, 2} rebinds s'
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.discard(5), lambda: ref.discard(5), 'discard(5)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s & {0, 4, 5}), lambda: (lambda z: sorted(z))(ref & {0, 4, 5}), 's & {0, 4, 5}')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([4])), lambda: (lambda z: sorted(z))(ref.difference([4])), 'difference([4])')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s ^= set()
    ref ^= set()
    assert s is s_before, 's ^= set() rebinds s'
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.isdisjoint([0, 4]), lambda: ref.isdisjoint([0, 4]), 'isdisjoint')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s ^= {6}
    ref ^= {6}
    assert s is s_before, 's ^= {6} rebinds s'
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([1, 4, 6]), lambda: ref.symmetric_difference_update([1, 4, 6]), 'symmetric_difference_update([1, 4, 6])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([2, 6]), lambda: ref.difference_update([2, 6]), 'difference_update([2, 6])')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s ^= {1, 2, 5}
    ref ^= {1, 2, 5}
    assert s is s_before, 's ^= {1, 2, 5} rebinds s'
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s &= {4}
    ref &= {4}
    assert s is s_before, 's &= {4} rebinds s'
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s | set()), lambda: (lambda z: sorted(z))(ref | set()), 's | set()')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_23():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([4]), lambda: ref.issubset([4]), 'issubset([4])')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s &= set()
    ref &= set()
    assert s is s_before, 's &= set() rebinds s'
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([3, 7])), lambda: (lambda z: sorted(z))(ref.difference([3, 7])), 'difference([3, 7])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.remove(7), lambda: ref.remove(7), 'remove(7)')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([2, 5, 6]), lambda: ref.symmetric_difference_update([2, 5, 6]), 'symmetric_difference_update([2, 5, 6])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.remove(6), lambda: ref.remove(6), 'remove(6)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s | {0, 4, 5}), lambda: (lambda z: sorted(z))(ref | {0, 4, 5}), 's | {0, 4, 5}')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, False, range(8))
    s_before, ref_before = (s, ref)
    s |= {4}
    ref |= {4}
    assert s is s_before, 's |= {4} rebinds s'
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([]), lambda: ref.difference_update([]), 'difference_update([])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z))(s.symmetric_difference([2, 3, 4])), lambda: (lambda z: sorted(z))(ref.symmetric_difference([2, 3, 4])), 'symmetric_difference([2, 3, 4])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z))(s.symmetric_difference([0, 1])), lambda: (lambda z: sorted(z))(ref.symmetric_difference([0, 1])), 'symmetric_difference([0, 1])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(7), lambda: ref.add(7), 'add(7)')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([1]), lambda: ref.issubset([1]), 'issubset([1])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s & {2}), lambda: (lambda z: sorted(z))(ref & {2}), 's & {2}')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.isdisjoint([5]), lambda: ref.isdisjoint([5]), 'isdisjoint')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s & {3, 6, 7}), lambda: (lambda z: sorted(z))(ref & {3, 6, 7}), 's & {3, 6, 7}')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([7]), lambda: ref.update([7]), 'update([7])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z))(s.intersection([2, 6])), lambda: (lambda z: sorted(z))(ref.intersection([2, 6])), 'intersection([2, 6])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(2), lambda: ref.add(2), 'add(2)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([3])), lambda: (lambda z: sorted(z))(ref.difference([3])), 'difference([3])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([]), lambda: ref.difference_update([]), 'difference_update([])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([1, 6]), lambda: ref.symmetric_difference_update([1, 6]), 'symmetric_difference_update([1, 6])')
    _check_set(s, ref, None, False, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z))(s.intersection([7])), lambda: (lambda z: sorted(z))(ref.intersection([7])), 'intersection([7])')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s - {7}), lambda: (lambda z: sorted(z))(ref - {7}), 's - {7}')
    _check_set(s, ref, None, False, range(8))
    _same(lambda: (lambda z: sorted(z))(s & set()), lambda: (lambda z: sorted(z))(ref & set()), 's & set()')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_24():
    s = sortedcontainers.SortedSet(iterable=[5, 1, 4, 1, 3])
    ref = set([5, 1, 4, 1, 3])
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([])), 'symmetric_difference([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ {0, 3}), lambda: (lambda z: sorted(z, key=None))(ref ^ {0, 3}), 's ^ {0, 3}')
    _same(lambda: list(s ^ {0, 3}), lambda: sorted(ref ^ {0, 3}, key=None), 'order of s ^ {0, 3}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([3, 6])), lambda: (lambda z: sorted(z, key=None))(ref.union([3, 6])), 'union([3, 6])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([]), lambda: ref.symmetric_difference_update([]), 'symmetric_difference_update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([1, 3]), lambda: ref.issubset([1, 3]), 'issubset([1, 3])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.discard(3), lambda: ref.discard(3), 'discard(3)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {1, 3}), lambda: (lambda z: sorted(z, key=None))(ref - {1, 3}), 's - {1, 3}')
    _same(lambda: list(s - {1, 3}), lambda: sorted(ref - {1, 3}, key=None), 'order of s - {1, 3}')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([]), lambda: ref.update([]), 'update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(1), lambda: 1 if 1 in ref else 0, 'count(1)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s | {1, 4}), lambda: (lambda z: sorted(z, key=None))(ref | {1, 4}), 's | {1, 4}')
    _same(lambda: list(s | {1, 4}), lambda: sorted(ref | {1, 4}, key=None), 'order of s | {1, 4}')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([0, 3, 6]), lambda: ref.intersection_update([0, 3, 6]), 'intersection_update([0, 3, 6])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([7]), lambda: ref.issuperset([7]), 'issuperset([7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([])), lambda: (lambda z: sorted(z, key=None))(ref.union([])), 'union([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(7), lambda: ref.add(7), 'add(7)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([]), lambda: ref.update([]), 'update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([7])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([7])), 'symmetric_difference([7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([1, 3, 7])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([1, 3, 7])), 'intersection([1, 3, 7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([2, 4, 6])), lambda: (lambda z: sorted(z, key=None))(ref.difference([2, 4, 6])), 'difference([2, 4, 6])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= {2, 4, 7}
    ref ^= {2, 4, 7}
    assert s is s_before, 's ^= {2, 4, 7} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {1, 5, 6}), lambda: (lambda z: sorted(z, key=None))(ref - {1, 5, 6}), 's - {1, 5, 6}')
    _same(lambda: list(s - {1, 5, 6}), lambda: sorted(ref - {1, 5, 6}, key=None), 'order of s - {1, 5, 6}')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {3}
    ref &= {3}
    assert s is s_before, 's &= {3} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([0])), lambda: (lambda z: sorted(z, key=None))(ref.union([0])), 'union([0])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([2, 4])), lambda: (lambda z: sorted(z, key=None))(ref.difference([2, 4])), 'difference([2, 4])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(0), lambda: 1 if 0 in ref else 0, 'count(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([0, 6]), lambda: ref.difference_update([0, 6]), 'difference_update([0, 6])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([1])), lambda: (lambda z: sorted(z, key=None))(ref.difference([1])), 'difference([1])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {1, 3, 4}
    ref &= {1, 3, 4}
    assert s is s_before, 's &= {1, 3, 4} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([])), 'intersection([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.isdisjoint([1, 2]), lambda: ref.isdisjoint([1, 2]), 'isdisjoint')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s[-1], lambda: sorted(ref, key=None)[-1], 's[-1]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(5), lambda: _bis(sorted(ref, key=None), None, 5, side), 'bisect_' + side + '(5)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([0, 1]), lambda: ref.issubset([0, 1]), 'issubset([0, 1])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ set()), lambda: (lambda z: sorted(z, key=None))(ref ^ set()), 's ^ set()')
    _same(lambda: list(s ^ set()), lambda: sorted(ref ^ set(), key=None), 'order of s ^ set()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([]), lambda: ref.symmetric_difference_update([]), 'symmetric_difference_update([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([0, 1, 2]), lambda: ref.update([0, 1, 2]), 'update([0, 1, 2])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {1}), lambda: (lambda z: sorted(z, key=None))(ref - {1}), 's - {1}')
    _same(lambda: list(s - {1}), lambda: sorted(ref - {1}, key=None), 'order of s - {1}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([])), lambda: (lambda z: sorted(z, key=None))(ref.union([])), 'union([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([3, 5]), lambda: ref.difference_update([3, 5]), 'difference_update([3, 5])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {6}), lambda: (lambda z: sorted(z, key=None))(ref - {6}), 's - {6}')
    _same(lambda: list(s - {6}), lambda: sorted(ref - {6}, key=None), 'order of s - {6}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ {0, 7}), lambda: (lambda z: sorted(z, key=None))(ref ^ {0, 7}), 's ^ {0, 7}')
    _same(lambda: list(s ^ {0, 7}), lambda: sorted(ref ^ {0, 7}, key=None), 'order of s ^ {0, 7}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ {1, 3}), lambda: (lambda z: sorted(z, key=None))(ref ^ {1, 3}), 's ^ {1, 3}')
    _same(lambda: list(s ^ {1, 3}), lambda: sorted(ref ^ {1, 3}, key=None), 'order of s ^ {1, 3}')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([7]), lambda: ref.issubset([7]), 'issubset([7])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([2]), lambda: ref.symmetric_difference_update([2]), 'symmetric_difference_update([2])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {5, 7}
    ref -= {5, 7}
    assert s is s_before, 's -= {5, 7} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([3, 4])), lambda: (lambda z: sorted(z, key=None))(ref.difference([3, 4])), 'difference([3, 4])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([0, 1, 4])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([0, 1, 4])), 'symmetric_difference([0, 1, 4])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([3]), lambda: ref.difference_update([3]), 'difference_update([3])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([]), lambda: ref.symmetric_difference_update([]), 'symmetric_difference_update([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([3, 7])), lambda: (lambda z: sorted(z, key=None))(ref.union([3, 7])), 'union([3, 7])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {0, 2, 7}
    ref -= {0, 2, 7}
    assert s is s_before, 's -= {0, 2, 7} rebinds s'
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([1, 2, 6])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([1, 2, 6])), 'intersection([1, 2, 6])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s ^ {1, 4, 5}), lambda: (lambda z: sorted(z, key=None))(ref ^ {1, 4, 5}), 's ^ {1, 4, 5}')
    _same(lambda: list(s ^ {1, 4, 5}), lambda: sorted(ref ^ {1, 4, 5}, key=None), 'order of s ^ {1, 4, 5}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([])), 'intersection([])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_25():
    s = sortedcontainers.SortedSet(iterable=[5, 1, 4, 1, 3])
    ref = set([5, 1, 4, 1, 3])
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([1, 2, 4]), lambda: ref.update([1, 2, 4]), 'update([1, 2, 4])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.difference([])), lambda: (lambda z: sorted(z, key=None))(ref.difference([])), 'difference([])')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.symmetric_difference([])), lambda: (lambda z: sorted(z, key=None))(ref.symmetric_difference([])), 'symmetric_difference([])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([3, 4])), lambda: (lambda z: sorted(z, key=None))(ref.union([3, 4])), 'union([3, 4])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {5}
    ref &= {5}
    assert s is s_before, 's &= {5} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([1, 2]), lambda: ref.issuperset([1, 2]), 'issuperset([1, 2])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {1, 5}), lambda: (lambda z: sorted(z, key=None))(ref - {1, 5}), 's - {1, 5}')
    _same(lambda: list(s - {1, 5}), lambda: sorted(ref - {1, 5}, key=None), 'order of s - {1, 5}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s - {3}), lambda: (lambda z: sorted(z, key=None))(ref - {3}), 's - {3}')
    _same(lambda: list(s - {3}), lambda: sorted(ref - {3}, key=None), 'order of s - {3}')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s & set()), lambda: (lambda z: sorted(z, key=None))(ref & set()), 's & set()')
    _same(lambda: list(s & set()), lambda: sorted(ref & set(), key=None), 'order of s & set()')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.union([])), lambda: (lambda z: sorted(z, key=None))(ref.union([])), 'union([])')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= {1}
    ref ^= {1}
    assert s is s_before, 's ^= {1} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.remove(6), lambda: ref.remove(6), 'remove(6)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=None))(s.intersection([2, 3])), lambda: (lambda z: sorted(z, key=None))(ref.intersection([2, 3])), 'intersection([2, 3])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([3]), lambda: ref.difference_update([3]), 'difference_update([3])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.isdisjoint([0, 1, 3]), lambda: ref.isdisjoint([0, 1, 3]), 'isdisjoint')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=None))(s & {3}), lambda: (lambda z: sorted(z, key=None))(ref & {3}), 's & {3}')
    _same(lambda: list(s & {3}), lambda: sorted(ref & {3}, key=None), 'order of s & {3}')
    _check_set(s, ref, None, True, range(8))
    s_before, ref_before = (s, ref)
    s |= {6}
    ref |= {6}
    assert s is s_before, 's |= {6} rebinds s'
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.add(0), lambda: ref.add(0), 'add(0)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([1]), lambda: ref.symmetric_difference_update([1]), 'symmetric_difference_update([1])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.remove(3), lambda: ref.remove(3), 'remove(3)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(-1), lambda: _spop(ref, -1, None), 'pop(-1)')
    _check_set(s, ref, None, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([0]), lambda: ref.issubset([0]), 'issubset([0])')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s[3], lambda: sorted(ref, key=None)[3], 's[3]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(7), lambda: _bis(sorted(ref, key=None), None, 7, side), 'bisect_' + side + '(7)')
    _check_set(s, ref, None, True, range(8))
    _same(lambda: s.pop(1), lambda: _spop(ref, 1, None), 'pop(1)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_26():
    s = sortedcontainers.SortedSet(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = set([5, 1, 4, 1, 3])
    _same(lambda: s.add(5), lambda: ref.add(5), 'add(5)')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {2, 7}
    ref &= {2, 7}
    assert s is s_before, 's &= {2, 7} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.difference([3])), lambda: (lambda z: sorted(z, key=_neg))(ref.difference([3])), 'difference([3])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s ^ {0}), lambda: (lambda z: sorted(z, key=_neg))(ref ^ {0}), 's ^ {0}')
    _same(lambda: list(s ^ {0}), lambda: sorted(ref ^ {0}, key=_neg), 'order of s ^ {0}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([])), 'intersection([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.difference([2])), lambda: (lambda z: sorted(z, key=_neg))(ref.difference([2])), 'difference([2])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([]), lambda: ref.issubset([]), 'issubset([])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {1}
    ref &= {1}
    assert s is s_before, 's &= {1} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([]), lambda: ref.intersection_update([]), 'intersection_update([])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(-1), lambda: _spop(ref, -1, _neg), 'pop(-1)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([]), lambda: ref.intersection_update([]), 'intersection_update([])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s ^ set()), lambda: (lambda z: sorted(z, key=_neg))(ref ^ set()), 's ^ set()')
    _same(lambda: list(s ^ set()), lambda: sorted(ref ^ set(), key=_neg), 'order of s ^ set()')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s |= set()
    ref |= set()
    assert s is s_before, 's |= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= set()
    ref ^= set()
    assert s is s_before, 's ^= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(0), lambda: _spop(ref, 0, _neg), 'pop(0)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([4]), lambda: ref.intersection_update([4]), 'intersection_update([4])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(1), lambda: ref.remove(1), 'remove(1)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {4}), lambda: (lambda z: sorted(z, key=_neg))(ref | {4}), 's | {4}')
    _same(lambda: list(s | {4}), lambda: sorted(ref | {4}, key=_neg), 'order of s | {4}')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([2, 7]), lambda: ref.intersection_update([2, 7]), 'intersection_update([2, 7])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {4, 5}), lambda: (lambda z: sorted(z, key=_neg))(ref & {4, 5}), 's & {4, 5}')
    _same(lambda: list(s & {4, 5}), lambda: sorted(ref & {4, 5}, key=_neg), 'order of s & {4, 5}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(7), lambda: ref.remove(7), 'remove(7)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.difference([3, 6])), lambda: (lambda z: sorted(z, key=_neg))(ref.difference([3, 6])), 'difference([3, 6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s == {0, 6}, lambda: ref == {0, 6}, 's == {0, 6}')
    _same(lambda: s != {0, 6}, lambda: ref != {0, 6}, 's != {0, 6}')
    _same(lambda: s < {0, 6}, lambda: ref < {0, 6}, 's < {0, 6}')
    _same(lambda: s <= {0, 6}, lambda: ref <= {0, 6}, 's <= {0, 6}')
    _same(lambda: s > {0, 6}, lambda: ref > {0, 6}, 's > {0, 6}')
    _same(lambda: s >= {0, 6}, lambda: ref >= {0, 6}, 's >= {0, 6}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(3), lambda: ref.remove(3), 'remove(3)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {5, 6}), lambda: (lambda z: sorted(z, key=_neg))(ref | {5, 6}), 's | {5, 6}')
    _same(lambda: list(s | {5, 6}), lambda: sorted(ref | {5, 6}, key=_neg), 'order of s | {5, 6}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.remove(4), lambda: ref.remove(4), 'remove(4)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s == {2, 3, 4}, lambda: ref == {2, 3, 4}, 's == {2, 3, 4}')
    _same(lambda: s != {2, 3, 4}, lambda: ref != {2, 3, 4}, 's != {2, 3, 4}')
    _same(lambda: s < {2, 3, 4}, lambda: ref < {2, 3, 4}, 's < {2, 3, 4}')
    _same(lambda: s <= {2, 3, 4}, lambda: ref <= {2, 3, 4}, 's <= {2, 3, 4}')
    _same(lambda: s > {2, 3, 4}, lambda: ref > {2, 3, 4}, 's > {2, 3, 4}')
    _same(lambda: s >= {2, 3, 4}, lambda: ref >= {2, 3, 4}, 's >= {2, 3, 4}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.isdisjoint([1, 3]), lambda: ref.isdisjoint([1, 3]), 'isdisjoint')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([2, 6]), lambda: ref.difference_update([2, 6]), 'difference_update([2, 6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.discard(7), lambda: ref.discard(7), 'discard(7)')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= set()
    ref &= set()
    assert s is s_before, 's &= set() rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.intersection([7])), lambda: (lambda z: sorted(z, key=_neg))(ref.intersection([7])), 'intersection([7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([6]), lambda: ref.issubset([6]), 'issubset([6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.isdisjoint([]), lambda: ref.isdisjoint([]), 'isdisjoint')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {1}), lambda: (lambda z: sorted(z, key=_neg))(ref & {1}), 's & {1}')
    _same(lambda: list(s & {1}), lambda: sorted(ref & {1}, key=_neg), 'order of s & {1}')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {1, 3, 7}
    ref -= {1, 3, 7}
    assert s is s_before, 's -= {1, 3, 7} rebinds s'
    _check_set(s, ref, _neg, True, range(8))

def test_contract_sortedset_27():
    s = sortedcontainers.SortedSet(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = set([5, 1, 4, 1, 3])
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([1, 6])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([1, 6])), 'union([1, 6])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([]), lambda: ref.difference_update([]), 'difference_update([])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference_update'):
        _same_effect(lambda: s.difference_update([1, 4]), lambda: ref.difference_update([1, 4]), 'difference_update([1, 4])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([])), 'union([])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {0, 4, 5}), lambda: (lambda z: sorted(z, key=_neg))(ref | {0, 4, 5}), 's | {0, 4, 5}')
    _same(lambda: list(s | {0, 4, 5}), lambda: sorted(ref | {0, 4, 5}, key=_neg), 'order of s | {0, 4, 5}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s[1], lambda: sorted(ref, key=_neg)[1], 's[1]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(4), lambda: sorted(ref, key=_neg).index(4), 'index(4)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(4), lambda: _bis(sorted(ref, key=_neg), _neg, 4, side), 'bisect_' + side + '(4)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([1, 2]), lambda: ref.intersection_update([1, 2]), 'intersection_update([1, 2])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(0), lambda: _spop(ref, 0, _neg), 'pop(0)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.difference([3, 4, 5])), lambda: (lambda z: sorted(z, key=_neg))(ref.difference([3, 4, 5])), 'difference([3, 4, 5])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(-1), lambda: _spop(ref, -1, _neg), 'pop(-1)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {6}), lambda: (lambda z: sorted(z, key=_neg))(ref | {6}), 's | {6}')
    _same(lambda: list(s | {6}), lambda: sorted(ref | {6}, key=_neg), 'order of s | {6}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {1}), lambda: (lambda z: sorted(z, key=_neg))(ref & {1}), 's & {1}')
    _same(lambda: list(s & {1}), lambda: sorted(ref & {1}, key=_neg), 'order of s & {1}')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s &= {0, 1, 7}
    ref &= {0, 1, 7}
    assert s is s_before, 's &= {0, 1, 7} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([3, 6]), lambda: ref.issubset([3, 6]), 'issubset([3, 6])')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= {3}
    ref ^= {3}
    assert s is s_before, 's ^= {3} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([3, 4, 7])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([3, 4, 7])), 'union([3, 4, 7])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([0, 4, 6])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([0, 4, 6])), 'union([0, 4, 6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(2), lambda: ref.add(2), 'add(2)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(4), lambda: ref.add(4), 'add(4)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(-1), lambda: _spop(ref, -1, _neg), 'pop(-1)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'count'):
        _same(lambda: s.count(0), lambda: 1 if 0 in ref else 0, 'count(0)')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {1, 7}
    ref -= {1, 7}
    assert s is s_before, 's -= {1, 7} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & set()), lambda: (lambda z: sorted(z, key=_neg))(ref & set()), 's & set()')
    _same(lambda: list(s & set()), lambda: sorted(ref & set(), key=_neg), 'order of s & set()')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s ^= {0, 3, 6}
    ref ^= {0, 3, 6}
    assert s is s_before, 's ^= {0, 3, 6} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(3), lambda: ref.add(3), 'add(3)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.symmetric_difference([3])), lambda: (lambda z: sorted(z, key=_neg))(ref.symmetric_difference([3])), 'symmetric_difference([3])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.discard(4), lambda: ref.discard(4), 'discard(4)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, _neg, True, range(8))
    s_before, ref_before = (s, ref)
    s -= {4}
    ref -= {4}
    assert s is s_before, 's -= {4} rebinds s'
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s | {3}), lambda: (lambda z: sorted(z, key=_neg))(ref | {3}), 's | {3}')
    _same(lambda: list(s | {3}), lambda: sorted(ref | {3}, key=_neg), 'order of s | {3}')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'update'):
        _same_effect(lambda: s.update([3, 5, 6]), lambda: ref.update([3, 5, 6]), 'update([3, 5, 6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(6), lambda: ref.add(6), 'add(6)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'intersection_update'):
        _same_effect(lambda: s.intersection_update([3, 5, 6]), lambda: ref.intersection_update([3, 5, 6]), 'intersection_update([3, 5, 6])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.pop(0), lambda: _spop(ref, 0, _neg), 'pop(0)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issuperset'):
        _same(lambda: s.issuperset([6]), lambda: ref.issuperset([6]), 'issuperset([6])')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.symmetric_difference([2, 3])), lambda: (lambda z: sorted(z, key=_neg))(ref.symmetric_difference([2, 3])), 'symmetric_difference([2, 3])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s == set(), lambda: ref == set(), 's == set()')
    _same(lambda: s != set(), lambda: ref != set(), 's != set()')
    _same(lambda: s < set(), lambda: ref < set(), 's < set()')
    _same(lambda: s <= set(), lambda: ref <= set(), 's <= set()')
    _same(lambda: s > set(), lambda: ref > set(), 's > set()')
    _same(lambda: s >= set(), lambda: ref >= set(), 's >= set()')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s[-3], lambda: sorted(ref, key=_neg)[-3], 's[-3]')
    if hasattr(s, 'index'):
        _same(lambda: s.index(0), lambda: sorted(ref, key=_neg).index(0), 'index(0)')
    for side in ('left', 'right'):
        if hasattr(s, 'bisect_' + side):
            _same(lambda: getattr(s, 'bisect_' + side)(0), lambda: _bis(sorted(ref, key=_neg), _neg, 0, side), 'bisect_' + side + '(0)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(3), lambda: ref.add(3), 'add(3)')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: (lambda z: sorted(z, key=_neg))(s & {6}), lambda: (lambda z: sorted(z, key=_neg))(ref & {6}), 's & {6}')
    _same(lambda: list(s & {6}), lambda: sorted(ref & {6}, key=_neg), 'order of s & {6}')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([7]), lambda: ref.issubset([7]), 'issubset([7])')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.isdisjoint([6, 7]), lambda: ref.isdisjoint([6, 7]), 'isdisjoint')
    _check_set(s, ref, _neg, True, range(8))
    _same(lambda: s.add(1), lambda: ref.add(1), 'add(1)')
    _check_set(s, ref, _neg, True, range(8))
    if hasattr(s, 'union'):
        _same(lambda: (lambda z: sorted(z, key=_neg))(s.union([4])), lambda: (lambda z: sorted(z, key=_neg))(ref.union([4])), 'union([4])')
    _check_set(s, ref, _neg, True, range(8))
