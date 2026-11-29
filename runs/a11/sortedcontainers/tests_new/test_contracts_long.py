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

def _tvar(key, value, now):
    return now + (value + 2) % 3 * 5

class _Lock:

    def __init__(self):
        self.held = 0

    def __enter__(self):
        self.held += 1
        return self

    def __exit__(self, *exc):
        self.held -= 1
        return False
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

def _c_set(m, k, v, probe, strict=True):
    live = [o for o in probe if o != k and o in m]
    r = _outcome(lambda: m.__setitem__(k, v))
    if not strict and v % 3 == 1:
        assert all((o in m for o in live)), f'm[{k}] = {v} (already expired) evicted {[o for o in live if o not in m]}'
    if r[0] == 'ok' and strict:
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

class _Pol:
    """Tracks the uses of a cache whose documentation names its eviction policy; checks each eviction."""

    def __init__(self, m, kind):
        self.m, self.kind, self.t = (m, kind, 0)
        self.uses, self.last, self.born = ({}, {}, {})

    def _touch(self, k):
        self.t += 1
        self.uses[k] = self.uses.get(k, 0) + 1
        self.last[k] = self.t

    def _gone(self, before, why):
        gone = [e for e in before if e not in self.m]
        rest = [o for o in before if o not in gone]
        for e in gone:
            if rest and self.kind == 'lfu':
                assert self.uses[e] <= min((self.uses[o] for o in rest)), f'{why}: evicted {e} (used {self.uses[e]}x) but {[(o, self.uses[o]) for o in rest]} remain'
            if rest and self.kind == 'lru':
                assert self.last[e] <= min((self.last[o] for o in rest)), f'{why}: evicted {e}, which is not the least recently used of {before}'
            if rest and self.kind == 'mru':
                assert self.last[e] >= max((self.last[o] for o in rest)), f'{why}: evicted {e}, which is not the most recently used of {before}'
            if rest and self.kind == 'fifo':
                assert self.born[e] <= min((self.born[o] for o in rest)), f'{why}: evicted {e}, which is not the oldest of {before}'
            for d in (self.uses, self.last, self.born):
                d.pop(e, None)

    def set(self, k, v):
        if k in self.m:
            return
        before = list(self.m)
        self.m[k] = v
        self._gone(before, f'm[{k}] = {v}')
        if k in self.m:
            self._touch(k)
            self.born[k] = self.t

    def get(self, k):
        if k in self.m:
            self.m[k]
            self._touch(k)

    def delete(self, k):
        if k in self.m:
            del self.m[k]
            for d in (self.uses, self.last, self.born):
                d.pop(k, None)

    def popitem(self):
        before = list(self.m)
        if before:
            self.m.popitem()
            self._gone(before, 'popitem()')

