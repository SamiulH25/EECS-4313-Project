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

def test_contract_sorteddict_01():
    m = sortedcontainers.SortedDict()
    ref = {}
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
    _same(lambda: m.__delitem__(2), lambda: ref.__delitem__(2), 'del m[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 88}), lambda: ref.update({2: 88}), 'update')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7), lambda: ref.pop(7), 'pop(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 83), lambda: ref.__setitem__(2, 83), 'm[2] = 83')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 61), lambda: ref.__setitem__(2, 61), 'm[2] = 61')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 76), lambda: ref.__setitem__(7, 76), 'm[7] = 76')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 24), lambda: ref.__setitem__(7, 24), 'm[7] = 24')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {5, 0}) == set(ref.keys() & {5, 0}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 31), lambda: ref.__setitem__(5, 31), 'm[5] = 31')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 27), lambda: ref.__setitem__(0, 27), 'm[0] = 27')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 28), lambda: ref.setdefault(5, 28), 'setdefault(5, 28)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(6), lambda: ref.get(6), 'get(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0), lambda: ref.pop(0), 'pop(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 31), lambda: ref.__setitem__(0, 31), 'm[0] = 31')
    if hasattr(m, 'index'):
        _same(lambda: m.index(0), lambda: sorted(ref, key=None).index(0), 'index(0)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(3), lambda: ref.get(3), 'get(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(4), lambda: ref.get(4), 'get(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 12), lambda: ref.__setitem__(3, 12), 'm[3] = 12')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 31), lambda: ref.__setitem__(0, 31), 'm[0] = 31')
    if hasattr(m, 'index'):
        _same(lambda: m.index(0), lambda: sorted(ref, key=None).index(0), 'index(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 47), lambda: ref.__setitem__(4, 47), 'm[4] = 47')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5, None), lambda: ref.pop(5, None), 'pop(5, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 9}), lambda: ref.update({6: 9}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({7: 79, 4: 95}), lambda: ref.update({7: 79, 4: 95}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[7], lambda: ref[7], 'm[7]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 21}), lambda: ref.update({1: 21}), 'update')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 67), lambda: ref.__setitem__(2, 67), 'm[2] = 67')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(3, 96), (4, 46), (2, 19)]), lambda: ref.update([(3, 96), (4, 46), (2, 19)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 86), (3, 26)]), lambda: ref.update([(5, 86), (3, 26)]), 'update(list)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(1), lambda: ref.__delitem__(1), 'del m[1]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 27), lambda: ref.__setitem__(2, 27), 'm[2] = 27')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 98), lambda: ref.__setitem__(0, 98), 'm[0] = 98')
    if hasattr(m, 'index'):
        _same(lambda: m.index(0), lambda: sorted(ref, key=None).index(0), 'index(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 68), lambda: ref.__setitem__(2, 68), 'm[2] = 68')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 99, 7: 0, 1: 58}), lambda: ref.update({6: 99, 7: 0, 1: 58}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 31), lambda: ref.__setitem__(5, 31), 'm[5] = 31')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(3), lambda: ref.__delitem__(3), 'del m[3]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7, None), lambda: ref.pop(7, None), 'pop(7, None)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[3], lambda: ref[3], 'm[3]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 25), lambda: ref.__setitem__(7, 25), 'm[7] = 25')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 27), (7, 66), (0, 56)]), lambda: ref.update([(0, 27), (7, 66), (0, 56)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 56}), lambda: ref.update({1: 56}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 61), lambda: ref.__setitem__(6, 61), 'm[6] = 61')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6, None), lambda: ref.pop(6, None), 'pop(6, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(6, 95), lambda: ref.setdefault(6, 95), 'setdefault(6, 95)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {6, 1}) == set(ref.keys() & {6, 1}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 64), lambda: ref.__setitem__(5, 64), 'm[5] = 64')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(6, 4), lambda: ref.setdefault(6, 4), 'setdefault(6, 4)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_02():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.__setitem__(7, 42), lambda: ref.__setitem__(7, 42), 'm[7] = 42')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 7), lambda: ref.__setitem__(2, 7), 'm[2] = 7')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(0), lambda: ref.get(0), 'get(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(7, 81), (0, 86), (5, 29)]), lambda: ref.update([(7, 81), (0, 86), (5, 29)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 1), lambda: ref.setdefault(5, 1), 'setdefault(5, 1)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 29, 1: 44}), lambda: ref.update({5: 29, 1: 44}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 18), (1, 31)]), lambda: ref.update([(4, 18), (1, 31)]), 'update(list)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(5), lambda: _bis(sorted(ref, key=None), None, 5, 'left'), 'bisect_left(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 9), lambda: ref.__setitem__(6, 9), 'm[6] = 9')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 76, 0: 20}), lambda: ref.update({1: 76, 0: 20}), 'update')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(5), lambda: ref.get(5), 'get(5)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5, None), lambda: ref.pop(5, None), 'pop(5, None)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(5), lambda: _bis(sorted(ref, key=None), None, 5, 'left'), 'bisect_left(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6, None), lambda: ref.pop(6, None), 'pop(6, None)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 85), lambda: ref.__setitem__(4, 85), 'm[4] = 85')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({0: 84, 6: 23, 3: 69}), lambda: ref.update({0: 84, 6: 23, 3: 69}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[3], lambda: ref[3], 'm[3]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(6), lambda: ref.get(6), 'get(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(2), lambda: ref.__delitem__(2), 'del m[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 39), lambda: ref.__setitem__(4, 39), 'm[4] = 39')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6, None), lambda: ref.pop(6, None), 'pop(6, None)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(3), lambda: ref.get(3), 'get(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 30), lambda: ref.__setitem__(4, 30), 'm[4] = 30')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(3, 70), lambda: ref.setdefault(3, 70), 'setdefault(3, 70)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {5, 0}) == set(ref.keys() & {5, 0}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 23), lambda: ref.__setitem__(2, 23), 'm[2] = 23')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 41), lambda: ref.__setitem__(6, 41), 'm[6] = 41')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 63), lambda: ref.__setitem__(2, 63), 'm[2] = 63')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 5), lambda: ref.__setitem__(4, 5), 'm[4] = 5')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 16), lambda: ref.__setitem__(3, 16), 'm[3] = 16')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0), lambda: ref.pop(0), 'pop(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 75), lambda: ref.__setitem__(4, 75), 'm[4] = 75')
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 81), lambda: ref.__setitem__(5, 81), 'm[5] = 81')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 21), lambda: ref.__setitem__(0, 21), 'm[0] = 21')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(1), lambda: ref.__delitem__(1), 'del m[1]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(1), lambda: _bis(sorted(ref, key=None), None, 1, 'right'), 'bisect_right(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(1), lambda: ref.__delitem__(1), 'del m[1]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(3), lambda: ref.__delitem__(3), 'del m[3]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 71), lambda: ref.__setitem__(6, 71), 'm[6] = 71')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(3, 76), lambda: ref.setdefault(3, 76), 'setdefault(3, 76)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(3), lambda: _bis(sorted(ref, key=None), None, 3, 'right'), 'bisect_right(3)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 7), lambda: ref.__setitem__(5, 7), 'm[5] = 7')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 23), lambda: ref.__setitem__(0, 23), 'm[0] = 23')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(7, 8), lambda: ref.setdefault(7, 8), 'setdefault(7, 8)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 60), lambda: ref.__setitem__(5, 60), 'm[5] = 60')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 89), lambda: ref.__setitem__(2, 89), 'm[2] = 89')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 90), lambda: ref.__setitem__(2, 90), 'm[2] = 90')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 33), lambda: ref.__setitem__(1, 33), 'm[1] = 33')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 85), lambda: ref.__setitem__(0, 85), 'm[0] = 85')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(5), lambda: _bis(sorted(ref, key=None), None, 5, 'left'), 'bisect_left(5)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_03():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[7], lambda: ref[7], 'm[7]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 44), lambda: ref.__setitem__(3, 44), 'm[3] = 44')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 11), lambda: ref.setdefault(5, 11), 'setdefault(5, 11)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 20), (3, 6), (3, 75)]), lambda: ref.update([(0, 20), (3, 6), (3, 75)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(3, 71), lambda: ref.setdefault(3, 71), 'setdefault(3, 71)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 32), lambda: ref.__setitem__(3, 32), 'm[3] = 32')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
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
    _same(lambda: m.setdefault(5, 22), lambda: ref.setdefault(5, 22), 'setdefault(5, 22)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 11), lambda: ref.__setitem__(6, 11), 'm[6] = 11')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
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
    _same(lambda: m.setdefault(2, 34), lambda: ref.setdefault(2, 34), 'setdefault(2, 34)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[2], lambda: ref[2], 'm[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 13), lambda: ref.__setitem__(0, 13), 'm[0] = 13')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1, None), lambda: ref.pop(1, None), 'pop(1, None)')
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
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 51), lambda: ref.__setitem__(0, 51), 'm[0] = 51')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 30), lambda: ref.__setitem__(0, 30), 'm[0] = 30')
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
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 0), lambda: ref.__setitem__(6, 0), 'm[6] = 0')
    _check_map(m, ref, None, True, range(8))
    assert (4 in m) == (4 in ref), '4 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4, None), lambda: ref.pop(4, None), 'pop(4, None)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 25), lambda: ref.__setitem__(2, 25), 'm[2] = 25')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[3], lambda: ref[3], 'm[3]')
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

