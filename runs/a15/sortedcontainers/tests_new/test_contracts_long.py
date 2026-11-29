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
_CRASH = ('TypeError', 'AttributeError', 'NameError', 'UnboundLocalError')

def _no_crash(f, what):
    o = _outcome(f)
    assert not (o[0] == 'raises' and o[1] in _CRASH), f'{what} raised {o[1]}'
    return o
_SELF = []

def _self_check(obj):
    for n in _SELF:
        f = getattr(obj, n, None)
        if callable(f):
            f()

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

def test_contract_sorteddict_00():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.setdefault(4, 57), lambda: ref.setdefault(4, 57), 'setdefault(4, 57)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({7: 29, 1: 26, 3: 10}), lambda: ref.update({7: 29, 1: 26, 3: 10}), 'update')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(7, 39), lambda: ref.setdefault(7, 39), 'setdefault(7, 39)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(0, 75), lambda: ref.setdefault(0, 75), 'setdefault(0, 75)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(1, 90), (0, 72), (6, 50)]), lambda: ref.update([(1, 90), (0, 72), (6, 50)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 31), lambda: ref.__setitem__(0, 31), 'm[0] = 31')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 46), lambda: ref.__setitem__(6, 46), 'm[6] = 46')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1, None), lambda: ref.pop(1, None), 'pop(1, None)')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5, None), lambda: ref.pop(5, None), 'pop(5, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 20}), lambda: ref.update({2: 20}), 'update')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 27), (2, 58)]), lambda: ref.update([(5, 27), (2, 58)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 53), (5, 96)]), lambda: ref.update([(4, 53), (5, 96)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(6, 15), (7, 41), (1, 80)]), lambda: ref.update([(6, 15), (7, 41), (1, 80)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(3), lambda: _bis(sorted(ref, key=None), None, 3, 'right'), 'bisect_right(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 41), lambda: ref.__setitem__(4, 41), 'm[4] = 41')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(2, 45), (2, 19)]), lambda: ref.update([(2, 45), (2, 19)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(1, 69), lambda: ref.setdefault(1, 69), 'setdefault(1, 69)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 77), lambda: ref.setdefault(5, 77), 'setdefault(5, 77)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(5), lambda: _bis(sorted(ref, key=None), None, 5, 'left'), 'bisect_left(5)')
    _check_map(m, ref, None, True, range(8))
    assert (3 in m) == (3 in ref), '3 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(3, 59), (7, 92), (0, 57)]), lambda: ref.update([(3, 59), (7, 92), (0, 57)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 9), lambda: ref.__setitem__(4, 9), 'm[4] = 9')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 23), lambda: ref.__setitem__(0, 23), 'm[0] = 23')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 47), lambda: ref.__setitem__(3, 47), 'm[3] = 47')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(4, 73), lambda: ref.setdefault(4, 73), 'setdefault(4, 73)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(5), lambda: ref.get(5), 'get(5)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(6), lambda: ref.get(6), 'get(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 36), lambda: ref.__setitem__(4, 36), 'm[4] = 36')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(3), lambda: ref.get(3), 'get(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(2), lambda: ref.get(2), 'get(2)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 68), lambda: ref.__setitem__(4, 68), 'm[4] = 68')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(4), lambda: ref.get(4), 'get(4)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(1), lambda: ref.get(1), 'get(1)')
    _check_map(m, ref, None, True, range(8))
    assert (4 in m) == (4 in ref), '4 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(2), lambda: ref.get(2), 'get(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(3), lambda: _bis(sorted(ref, key=None), None, 3, 'right'), 'bisect_right(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(0, 36), lambda: ref.setdefault(0, 36), 'setdefault(0, 36)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 85), lambda: ref.__setitem__(7, 85), 'm[7] = 85')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 21), lambda: ref.__setitem__(3, 21), 'm[3] = 21')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(6, 55)]), lambda: ref.update([(6, 55)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 94), lambda: ref.__setitem__(6, 94), 'm[6] = 94')
    _check_map(m, ref, None, True, range(8))
    assert (5 in m) == (5 in ref), '5 in m'
    _check_map(m, ref, None, True, range(8))
    assert (7 in m) == (7 in ref), '7 in m'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 56, 7: 44}), lambda: ref.update({5: 56, 7: 44}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 60), lambda: ref.__setitem__(0, 60), 'm[0] = 60')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1, None), lambda: ref.pop(1, None), 'pop(1, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 80), lambda: ref.__setitem__(6, 80), 'm[6] = 80')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_01():
    m = sortedcontainers.SortedDict()
    ref = {}
    assert (4 in m) == (4 in ref), '4 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    assert (7 in m) == (7 in ref), '7 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 80)]), lambda: ref.update([(5, 80)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 2), lambda: ref.__setitem__(0, 2), 'm[0] = 2')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 21), lambda: ref.__setitem__(4, 21), 'm[4] = 21')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 8), lambda: ref.__setitem__(3, 8), 'm[3] = 8')
    _check_map(m, ref, None, True, range(8))
    assert (2 in m) == (2 in ref), '2 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({4: 10}), lambda: ref.update({4: 10}), 'update')
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({0: 15}), lambda: ref.update({0: 15}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 49), lambda: ref.__setitem__(5, 49), 'm[5] = 49')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 88), lambda: ref.__setitem__(7, 88), 'm[7] = 88')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(7, 29), (7, 69), (5, 49)]), lambda: ref.update([(7, 29), (7, 69), (5, 49)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 75, 2: 78}), lambda: ref.update({1: 75, 2: 78}), 'update')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(1), lambda: _bis(sorted(ref, key=None), None, 1, 'right'), 'bisect_right(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(0), lambda: ref.__delitem__(0), 'del m[0]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 0), lambda: ref.__setitem__(4, 0), 'm[4] = 0')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(7, 35), (5, 50), (3, 5)]), lambda: ref.update([(7, 35), (5, 50), (3, 5)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 84), lambda: ref.__setitem__(4, 84), 'm[4] = 84')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(7, 13), lambda: ref.setdefault(7, 13), 'setdefault(7, 13)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(1, 59), lambda: ref.setdefault(1, 59), 'setdefault(1, 59)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(0, 52), lambda: ref.setdefault(0, 52), 'setdefault(0, 52)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1, None), lambda: ref.pop(1, None), 'pop(1, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 21), lambda: ref.__setitem__(3, 21), 'm[3] = 21')
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[2], lambda: ref[2], 'm[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(2), lambda: ref.__delitem__(2), 'del m[2]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 82), lambda: ref.__setitem__(2, 82), 'm[2] = 82')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 47), lambda: ref.__setitem__(2, 47), 'm[2] = 47')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 50), lambda: ref.__setitem__(0, 50), 'm[0] = 50')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {6, 1}) == set(ref.keys() & {6, 1}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {2, 5}) == set(ref.keys() & {2, 5}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 23), lambda: ref.__setitem__(1, 23), 'm[1] = 23')
    _check_map(m, ref, None, True, range(8))
    assert (5 in m) == (5 in ref), '5 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(1), lambda: ref.__delitem__(1), 'del m[1]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(0), lambda: ref.get(0), 'get(0)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 73, 6: 72}), lambda: ref.update({1: 73, 6: 72}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 45), lambda: ref.setdefault(5, 45), 'setdefault(5, 45)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 11), lambda: ref.__setitem__(5, 11), 'm[5] = 11')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    assert (5 in m) == (5 in ref), '5 in m'
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(1), lambda: _bis(sorted(ref, key=None), None, 1, 'right'), 'bisect_right(1)')
    _check_map(m, ref, None, True, range(8))
    assert (0 in m) == (0 in ref), '0 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 31), lambda: ref.__setitem__(7, 31), 'm[7] = 31')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {4, 7}) == set(ref.keys() & {4, 7}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 72), (1, 67), (1, 89)]), lambda: ref.update([(4, 72), (1, 67), (1, 89)]), 'update(list)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 48, 5: 20}), lambda: ref.update({2: 48, 5: 20}), 'update')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 17}), lambda: ref.update({5: 17}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7), lambda: ref.pop(7), 'pop(7)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 62), lambda: ref.__setitem__(4, 62), 'm[4] = 62')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(2, 87)]), lambda: ref.update([(2, 87)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 78), (5, 87), (0, 54)]), lambda: ref.update([(5, 78), (5, 87), (0, 54)]), 'update(list)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(1), lambda: _bis(sorted(ref, key=None), None, 1, 'right'), 'bisect_right(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(3, 34), lambda: ref.setdefault(3, 34), 'setdefault(3, 34)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(3), lambda: ref.__delitem__(3), 'del m[3]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {4, 7}) == set(ref.keys() & {4, 7}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 53), lambda: ref.__setitem__(7, 53), 'm[7] = 53')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 32), lambda: ref.setdefault(5, 32), 'setdefault(5, 32)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 35, 4: 19}), lambda: ref.update({5: 35, 4: 19}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 19), lambda: ref.__setitem__(1, 19), 'm[1] = 19')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 82), lambda: ref.setdefault(5, 82), 'setdefault(5, 82)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({3: 49}), lambda: ref.update({3: 49}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(0, 43), lambda: ref.setdefault(0, 43), 'setdefault(0, 43)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6), lambda: ref.pop(6), 'pop(6)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(7, 44), (2, 37), (2, 94)]), lambda: ref.update([(7, 44), (2, 37), (2, 94)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(2), lambda: ref.__delitem__(2), 'del m[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({6: 30, 2: 55, 3: 98}), lambda: ref.update({6: 30, 2: 55, 3: 98}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 10), lambda: ref.setdefault(2, 10), 'setdefault(2, 10)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({3: 63}), lambda: ref.update({3: 63}), 'update')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(2), lambda: ref.__delitem__(2), 'del m[2]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(5), lambda: ref.get(5), 'get(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 52, 6: 34, 1: 2}), lambda: ref.update({5: 52, 6: 34, 1: 2}), 'update')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 71), (0, 89), (1, 61)]), lambda: ref.update([(4, 71), (0, 89), (1, 61)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(1, 72), lambda: ref.setdefault(1, 72), 'setdefault(1, 72)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_02():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.update({5: 72, 7: 28, 2: 12}), lambda: ref.update({5: 72, 7: 28, 2: 12}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(1, 86)]), lambda: ref.update([(1, 86)]), 'update(list)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({3: 12, 0: 61, 7: 67}), lambda: ref.update({3: 12, 0: 61, 7: 67}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(0), lambda: ref.get(0), 'get(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 24), lambda: ref.__setitem__(7, 24), 'm[7] = 24')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(4), lambda: ref.get(4), 'get(4)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(4), lambda: _bis(sorted(ref, key=None), None, 4, 'right'), 'bisect_right(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 18), lambda: ref.__setitem__(2, 18), 'm[2] = 18')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(0, 70), lambda: ref.setdefault(0, 70), 'setdefault(0, 70)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {5, 0}) == set(ref.keys() & {5, 0}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1, None), lambda: ref.pop(1, None), 'pop(1, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 84), lambda: ref.__setitem__(0, 84), 'm[0] = 84')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(4), lambda: ref.__delitem__(4), 'del m[4]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[3], lambda: ref[3], 'm[3]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(1, 79), (2, 65), (0, 39)]), lambda: ref.update([(1, 79), (2, 65), (0, 39)]), 'update(list)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(7, None), lambda: ref.pop(7, None), 'pop(7, None)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
    _check_map(m, ref, None, True, range(8))
    assert (4 in m) == (4 in ref), '4 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(1, 29), lambda: ref.setdefault(1, 29), 'setdefault(1, 29)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(0), lambda: ref.__delitem__(0), 'del m[0]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(3, 94), lambda: ref.setdefault(3, 94), 'setdefault(3, 94)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 64), (2, 79)]), lambda: ref.update([(0, 64), (2, 79)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 96), lambda: ref.__setitem__(3, 96), 'm[3] = 96')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4, None), lambda: ref.pop(4, None), 'pop(4, None)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 98), lambda: ref.__setitem__(1, 98), 'm[1] = 98')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({3: 13, 0: 61, 1: 97}), lambda: ref.update({3: 13, 0: 61, 1: 97}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(7), lambda: ref.__delitem__(7), 'del m[7]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[6], lambda: ref[6], 'm[6]')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 34), lambda: ref.__setitem__(5, 34), 'm[5] = 34')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {7, 2}) == set(ref.keys() & {7, 2}), 'keys() &'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {0, 3}) == set(ref.keys() & {0, 3}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 23), lambda: ref.__setitem__(2, 23), 'm[2] = 23')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({3: 91}), lambda: ref.update({3: 91}), 'update')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 99), lambda: ref.__setitem__(6, 99), 'm[6] = 99')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(1), lambda: ref.pop(1), 'pop(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(5), lambda: sorted(ref, key=None).index(5), 'index(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0), lambda: ref.pop(0), 'pop(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {4, 7}) == set(ref.keys() & {4, 7}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 20), lambda: ref.__setitem__(2, 20), 'm[2] = 20')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(2, 85), (6, 33), (0, 82)]), lambda: ref.update([(2, 85), (6, 33), (0, 82)]), 'update(list)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 52), lambda: ref.__setitem__(7, 52), 'm[7] = 52')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(7), lambda: ref.get(7), 'get(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 84), lambda: ref.__setitem__(7, 84), 'm[7] = 84')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(7), lambda: _bis(sorted(ref, key=None), None, 7, 'right'), 'bisect_right(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 16), lambda: ref.setdefault(2, 16), 'setdefault(2, 16)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(1), lambda: _bis(sorted(ref, key=None), None, 1, 'right'), 'bisect_right(1)')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(0), lambda: ref.get(0), 'get(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 29), lambda: ref.__setitem__(4, 29), 'm[4] = 29')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0, None), lambda: ref.pop(0, None), 'pop(0, None)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {6, 1}) == set(ref.keys() & {6, 1}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(1), lambda: ref.get(1), 'get(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 37), lambda: ref.setdefault(2, 37), 'setdefault(2, 37)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(1), lambda: ref.__delitem__(1), 'del m[1]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 53), (6, 79), (4, 5)]), lambda: ref.update([(0, 53), (6, 79), (4, 5)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(0), lambda: sorted(ref, key=None).index(0), 'index(0)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(1, 43), lambda: ref.setdefault(1, 43), 'setdefault(1, 43)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0, None), lambda: ref.pop(0, None), 'pop(0, None)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {4, 7}) == set(ref.keys() & {4, 7}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(1), lambda: ref.get(1), 'get(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({7: 12, 3: 69}), lambda: ref.update({7: 12, 3: 69}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(4, 6), lambda: ref.setdefault(4, 6), 'setdefault(4, 6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 66), lambda: ref.__setitem__(7, 66), 'm[7] = 66')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    assert (2 in m) == (2 in ref), '2 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[1], lambda: ref[1], 'm[1]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 3), lambda: ref.__setitem__(6, 3), 'm[6] = 3')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(7, 48), lambda: ref.__setitem__(7, 48), 'm[7] = 48')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(7), lambda: _bis(sorted(ref, key=None), None, 7, 'left'), 'bisect_left(7)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {2, 5}) == set(ref.keys() & {2, 5}), 'keys() &'
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 98), (4, 69), (4, 45)]), lambda: ref.update([(4, 98), (4, 69), (4, 45)]), 'update(list)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 59), lambda: ref.__setitem__(4, 59), 'm[4] = 59')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_03():
    m = sortedcontainers.SortedDict()
    ref = {}
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 42, 3: 81}), lambda: ref.update({2: 42, 3: 81}), 'update')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    assert (5 in m) == (5 in ref), '5 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(6), lambda: ref.get(6), 'get(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(0), lambda: ref.get(0), 'get(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({0: 42, 5: 81, 2: 59}), lambda: ref.update({0: 42, 5: 81, 2: 59}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({7: 26, 5: 79, 2: 49}), lambda: ref.update({7: 26, 5: 79, 2: 49}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6, None), lambda: ref.pop(6, None), 'pop(6, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 79), lambda: ref.__setitem__(2, 79), 'm[2] = 79')
    _check_map(m, ref, None, True, range(8))
    assert (6 in m) == (6 in ref), '6 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 80, 1: 8}), lambda: ref.update({5: 80, 1: 8}), 'update')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(2), lambda: ref.get(2), 'get(2)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 56), lambda: ref.__setitem__(3, 56), 'm[3] = 56')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({1: 70, 5: 5, 6: 97}), lambda: ref.update({1: 70, 5: 5, 6: 97}), 'update')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 24), (7, 91)]), lambda: ref.update([(4, 24), (7, 91)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(6), lambda: ref.get(6), 'get(6)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 84), (6, 14)]), lambda: ref.update([(5, 84), (6, 14)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({7: 44, 0: 34}), lambda: ref.update({7: 44, 0: 34}), 'update')
    if hasattr(m, 'index'):
        _same(lambda: m.index(3), lambda: sorted(ref, key=None).index(3), 'index(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(2, 75), (2, 32), (3, 5)]), lambda: ref.update([(2, 75), (2, 32), (3, 5)]), 'update(list)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(5, 25), (3, 53)]), lambda: ref.update([(5, 25), (3, 53)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(2, 48)]), lambda: ref.update([(2, 48)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(0, 59), (5, 93)]), lambda: ref.update([(0, 59), (5, 93)]), 'update(list)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 60), lambda: ref.__setitem__(6, 60), 'm[6] = 60')
    if hasattr(m, 'index'):
        _same(lambda: m.index(6), lambda: sorted(ref, key=None).index(6), 'index(6)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(1, 3), lambda: ref.__setitem__(1, 3), 'm[1] = 3')
    if hasattr(m, 'index'):
        _same(lambda: m.index(1), lambda: sorted(ref, key=None).index(1), 'index(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({5: 28, 0: 26}), lambda: ref.update({5: 28, 0: 26}), 'update')
    if hasattr(m, 'index'):
        _same(lambda: m.index(2), lambda: sorted(ref, key=None).index(2), 'index(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(3, None), lambda: ref.pop(3, None), 'pop(3, None)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2), lambda: ref.pop(2), 'pop(2)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(2), lambda: _bis(sorted(ref, key=None), None, 2, 'right'), 'bisect_right(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(0), lambda: ref.pop(0), 'pop(0)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(0), lambda: sorted(ref, key=None).index(0), 'index(0)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {7, 2}) == set(ref.keys() & {7, 2}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(6), lambda: _bis(sorted(ref, key=None), None, 6, 'left'), 'bisect_left(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(5), lambda: ref.pop(5), 'pop(5)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[0], lambda: ref[0], 'm[0]')
    _check_map(m, ref, None, True, range(8))
    assert (1 in m) == (1 in ref), '1 in m'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(6, 41), lambda: ref.__setitem__(6, 41), 'm[6] = 41')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[5], lambda: ref[5], 'm[5]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(2, 86), lambda: ref.__setitem__(2, 86), 'm[2] = 86')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(6), lambda: ref.__delitem__(6), 'del m[6]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'index'):
        _same(lambda: m.index(7), lambda: sorted(ref, key=None).index(7), 'index(7)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 82), lambda: ref.__setitem__(0, 82), 'm[0] = 82')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(5), lambda: ref.__delitem__(5), 'del m[5]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(5), lambda: _bis(sorted(ref, key=None), None, 5, 'right'), 'bisect_right(5)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {3, 6}) == set(ref.keys() & {3, 6}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({7: 65, 2: 48, 4: 74}), lambda: ref.update({7: 65, 2: 48, 4: 74}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 24), lambda: ref.__setitem__(0, 24), 'm[0] = 24')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(3), lambda: ref.__delitem__(3), 'del m[3]')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(3), lambda: _bis(sorted(ref, key=None), None, 3, 'right'), 'bisect_right(3)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {4, 7}) == set(ref.keys() & {4, 7}), 'keys() &'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(2), lambda: ref.__delitem__(2), 'del m[2]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    assert set(m.keys() & {1, 4}) == set(ref.keys() & {1, 4}), 'keys() &'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(5, 77), lambda: ref.setdefault(5, 77), 'setdefault(5, 77)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(7, 0), lambda: ref.setdefault(7, 0), 'setdefault(7, 0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__delitem__(3), lambda: ref.__delitem__(3), 'del m[3]')
    _check_map(m, ref, None, True, range(8))
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.get(4), lambda: ref.get(4), 'get(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(0, 18), lambda: ref.__setitem__(0, 18), 'm[0] = 18')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(0), lambda: _bis(sorted(ref, key=None), None, 0, 'right'), 'bisect_right(0)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(7, 78), lambda: ref.setdefault(7, 78), 'setdefault(7, 78)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(2, 1), lambda: ref.setdefault(2, 1), 'setdefault(2, 1)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(2), lambda: _bis(sorted(ref, key=None), None, 2, 'left'), 'bisect_left(2)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.setdefault(0, 15), lambda: ref.setdefault(0, 15), 'setdefault(0, 15)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(6), lambda: ref.pop(6), 'pop(6)')
    if hasattr(m, 'bisect_right'):
        _same(lambda: m.bisect_right(6), lambda: _bis(sorted(ref, key=None), None, 6, 'right'), 'bisect_right(6)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(3, 86), lambda: ref.__setitem__(3, 86), 'm[3] = 86')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(4, 7)]), lambda: ref.update([(4, 7)]), 'update(list)')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(1), lambda: _bis(sorted(ref, key=None), None, 1, 'left'), 'bisect_left(1)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update([(3, 63), (2, 84), (7, 70)]), lambda: ref.update([(3, 63), (2, 84), (7, 70)]), 'update(list)')
    if hasattr(m, 'index'):
        _same(lambda: m.index(4), lambda: sorted(ref, key=None).index(4), 'index(4)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.pop(2, None), lambda: ref.pop(2, None), 'pop(2, None)')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(4, 5), lambda: ref.__setitem__(4, 5), 'm[4] = 5')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.update({2: 44, 7: 96, 4: 69}), lambda: ref.update({2: 44, 7: 96, 4: 69}), 'update')
    _check_map(m, ref, None, True, range(8))
    _same(lambda: m.__setitem__(5, 24), lambda: ref.__setitem__(5, 24), 'm[5] = 24')
    _check_map(m, ref, None, True, range(8))

def test_contract_sortedkeylist_29():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.update([2, 0, 2]), lambda: _ins(ref, None, *[2, 0, 2]), 'update([2, 0, 2])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(8, 1781)), lambda: _ins(ref, None, *range(8, 1781)), 'update(range(8, 1781))')
    for _a in range(695, 1783, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 621)), lambda: [v for v in ref if _a <= v <= _a + 621], f'irange({_a}, {_a + 621})')
            _same(lambda: list(s.irange(_a, _a + 621, (False, False))), lambda: [v for v in ref if _a < v < _a + 621], f'irange({_a}, {_a + 621}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 621, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 621][::-1], f'irange({_a}, {_a + 621}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2, 3, 4], lambda: ref == [2, 3, 4], 's == [2, 3, 4]')
    _same(lambda: s != [2, 3, 4], lambda: ref != [2, 3, 4], 's != [2, 3, 4]')
    _same(lambda: s < [2, 3, 4], lambda: ref < [2, 3, 4], 's < [2, 3, 4]')
    _same(lambda: s <= [2, 3, 4], lambda: ref <= [2, 3, 4], 's <= [2, 3, 4]')
    _same(lambda: s > [2, 3, 4], lambda: ref > [2, 3, 4], 's > [2, 3, 4]')
    _same(lambda: s >= [2, 3, 4], lambda: ref >= [2, 3, 4], 's >= [2, 3, 4]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(6, -1, -3), lambda: ref.index(6, -1, -3), 'index(6, -1, -3)')
        _same(lambda: s.index(6, -1), lambda: ref.index(6, -1), 'index(6, -1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(2), lambda: ref.__delitem__(2), 'del s[2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(2, -5)), lambda: ref.__delitem__(slice(2, -5)), 'del s[2:-5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [6, 2]), lambda: _sorted(ref + [6, 2], None), 's + [6, 2]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(3, 1)), lambda: ref[3:1], 'islice(3, 1)')
        _same(lambda: list(s.islice(3, 1, reverse=True)), lambda: ref[3:1][::-1], 'islice(3, 1, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([0, 0, 3]), lambda: _ins(ref, None, *[0, 0, 3]), 'update([0, 0, 3])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([6]) is s, lambda: _ins(ref, None, *[6]) is None, 's += [6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(11, 2499)), lambda: _ins(ref, None, *range(11, 2499)), 'update(range(11, 2499))')
    for _v in range(17, 2501, 7):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(1, -3, -5), lambda: ref.index(1, -3, -5), 'index(1, -3, -5)')
        _same(lambda: s.index(1, -3), lambda: ref.index(1, -3), 'index(1, -3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-5), lambda: ref.__delitem__(-5), 'del s[-5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3, 4]), lambda: _sorted(ref + [3, 4], None), 's + [3, 4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-6), lambda: ref.pop(-6), 'pop(-6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(3), lambda: ref.__delitem__(3), 'del s[3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-1), lambda: ref.pop(-1), 'pop(-1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([3, 7]) is s, lambda: _ins(ref, None, *[3, 7]) is None, 's += [3, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(39, 1935)), lambda: _ins(ref, None, *range(39, 1935)), 'update(range(39, 1935))')
    for _v in range(39, 1937, 1):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([5, 6, 5]), lambda: _ins(ref, None, *[5, 6, 5]), 'update([5, 6, 5])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([1]) is s, lambda: _ins(ref, None, *[1]) is None, 's += [1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([0, 2, 3]), lambda: _ins(ref, None, *[0, 2, 3]), 'update([0, 2, 3])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2, 7]), lambda: _ins(ref, None, *[2, 7]), 'update([2, 7])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(3), lambda: _disc(ref, 3), 'discard(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(1), lambda: _disc(ref, 1), 'discard(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(1), lambda: _disc(ref, 1), 'discard(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([0, 3]), lambda: _ins(ref, None, *[0, 3]), 'update([0, 3])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([7]), lambda: _ins(ref, None, *[7]), 'update([7])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(3, -4, 6), lambda: ref.index(3, -4, 6), 'index(3, -4, 6)')
        _same(lambda: s.index(3, -4), lambda: ref.index(3, -4), 'index(3, -4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(3), lambda: ref.pop(3), 'pop(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(7, 1863)), lambda: _ins(ref, None, *range(7, 1863)), 'update(range(7, 1863))')
    for _v in range(7, 1865, 1):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, 479, -875), lambda: ref.index(_v, 479, -875), f'index({_v}, 479, -875)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(47, 1892)), lambda: _ins(ref, None, *range(47, 1892)), 'update(range(47, 1892))')
    for _v in range(47, 1894, 1):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-6), lambda: ref.__delitem__(-6), 'del s[-6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [7, 5, 6]), lambda: _sorted(ref + [7, 5, 6], None), 's + [7, 5, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(2), lambda: _rem(ref, 2), 'remove(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(3), lambda: ref.__delitem__(3), 'del s[3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3, 7, 2]), lambda: _sorted(ref + [3, 7, 2], None), 's + [3, 7, 2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [4, 0, 0]), lambda: _sorted(ref + [4, 0, 0], None), 's + [4, 0, 0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [5, 6]), lambda: _sorted(ref + [5, 6], None), 's + [5, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(3), lambda: _rem(ref, 3), 'remove(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2, 4], lambda: ref == [2, 4], 's == [2, 4]')
    _same(lambda: s != [2, 4], lambda: ref != [2, 4], 's != [2, 4]')
    _same(lambda: s < [2, 4], lambda: ref < [2, 4], 's < [2, 4]')
    _same(lambda: s <= [2, 4], lambda: ref <= [2, 4], 's <= [2, 4]')
    _same(lambda: s > [2, 4], lambda: ref > [2, 4], 's > [2, 4]')
    _same(lambda: s >= [2, 4], lambda: ref >= [2, 4], 's >= [2, 4]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(18, 2335)), lambda: _ins(ref, None, *range(18, 2335)), 'update(range(18, 2335))')
    _n = len(ref)
    for _i in range(-_n, _n, 1):
        assert (lambda v: v)(s[_i]) == (lambda v: v)(sorted(ref, key=lambda v: v)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [(lambda v: v)(v) for v in s[_a:_b]] == [(lambda v: v)(v) for v in sorted(ref, key=lambda v: v)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(1, 1, 3), lambda: ref.index(1, 1, 3), 'index(1, 1, 3)')
        _same(lambda: s.index(1, 1), lambda: ref.index(1, 1), 'index(1, 1)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(2, 3)), lambda: ref[2:3], 'islice(2, 3)')
        _same(lambda: list(s.islice(2, 3, reverse=True)), lambda: ref[2:3][::-1], 'islice(2, 3, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(37, 1838)), lambda: _ins(ref, None, *range(37, 1838)), 'update(range(37, 1838))')
    for _v in range(38, 1840, 3):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2], lambda: ref == [2], 's == [2]')
    _same(lambda: s != [2], lambda: ref != [2], 's != [2]')
    _same(lambda: s < [2], lambda: ref < [2], 's < [2]')
    _same(lambda: s <= [2], lambda: ref <= [2], 's <= [2]')
    _same(lambda: s > [2], lambda: ref > [2], 's > [2]')
    _same(lambda: s >= [2], lambda: ref >= [2], 's >= [2]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_30():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    if hasattr(s, 'index'):
        _same(lambda: s.index(4, 3, -1), lambda: ref.index(4, 3, -1), 'index(4, 3, -1)')
        _same(lambda: s.index(4, 3), lambda: ref.index(4, 3), 'index(4, 3)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2, 3, 5], lambda: ref == [2, 3, 5], 's == [2, 3, 5]')
    _same(lambda: s != [2, 3, 5], lambda: ref != [2, 3, 5], 's != [2, 3, 5]')
    _same(lambda: s < [2, 3, 5], lambda: ref < [2, 3, 5], 's < [2, 3, 5]')
    _same(lambda: s <= [2, 3, 5], lambda: ref <= [2, 3, 5], 's <= [2, 3, 5]')
    _same(lambda: s > [2, 3, 5], lambda: ref > [2, 3, 5], 's > [2, 3, 5]')
    _same(lambda: s >= [2, 3, 5], lambda: ref >= [2, 3, 5], 's >= [2, 3, 5]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([6]) is s, lambda: _ins(ref, None, *[6]) is None, 's += [6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [4, 7, 6]), lambda: _sorted(ref + [4, 7, 6], None), 's + [4, 7, 6]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(16, 1650)), lambda: _ins(ref, None, *range(16, 1650)), 'update(range(16, 1650))')
    for _a in range(558, 1652, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 935)), lambda: [v for v in ref if _a <= v <= _a + 935], f'irange({_a}, {_a + 935})')
            _same(lambda: list(s.irange(_a, _a + 935, (False, False))), lambda: [v for v in ref if _a < v < _a + 935], f'irange({_a}, {_a + 935}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 935, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 935][::-1], f'irange({_a}, {_a + 935}, reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(1, 2)), lambda: ref[1:2], 'islice(1, 2)')
        _same(lambda: list(s.islice(1, 2, reverse=True)), lambda: ref[1:2][::-1], 'islice(1, 2, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(7), lambda: _disc(ref, 7), 'discard(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(23, 1734)), lambda: _ins(ref, None, *range(23, 1734)), 'update(range(23, 1734))')
    for _v in range(25, 1736, 3):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3, 6, 2]), lambda: _sorted(ref + [3, 6, 2], None), 's + [3, 6, 2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(1, 4)), lambda: ref.__delitem__(slice(1, 4)), 'del s[1:4]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(7), lambda: _disc(ref, 7), 'discard(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([1, 0, 3]), lambda: _ins(ref, None, *[1, 0, 3]), 'update([1, 0, 3])')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([5, 1]), lambda: _ins(ref, None, *[5, 1]), 'update([5, 1])')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([4, 7]), lambda: _ins(ref, None, *[4, 7]), 'update([4, 7])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(37, 2180)), lambda: _ins(ref, None, *range(37, 2180)), 'update(range(37, 2180))')
    for _v in range(37, 2182, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(0), lambda: _ins(ref, None, 0), 'add(0)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(19, 2301)), lambda: _ins(ref, None, *range(19, 2301)), 'update(range(19, 2301))')
    for _v in range(20, 2303, 3):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3, 3, 7]), lambda: _sorted(ref + [3, 3, 7], None), 's + [3, 3, 7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(4), lambda: _ins(ref, None, 4), 'add(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(-2), lambda: ref.pop(-2), 'pop(-2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(25, 2138)), lambda: _ins(ref, None, *range(25, 2138)), 'update(range(25, 2138))')
    _n = len(ref)
    for _i in range(-_n, _n, 97):
        assert (lambda v: v)(s[_i]) == (lambda v: v)(sorted(ref, key=lambda v: v)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [(lambda v: v)(v) for v in s[_a:_b]] == [(lambda v: v)(v) for v in sorted(ref, key=lambda v: v)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(-3), lambda: ref.__delitem__(-3), 'del s[-3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(2), lambda: ref.__delitem__(2), 'del s[2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(0), lambda: ref.__delitem__(0), 'del s[0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(1), lambda: _rem(ref, 1), 'remove(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__iadd__([2, 1]) is s, lambda: _ins(ref, None, *[2, 1]) is None, 's += [2, 1]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.__delitem__(slice(-1, 0)), lambda: ref.__delitem__(slice(-1, 0)), 'del s[-1:0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2], lambda: ref == [2], 's == [2]')
    _same(lambda: s != [2], lambda: ref != [2], 's != [2]')
    _same(lambda: s < [2], lambda: ref < [2], 's < [2]')
    _same(lambda: s <= [2], lambda: ref <= [2], 's <= [2]')
    _same(lambda: s > [2], lambda: ref > [2], 's > [2]')
    _same(lambda: s >= [2], lambda: ref >= [2], 's >= [2]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(4), lambda: ref.pop(4), 'pop(4)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update(range(37, 2053)), lambda: _ins(ref, None, *range(37, 2053)), 'update(range(37, 2053))')
    _n = len(ref)
    for _i in range(-_n, _n, 97):
        assert (lambda v: v)(s[_i]) == (lambda v: v)(sorted(ref, key=lambda v: v)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [(lambda v: v)(v) for v in s[_a:_b]] == [(lambda v: v)(v) for v in sorted(ref, key=lambda v: v)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(4, 2)), lambda: ref[4:2], 'islice(4, 2)')
        _same(lambda: list(s.islice(4, 2, reverse=True)), lambda: ref[4:2][::-1], 'islice(4, 2, reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s == [2, 3], lambda: ref == [2, 3], 's == [2, 3]')
    _same(lambda: s != [2, 3], lambda: ref != [2, 3], 's != [2, 3]')
    _same(lambda: s < [2, 3], lambda: ref < [2, 3], 's < [2, 3]')
    _same(lambda: s <= [2, 3], lambda: ref <= [2, 3], 's <= [2, 3]')
    _same(lambda: s > [2, 3], lambda: ref > [2, 3], 's > [2, 3]')
    _same(lambda: s >= [2, 3], lambda: ref >= [2, 3], 's >= [2, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3]), lambda: _sorted(ref + [3], None), 's + [3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(7), lambda: _ins(ref, None, 7), 'add(7)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(5), lambda: _ins(ref, None, 5), 'add(5)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [2, 2, 5]), lambda: _sorted(ref + [2, 2, 5], None), 's + [2, 2, 5]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [2, 5, 0]), lambda: _sorted(ref + [2, 5, 0], None), 's + [2, 5, 0]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([1, 7, 2]), lambda: _ins(ref, None, *[1, 7, 2]), 'update([1, 7, 2])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(6), lambda: _ins(ref, None, 6), 'add(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([3, 5, 3]), lambda: _ins(ref, None, *[3, 5, 3]), 'update([3, 5, 3])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [7]), lambda: _sorted(ref + [7], None), 's + [7]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2, 1, 6]), lambda: _ins(ref, None, *[2, 1, 6]), 'update([2, 1, 6])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(2), lambda: _ins(ref, None, 2), 'add(2)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([2]), lambda: _ins(ref, None, *[2]), 'update([2])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.add(3), lambda: _ins(ref, None, 3), 'add(3)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.remove(1), lambda: _rem(ref, 1), 'remove(1)')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.discard(6), lambda: _disc(ref, 6), 'discard(6)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [3]), lambda: _sorted(ref + [3], None), 's + [3]')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.pop(), lambda: ref.pop(), 'pop()')
    _check_seq(s, ref, None, range(8))
    _same(lambda: list(s + [1, 3]), lambda: _sorted(ref + [1, 3], None), 's + [1, 3]')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(5, 6)), lambda: ref[5:6], 'islice(5, 6)')
        _same(lambda: list(s.islice(5, 6, reverse=True)), lambda: ref[5:6][::-1], 'islice(5, 6, reverse=True)')
    _check_seq(s, ref, None, range(8))