def test_contract_sorteddict_03():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(6), lambda: ref.get(6), 'get(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(2), lambda: ref.get(2), 'get(2)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 82, 7: 15}), lambda: ref.update({6: 82, 7: 15}), 'update')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[2], lambda: ref[2], 'm[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 31), lambda: ref.__setitem__(6, 31), 'm[6] = 31')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 25), lambda: ref.setdefault(5, 25), 'setdefault(5, 25)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 87), lambda: ref.__setitem__(2, 87), 'm[2] = 87')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7, None), lambda: ref.pop(7, None), 'pop(7, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 81), lambda: ref.__setitem__(4, 81), 'm[4] = 81')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({3: 16, 4: 92}), lambda: ref.update({3: 16, 4: 92}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(1), lambda: ref.get(1), 'get(1)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'index'):
        _same(lambda: m.index(0), lambda: sorted(ref, key=None).index(0), 'index(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 83), lambda: ref.__setitem__(7, 83), 'm[7] = 83')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 45), (3, 57)]), lambda: ref.update([(4, 45), (3, 57)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(1, 88)]), lambda: ref.update([(1, 88)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(6, 7)]), lambda: ref.update([(6, 7)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    assert (4 in m) == (4 in ref), '4 in m'
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 20}), lambda: ref.update({6: 20}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(4), lambda: ref.get(4), 'get(4)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 23}), lambda: ref.update({1: 23}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0), lambda: ref.pop(0), 'pop(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 51), lambda: ref.__setitem__(0, 51), 'm[0] = 51')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({4: 22}), lambda: ref.update({4: 22}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(3), lambda: ref.get(3), 'get(3)')
    _check_map(m, ref, None, True, range(8))
    assert (7 in m) == (7 in ref), '7 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 35), lambda: ref.__setitem__(2, 35), 'm[2] = 35')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 96), lambda: ref.__setitem__(2, 96), 'm[2] = 96')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(1), lambda: _bis(sorted(ref, key=None), None, 1, 'right'), 'bisect_right(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 49), lambda: ref.__setitem__(7, 49), 'm[7] = 49')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 68), lambda: ref.__setitem__(5, 68), 'm[5] = 68')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 64), lambda: ref.__setitem__(1, 64), 'm[1] = 64')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 64), lambda: ref.__setitem__(5, 64), 'm[5] = 64')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {2, 5}) == set(ref.keys() & {2, 5}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 98), lambda: ref.__setitem__(3, 98), 'm[3] = 98')
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4, None), lambda: ref.pop(4, None), 'pop(4, None)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 25), lambda: ref.__setitem__(2, 25), 'm[2] = 25')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 20), lambda: ref.setdefault(2, 20), 'setdefault(2, 20)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(5), lambda: ref.get(5), 'get(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 8, 6: 35}), lambda: ref.update({2: 8, 6: 35}), 'update')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 35), lambda: ref.__setitem__(7, 35), 'm[7] = 35')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {6, 1}) == set(ref.keys() & {6, 1}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(3, 19), lambda: ref.setdefault(3, 19), 'setdefault(3, 19)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(3), lambda: _bis(sorted(ref, key=None), None, 3, 'right'), 'bisect_right(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 19}), lambda: ref.update({6: 19}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(1, 25), (7, 30), (4, 74)]), lambda: ref.update([(1, 25), (7, 30), (4, 74)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 59), lambda: ref.__setitem__(7, 59), 'm[7] = 59')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {2, 5}) == set(ref.keys() & {2, 5}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 26), lambda: ref.__setitem__(4, 26), 'm[4] = 26')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 40, 1: 9}), lambda: ref.update({2: 40, 1: 9}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 42), lambda: ref.__setitem__(4, 42), 'm[4] = 42')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(4, 1), lambda: ref.setdefault(4, 1), 'setdefault(4, 1)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 98), lambda: ref.__setitem__(0, 98), 'm[0] = 98')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7), lambda: ref.pop(7), 'pop(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 74), lambda: ref.setdefault(2, 74), 'setdefault(2, 74)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sortedkeylist_12():
    s = sortedcontainers.SortedKeyList()
    ref = []
    if hasattr(s, 'index'):
        _same(lambda: s.index(4, -3, -1), lambda: ref.index(4, -3, -1), 'index(4, -3, -1)')
        _same(lambda: s.index(4, -3), lambda: ref.index(4, -3), 'index(4, -3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(2), lambda: _rem(ref, 2), 'remove(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [0, 3], lambda: ref == [0, 3], 's == [0, 3]')
    _same(lambda: s != [0, 3], lambda: ref != [0, 3], 's != [0, 3]')
    _same(lambda: s < [0, 3], lambda: ref < [0, 3], 's < [0, 3]')
    _same(lambda: s <= [0, 3], lambda: ref <= [0, 3], 's <= [0, 3]')
    _same(lambda: s > [0, 3], lambda: ref > [0, 3], 's > [0, 3]')
    _same(lambda: s >= [0, 3], lambda: ref >= [0, 3], 's >= [0, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(4), lambda: _rem(ref, 4), 'remove(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(35, 2071)), lambda: _ins(ref, None, *range(35, 2071)), 'update(range(35, 2071))')
    for _a in range(448, 2073, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 967)), lambda: [v for v in ref if _a <= v <= _a + 967], f'irange({_a}, {_a + 967})')
            _same(lambda: list(s.irange(_a, _a + 967, (False, False))), lambda: [v for v in ref if _a < v < _a + 967], f'irange({_a}, {_a + 967}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 967, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 967][::-1], f'irange({_a}, {_a + 967}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([4, 4, 7]), lambda: _ins(ref, None, *[4, 4, 7]), 'update([4, 4, 7])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [2, 2, 6]), lambda: _sorted(ref + [2, 2, 6], None), 's + [2, 2, 6]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(0, 3)), lambda: ref[0:3], 'islice(0, 3)')
        _same(lambda: list(s.islice(0, 3, reverse=True)), lambda: ref[0:3][::-1], 'islice(0, 3, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([4, 1]), lambda: _ins(ref, None, *[4, 1]), 'update([4, 1])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-6), lambda: ref.pop(-6), 'pop(-6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(1), lambda: _rem(ref, 1), 'remove(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([2, 3]) is s, lambda: _ins(ref, None, *[2, 3]) is None, 's += [2, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(4, -3)), lambda: ref.__delitem__(slice(4, -3)), 'del s[4:-3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([2]) is s, lambda: _ins(ref, None, *[2]) is None, 's += [2]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(2, 2)), lambda: ref[2:2], 'islice(2, 2)')
        _same(lambda: list(s.islice(2, 2, reverse=True)), lambda: ref[2:2][::-1], 'islice(2, 2, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(0), lambda: ref.pop(0), 'pop(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-3), lambda: ref.__delitem__(-3), 'del s[-3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-3, 4)), lambda: ref.__delitem__(slice(-3, 4)), 'del s[-3:4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([1, 2, 0]), lambda: _ins(ref, None, *[1, 2, 0]), 'update([1, 2, 0])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([3]), lambda: _ins(ref, None, *[3]), 'update([3])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([1]), lambda: _ins(ref, None, *[1]), 'update([1])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([0, 7, 0]) is s, lambda: _ins(ref, None, *[0, 7, 0]) is None, 's += [0, 7, 0]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(4), lambda: _disc(ref, 4), 'discard(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([1]) is s, lambda: _ins(ref, None, *[1]) is None, 's += [1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(5, 2)), lambda: ref.__delitem__(slice(5, 2)), 'del s[5:2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [1, 0]), lambda: _sorted(ref + [1, 0], None), 's + [1, 0]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(1, 4)), lambda: ref[1:4], 'islice(1, 4)')
        _same(lambda: list(s.islice(1, 4, reverse=True)), lambda: ref[1:4][::-1], 'islice(1, 4, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(5), lambda: _rem(ref, 5), 'remove(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(2), lambda: _rem(ref, 2), 'remove(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([7, 7, 1]), lambda: _ins(ref, None, *[7, 7, 1]), 'update([7, 7, 1])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(4), lambda: _rem(ref, 4), 'remove(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(1), lambda: _rem(ref, 1), 'remove(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([7, 1, 5]), lambda: _ins(ref, None, *[7, 1, 5]), 'update([7, 1, 5])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(4), lambda: _rem(ref, 4), 'remove(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(3, 1959)), lambda: _ins(ref, None, *range(3, 1959)), 'update(range(3, 1959))')
    _n = len(ref)
    for _i in range(-_n, _n, 97):
        assert (lambda v: v)(s[_i]) == (lambda v: v)(sorted(ref, key=lambda v: v)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [(lambda v: v)(v) for v in s[_a:_b]] == [(lambda v: v)(v) for v in sorted(ref, key=lambda v: v)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [0, 0, 5], lambda: ref == [0, 0, 5], 's == [0, 0, 5]')
    _same(lambda: s != [0, 0, 5], lambda: ref != [0, 0, 5], 's != [0, 0, 5]')
    _same(lambda: s < [0, 0, 5], lambda: ref < [0, 0, 5], 's < [0, 0, 5]')
    _same(lambda: s <= [0, 0, 5], lambda: ref <= [0, 0, 5], 's <= [0, 0, 5]')
    _same(lambda: s > [0, 0, 5], lambda: ref > [0, 0, 5], 's > [0, 0, 5]')
    _same(lambda: s >= [0, 0, 5], lambda: ref >= [0, 0, 5], 's >= [0, 0, 5]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(0, 1)), lambda: ref[0:1], 'islice(0, 1)')
        _same(lambda: list(s.islice(0, 1, reverse=True)), lambda: ref[0:1][::-1], 'islice(0, 1, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(4, -1)), lambda: ref.__delitem__(slice(4, -1)), 'del s[4:-1]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(3, 5, -1), lambda: ref.index(3, 5, -1), 'index(3, 5, -1)')
        _same(lambda: s.index(3, 5), lambda: ref.index(3, 5), 'index(3, 5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([7, 4, 2]), lambda: _ins(ref, None, *[7, 4, 2]), 'update([7, 4, 2])')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(5, 5)), lambda: ref[5:5], 'islice(5, 5)')
        _same(lambda: list(s.islice(5, 5, reverse=True)), lambda: ref[5:5][::-1], 'islice(5, 5, reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(5, 5)), lambda: ref[5:5], 'islice(5, 5)')
        _same(lambda: list(s.islice(5, 5, reverse=True)), lambda: ref[5:5][::-1], 'islice(5, 5, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([5, 5, 5]), lambda: _ins(ref, None, *[5, 5, 5]), 'update([5, 5, 5])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(32, 2164)), lambda: _ins(ref, None, *range(32, 2164)), 'update(range(32, 2164))')
    for _v in range(34, 2166, 3):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(5, 3)), lambda: ref[5:3], 'islice(5, 3)')
        _same(lambda: list(s.islice(5, 3, reverse=True)), lambda: ref[5:3][::-1], 'islice(5, 3, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_13():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(2, 2147)), lambda: _ins(ref, None, *range(2, 2147)), 'update(range(2, 2147))')
    for _v in range(3, 2149, 3):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-5), lambda: ref.pop(-5), 'pop(-5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([6]), lambda: _ins(ref, None, *[6]), 'update([6])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(18, 1866)), lambda: _ins(ref, None, *range(18, 1866)), 'update(range(18, 1866))')
    for _a in range(175, 1868, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 1190)), lambda: [v for v in ref if _a <= v <= _a + 1190], f'irange({_a}, {_a + 1190})')
            _same(lambda: list(s.irange(_a, _a + 1190, (False, False))), lambda: [v for v in ref if _a < v < _a + 1190], f'irange({_a}, {_a + 1190}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 1190, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 1190][::-1], f'irange({_a}, {_a + 1190}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [5]), lambda: _sorted(ref + [5], None), 's + [5]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(5), lambda: _ins(ref, None, 5), 'add(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([7]) is s, lambda: _ins(ref, None, *[7]) is None, 's += [7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-1), lambda: ref.pop(-1), 'pop(-1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [0, 6, 6]), lambda: _sorted(ref + [0, 6, 6], None), 's + [0, 6, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(1), lambda: _disc(ref, 1), 'discard(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(5), lambda: _rem(ref, 5), 'remove(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(7), lambda: _disc(ref, 7), 'discard(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [7, 7], lambda: ref == [7, 7], 's == [7, 7]')
    _same(lambda: s != [7, 7], lambda: ref != [7, 7], 's != [7, 7]')
    _same(lambda: s < [7, 7], lambda: ref < [7, 7], 's < [7, 7]')
    _same(lambda: s <= [7, 7], lambda: ref <= [7, 7], 's <= [7, 7]')
    _same(lambda: s > [7, 7], lambda: ref > [7, 7], 's > [7, 7]')
    _same(lambda: s >= [7, 7], lambda: ref >= [7, 7], 's >= [7, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-3, 3)), lambda: ref.__delitem__(slice(-3, 3)), 'del s[-3:3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(3, 4)), lambda: ref.__delitem__(slice(3, 4)), 'del s[3:4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [0, 3, 0]), lambda: _sorted(ref + [0, 3, 0], None), 's + [0, 3, 0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3, 1, 3]), lambda: _sorted(ref + [3, 1, 3], None), 's + [3, 1, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(5), lambda: ref.__delitem__(5), 'del s[5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-1), lambda: ref.__delitem__(-1), 'del s[-1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2]), lambda: _ins(ref, None, *[2]), 'update([2])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-2), lambda: ref.__delitem__(-2), 'del s[-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(1, 4)), lambda: ref.__delitem__(slice(1, 4)), 'del s[1:4]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [3, 3], lambda: ref == [3, 3], 's == [3, 3]')
    _same(lambda: s != [3, 3], lambda: ref != [3, 3], 's != [3, 3]')
    _same(lambda: s < [3, 3], lambda: ref < [3, 3], 's < [3, 3]')
    _same(lambda: s <= [3, 3], lambda: ref <= [3, 3], 's <= [3, 3]')
    _same(lambda: s > [3, 3], lambda: ref > [3, 3], 's > [3, 3]')
    _same(lambda: s >= [3, 3], lambda: ref >= [3, 3], 's >= [3, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2, 5], lambda: ref == [2, 5], 's == [2, 5]')
    _same(lambda: s != [2, 5], lambda: ref != [2, 5], 's != [2, 5]')
    _same(lambda: s < [2, 5], lambda: ref < [2, 5], 's < [2, 5]')
    _same(lambda: s <= [2, 5], lambda: ref <= [2, 5], 's <= [2, 5]')
    _same(lambda: s > [2, 5], lambda: ref > [2, 5], 's > [2, 5]')
    _same(lambda: s >= [2, 5], lambda: ref >= [2, 5], 's >= [2, 5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [0, 3, 6], lambda: ref == [0, 3, 6], 's == [0, 3, 6]')
    _same(lambda: s != [0, 3, 6], lambda: ref != [0, 3, 6], 's != [0, 3, 6]')
    _same(lambda: s < [0, 3, 6], lambda: ref < [0, 3, 6], 's < [0, 3, 6]')
    _same(lambda: s <= [0, 3, 6], lambda: ref <= [0, 3, 6], 's <= [0, 3, 6]')
    _same(lambda: s > [0, 3, 6], lambda: ref > [0, 3, 6], 's > [0, 3, 6]')
    _same(lambda: s >= [0, 3, 6], lambda: ref >= [0, 3, 6], 's >= [0, 3, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [0, 5, 7], lambda: ref == [0, 5, 7], 's == [0, 5, 7]')
    _same(lambda: s != [0, 5, 7], lambda: ref != [0, 5, 7], 's != [0, 5, 7]')
    _same(lambda: s < [0, 5, 7], lambda: ref < [0, 5, 7], 's < [0, 5, 7]')
    _same(lambda: s <= [0, 5, 7], lambda: ref <= [0, 5, 7], 's <= [0, 5, 7]')
    _same(lambda: s > [0, 5, 7], lambda: ref > [0, 5, 7], 's > [0, 5, 7]')
    _same(lambda: s >= [0, 5, 7], lambda: ref >= [0, 5, 7], 's >= [0, 5, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [1, 2, 2], lambda: ref == [1, 2, 2], 's == [1, 2, 2]')
    _same(lambda: s != [1, 2, 2], lambda: ref != [1, 2, 2], 's != [1, 2, 2]')
    _same(lambda: s < [1, 2, 2], lambda: ref < [1, 2, 2], 's < [1, 2, 2]')
    _same(lambda: s <= [1, 2, 2], lambda: ref <= [1, 2, 2], 's <= [1, 2, 2]')
    _same(lambda: s > [1, 2, 2], lambda: ref > [1, 2, 2], 's > [1, 2, 2]')
    _same(lambda: s >= [1, 2, 2], lambda: ref >= [1, 2, 2], 's >= [1, 2, 2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(40, 2021)), lambda: _ins(ref, None, *range(40, 2021)), 'update(range(40, 2021))')
    for _v in range(40, 2023, 1):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [5, 0, 6]), lambda: _sorted(ref + [5, 0, 6], None), 's + [5, 0, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(2), lambda: _disc(ref, 2), 'discard(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(12, 2204)), lambda: _ins(ref, None, *range(12, 2204)), 'update(range(12, 2204))')
    for _v in range(12, 2206, 1):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([7, 4, 5]) is s, lambda: _ins(ref, None, *[7, 4, 5]) is None, 's += [7, 4, 5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(3), lambda: _rem(ref, 3), 'remove(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-1), lambda: ref.pop(-1), 'pop(-1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2, 4, 6]), lambda: _ins(ref, None, *[2, 4, 6]), 'update([2, 4, 6])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-5), lambda: ref.pop(-5), 'pop(-5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [1, 3, 6], lambda: ref == [1, 3, 6], 's == [1, 3, 6]')
    _same(lambda: s != [1, 3, 6], lambda: ref != [1, 3, 6], 's != [1, 3, 6]')
    _same(lambda: s < [1, 3, 6], lambda: ref < [1, 3, 6], 's < [1, 3, 6]')
    _same(lambda: s <= [1, 3, 6], lambda: ref <= [1, 3, 6], 's <= [1, 3, 6]')
    _same(lambda: s > [1, 3, 6], lambda: ref > [1, 3, 6], 's > [1, 3, 6]')
    _same(lambda: s >= [1, 3, 6], lambda: ref >= [1, 3, 6], 's >= [1, 3, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(4), lambda: ref.__delitem__(4), 'del s[4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2]), lambda: _ins(ref, None, *[2]), 'update([2])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(5), lambda: _disc(ref, 5), 'discard(5)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_21():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.__delitem__(3), lambda: ref.__delitem__(3), 'del s[3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([0]), lambda: _ins(ref, None, *[0]), 'update([0])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(26, 2621)), lambda: _ins(ref, None, *range(26, 2621)), 'update(range(26, 2621))')
    for _v in range(26, 2623, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-4), lambda: ref.__delitem__(-4), 'del s[-4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(46, 1768)), lambda: _ins(ref, None, *range(46, 1768)), 'update(range(46, 1768))')
    _n = len(ref)
    for _i in range(-_n, _n, 13):
        assert (lambda v: v)(s[_i]) == (lambda v: v)(sorted(ref, key=lambda v: v)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [(lambda v: v)(v) for v in s[_a:_b]] == [(lambda v: v)(v) for v in sorted(ref, key=lambda v: v)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-3), lambda: ref.__delitem__(-3), 'del s[-3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(0), lambda: ref.__delitem__(0), 'del s[0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-2), lambda: ref.__delitem__(-2), 'del s[-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(0), lambda: ref.__delitem__(0), 'del s[0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-2), lambda: ref.__delitem__(-2), 'del s[-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(5), lambda: ref.__delitem__(5), 'del s[5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-5), lambda: ref.__delitem__(-5), 'del s[-5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(2), lambda: _rem(ref, 2), 'remove(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([6]), lambda: _ins(ref, None, *[6]), 'update([6])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(3), lambda: ref.__delitem__(3), 'del s[3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(5), lambda: _ins(ref, None, 5), 'add(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([7, 6]) is s, lambda: _ins(ref, None, *[7, 6]) is None, 's += [7, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([7]) is s, lambda: _ins(ref, None, *[7]) is None, 's += [7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(31, 2170)), lambda: _ins(ref, None, *range(31, 2170)), 'update(range(31, 2170))')
    _n = len(ref)
    for _i in range(-_n, _n, 13):
        assert (lambda v: v)(s[_i]) == (lambda v: v)(sorted(ref, key=lambda v: v)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [(lambda v: v)(v) for v in s[_a:_b]] == [(lambda v: v)(v) for v in sorted(ref, key=lambda v: v)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([2, 3, 7]) is s, lambda: _ins(ref, None, *[2, 3, 7]) is None, 's += [2, 3, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([6, 2]), lambda: _ins(ref, None, *[6, 2]), 'update([6, 2])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([1, 6]), lambda: _ins(ref, None, *[1, 6]), 'update([1, 6])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([5]), lambda: _ins(ref, None, *[5]), 'update([5])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([3, 3, 2]) is s, lambda: _ins(ref, None, *[3, 3, 2]) is None, 's += [3, 3, 2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([5, 1, 3]) is s, lambda: _ins(ref, None, *[5, 1, 3]) is None, 's += [5, 1, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([7]), lambda: _ins(ref, None, *[7]), 'update([7])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(16, 2035)), lambda: _ins(ref, None, *range(16, 2035)), 'update(range(16, 2035))')
    for _v in range(16, 2037, 1):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(27, 2591)), lambda: _ins(ref, None, *range(27, 2591)), 'update(range(27, 2591))')
    for _a in range(525, 2593, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 610)), lambda: [v for v in ref if _a <= v <= _a + 610], f'irange({_a}, {_a + 610})')
            _same(lambda: list(s.irange(_a, _a + 610, (False, False))), lambda: [v for v in ref if _a < v < _a + 610], f'irange({_a}, {_a + 610}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 610, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 610][::-1], f'irange({_a}, {_a + 610}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2, 7, 2]), lambda: _ins(ref, None, *[2, 7, 2]), 'update([2, 7, 2])')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([0]), lambda: _ins(ref, None, *[0]), 'update([0])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(4, 1799)), lambda: _ins(ref, None, *range(4, 1799)), 'update(range(4, 1799))')
    for _v in range(4, 1801, 1):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(25, 1632)), lambda: _ins(ref, None, *range(25, 1632)), 'update(range(25, 1632))')
    for _v in range(25, 1634, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(4), lambda: ref.__delitem__(4), 'del s[4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(1, 2459)), lambda: _ins(ref, None, *range(1, 2459)), 'update(range(1, 2459))')
    for _v in range(3, 2461, 3):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([4]), lambda: _ins(ref, None, *[4]), 'update([4])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-2), lambda: ref.__delitem__(-2), 'del s[-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-5), lambda: ref.__delitem__(-5), 'del s[-5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [0, 5, 6], lambda: ref == [0, 5, 6], 's == [0, 5, 6]')
    _same(lambda: s != [0, 5, 6], lambda: ref != [0, 5, 6], 's != [0, 5, 6]')
    _same(lambda: s < [0, 5, 6], lambda: ref < [0, 5, 6], 's < [0, 5, 6]')
    _same(lambda: s <= [0, 5, 6], lambda: ref <= [0, 5, 6], 's <= [0, 5, 6]')
    _same(lambda: s > [0, 5, 6], lambda: ref > [0, 5, 6], 's > [0, 5, 6]')
    _same(lambda: s >= [0, 5, 6], lambda: ref >= [0, 5, 6], 's >= [0, 5, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(6, 2618)), lambda: _ins(ref, None, *range(6, 2618)), 'update(range(6, 2618))')
    for _v in range(8, 2620, 3):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(2), lambda: _rem(ref, 2), 'remove(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2, 2, 7]), lambda: _ins(ref, None, *[2, 2, 7]), 'update([2, 2, 7])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [0]), lambda: _sorted(ref + [0], None), 's + [0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(3), lambda: _rem(ref, 3), 'remove(3)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-5, 3)), lambda: ref.__delitem__(slice(-5, 3)), 'del s[-5:3]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(4, -4, -3), lambda: ref.index(4, -4, -3), 'index(4, -4, -3)')
        _same(lambda: s.index(4, -4), lambda: ref.index(4, -4), 'index(4, -4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(10, 2336)), lambda: _ins(ref, None, *range(10, 2336)), 'update(range(10, 2336))')
    for _v in range(16, 2338, 7):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(39, 2195)), lambda: _ins(ref, None, *range(39, 2195)), 'update(range(39, 2195))')
    for _v in range(45, 2197, 7):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(6), lambda: _disc(ref, 6), 'discard(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [1], lambda: ref == [1], 's == [1]')
    _same(lambda: s != [1], lambda: ref != [1], 's != [1]')
    _same(lambda: s < [1], lambda: ref < [1], 's < [1]')
    _same(lambda: s <= [1], lambda: ref <= [1], 's <= [1]')
    _same(lambda: s > [1], lambda: ref > [1], 's > [1]')
    _same(lambda: s >= [1], lambda: ref >= [1], 's >= [1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(12, 2481)), lambda: _ins(ref, None, *range(12, 2481)), 'update(range(12, 2481))')
    for _v in range(17, 2483, 7):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, -2796, -27), lambda: ref.index(_v, -2796, -27), f'index({_v}, -2796, -27)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(6, -3, -1), lambda: ref.index(6, -3, -1), 'index(6, -3, -1)')
        _same(lambda: s.index(6, -3), lambda: ref.index(6, -3), 'index(6, -3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(6), lambda: _disc(ref, 6), 'discard(6)')
    _check_seq(s, ref, None, range(8))