def test_contract_sortedkeylist_15():
    s = sortedcontainers.SortedKeyList()
    ref = []
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(5, 5)), lambda: ref[5:5], 'islice(5, 5)')
        _same(lambda: list(s.islice(5, 5, reverse=True)), lambda: ref[5:5][::-1], 'islice(5, 5, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [3, 7], lambda: ref == [3, 7], 's == [3, 7]')
    _same(lambda: s != [3, 7], lambda: ref != [3, 7], 's != [3, 7]')
    _same(lambda: s < [3, 7], lambda: ref < [3, 7], 's < [3, 7]')
    _same(lambda: s <= [3, 7], lambda: ref <= [3, 7], 's <= [3, 7]')
    _same(lambda: s > [3, 7], lambda: ref > [3, 7], 's > [3, 7]')
    _same(lambda: s >= [3, 7], lambda: ref >= [3, 7], 's >= [3, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(37, 2653)), lambda: _ins(ref, None, *range(37, 2653)), 'update(range(37, 2653))')
    for _a in range(581, 2655, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 454)), lambda: [v for v in ref if _a <= v <= _a + 454], f'irange({_a}, {_a + 454})')
            _same(lambda: list(s.irange(_a, _a + 454, (False, False))), lambda: [v for v in ref if _a < v < _a + 454], f'irange({_a}, {_a + 454}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 454, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 454][::-1], f'irange({_a}, {_a + 454}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(5, 4)), lambda: ref.__delitem__(slice(5, 4)), 'del s[5:4]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [5, 7], lambda: ref == [5, 7], 's == [5, 7]')
    _same(lambda: s != [5, 7], lambda: ref != [5, 7], 's != [5, 7]')
    _same(lambda: s < [5, 7], lambda: ref < [5, 7], 's < [5, 7]')
    _same(lambda: s <= [5, 7], lambda: ref <= [5, 7], 's <= [5, 7]')
    _same(lambda: s > [5, 7], lambda: ref > [5, 7], 's > [5, 7]')
    _same(lambda: s >= [5, 7], lambda: ref >= [5, 7], 's >= [5, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-3, 1)), lambda: ref.__delitem__(slice(-3, 1)), 'del s[-3:1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(0), lambda: _disc(ref, 0), 'discard(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(15, 1815)), lambda: _ins(ref, None, *range(15, 1815)), 'update(range(15, 1815))')
    for _v in range(17, 1817, 7):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, -2932, -36), lambda: ref.index(_v, -2932, -36), f'index({_v}, -2932, -36)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(0, 0)), lambda: ref.__delitem__(slice(0, 0)), 'del s[0:0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(4), lambda: ref.__delitem__(4), 'del s[4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(1), lambda: ref.__delitem__(1), 'del s[1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(1), lambda: ref.__delitem__(1), 'del s[1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([4, 7, 0]) is s, lambda: _ins(ref, None, *[4, 7, 0]) is None, 's += [4, 7, 0]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(3, -5, 2), lambda: ref.index(3, -5, 2), 'index(3, -5, 2)')
        _same(lambda: s.index(3, -5), lambda: ref.index(3, -5), 'index(3, -5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(0), lambda: _disc(ref, 0), 'discard(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([6, 1, 7]) is s, lambda: _ins(ref, None, *[6, 1, 7]) is None, 's += [6, 1, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(29, 2265)), lambda: _ins(ref, None, *range(29, 2265)), 'update(range(29, 2265))')
    for _v in range(30, 2267, 7):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(1, -2)), lambda: ref.__delitem__(slice(1, -2)), 'del s[1:-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [6]), lambda: _sorted(ref + [6], None), 's + [6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(0), lambda: _disc(ref, 0), 'discard(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([4, 5]), lambda: _ins(ref, None, *[4, 5]), 'update([4, 5])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(0), lambda: ref.pop(0), 'pop(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(33, 1909)), lambda: _ins(ref, None, *range(33, 1909)), 'update(range(33, 1909))')
    for _a in range(240, 1911, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 194)), lambda: [v for v in ref if _a <= v <= _a + 194], f'irange({_a}, {_a + 194})')
            _same(lambda: list(s.irange(_a, _a + 194, (False, False))), lambda: [v for v in ref if _a < v < _a + 194], f'irange({_a}, {_a + 194}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 194, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 194][::-1], f'irange({_a}, {_a + 194}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(1, 5)), lambda: ref[1:5], 'islice(1, 5)')
        _same(lambda: list(s.islice(1, 5, reverse=True)), lambda: ref[1:5][::-1], 'islice(1, 5, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(14, 2514)), lambda: _ins(ref, None, *range(14, 2514)), 'update(range(14, 2514))')
    for _a in range(877, 2516, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 551)), lambda: [v for v in ref if _a <= v <= _a + 551], f'irange({_a}, {_a + 551})')
            _same(lambda: list(s.irange(_a, _a + 551, (False, False))), lambda: [v for v in ref if _a < v < _a + 551], f'irange({_a}, {_a + 551}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 551, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 551][::-1], f'irange({_a}, {_a + 551}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-5, 4)), lambda: ref.__delitem__(slice(-5, 4)), 'del s[-5:4]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(7), lambda: _disc(ref, 7), 'discard(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(3), lambda: _disc(ref, 3), 'discard(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(5), lambda: _ins(ref, None, 5), 'add(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(0, -2)), lambda: ref.__delitem__(slice(0, -2)), 'del s[0:-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(1), lambda: ref.__delitem__(1), 'del s[1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2, 0]), lambda: _ins(ref, None, *[2, 0]), 'update([2, 0])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(4), lambda: _disc(ref, 4), 'discard(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(4), lambda: _rem(ref, 4), 'remove(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [6]), lambda: _sorted(ref + [6], None), 's + [6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([2, 2]) is s, lambda: _ins(ref, None, *[2, 2]) is None, 's += [2, 2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-2), lambda: ref.__delitem__(-2), 'del s[-2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(20, 1626)), lambda: _ins(ref, None, *range(20, 1626)), 'update(range(20, 1626))')
    for _v in range(20, 1628, 1):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(1), lambda: ref.__delitem__(1), 'del s[1]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(2, -5, -5), lambda: ref.index(2, -5, -5), 'index(2, -5, -5)')
        _same(lambda: s.index(2, -5), lambda: ref.index(2, -5), 'index(2, -5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-1), lambda: ref.pop(-1), 'pop(-1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(41, 2014)), lambda: _ins(ref, None, *range(41, 2014)), 'update(range(41, 2014))')
    for _a in range(142, 2016, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 978)), lambda: [v for v in ref if _a <= v <= _a + 978], f'irange({_a}, {_a + 978})')
            _same(lambda: list(s.irange(_a, _a + 978, (False, False))), lambda: [v for v in ref if _a < v < _a + 978], f'irange({_a}, {_a + 978}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 978, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 978][::-1], f'irange({_a}, {_a + 978}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(5, 2)), lambda: ref[5:2], 'islice(5, 2)')
        _same(lambda: list(s.islice(5, 2, reverse=True)), lambda: ref[5:2][::-1], 'islice(5, 2, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([5, 6, 1]), lambda: _ins(ref, None, *[5, 6, 1]), 'update([5, 6, 1])')
    _check_seq(s, ref, None, range(8))
