import cachetools
import cachetools.keys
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

def test_contract_lfucache_20():
    m = cachetools.LFUCache(maxsize=3)
    p = _Pol(m, 'lfu')
    p.get(1)
    p.get(3)
    p.get(2)
    p.popitem()
    p.popitem()
    p.delete(2)
    p.delete(2)
    p.set(0, 47)
    p.popitem()
    p.get(4)
    p.get(2)
    p.get(3)
    p.set(3, 80)
    p.get(3)
    p.set(4, 15)
    p.delete(5)
    p.popitem()
    p.get(5)
    p.popitem()
    p.get(2)
    p.popitem()
    p.set(2, 88)
    p.get(3)
    p.set(5, 19)
    p.get(0)
    p.get(4)
    p.delete(1)
    p.delete(1)
    p.popitem()
    p.get(3)
    p.get(5)
    p.popitem()
    p.get(0)
    p.popitem()
    p.set(2, 33)
    p.popitem()
    p.get(2)
    p.set(3, 65)
    p.set(5, 82)
    p.get(0)
    p.get(0)
    p.get(3)
    p.set(5, 58)
    p.get(4)
    p.get(5)
    p.get(3)
    p.get(5)
    p.get(2)
    p.popitem()
    p.delete(1)
    p.delete(4)
    p.get(5)
    p.get(1)
    p.set(0, 75)
    p.popitem()
    p.set(1, 81)
    p.get(2)
    p.get(3)
    p.delete(3)
    p.get(0)
    p.set(4, 73)
    p.popitem()
    p.get(5)
    p.get(2)
    p.set(1, 62)
    p.get(0)
    p.get(4)
    p.set(2, 84)
    p.popitem()
    p.get(5)
    p.delete(5)
    p.get(5)
    p.get(4)
    p.popitem()
    p.get(1)
    p.set(3, 92)
    p.set(2, 91)
    p.delete(1)
    p.get(4)
    p.popitem()
    p.get(5)
    p.delete(0)
    p.get(1)
    p.get(1)
    p.get(4)
    p.popitem()
    p.set(4, 24)
    p.get(4)
    p.delete(0)
    p.set(1, 88)
    p.set(4, 8)

def test_contract_lfucache_21():
    m = cachetools.LFUCache(maxsize=3)
    p = _Pol(m, 'lfu')
    p.set(1, 4)
    p.delete(4)
    p.delete(2)
    p.popitem()
    p.get(2)
    p.delete(5)
    p.popitem()
    p.delete(4)
    p.set(0, 81)
    p.get(0)
    p.get(4)
    p.set(5, 1)
    p.get(5)
    p.popitem()
    p.set(5, 43)
    p.get(4)
    p.get(2)
    p.get(1)
    p.get(4)
    p.get(5)
    p.popitem()
    p.get(5)
    p.get(3)
    p.get(4)
    p.get(4)
    p.delete(2)
    p.get(2)
    p.get(1)
    p.popitem()
    p.delete(1)
    p.get(0)
    p.get(0)
    p.get(5)
    p.get(4)
    p.popitem()
    p.set(0, 29)
    p.delete(2)
    p.get(1)
    p.set(0, 69)
    p.get(2)
    p.delete(2)
    p.get(3)
    p.popitem()
    p.get(0)
    p.delete(3)
    p.set(2, 72)
    p.get(5)
    p.get(2)
    p.get(0)
    p.get(0)
    p.get(1)
    p.set(0, 46)
    p.set(2, 44)
    p.set(2, 35)
    p.popitem()
    p.popitem()
    p.set(3, 94)
    p.delete(3)
    p.get(2)
    p.set(1, 9)
    p.popitem()
    p.popitem()
    p.delete(4)
    p.get(5)
    p.get(1)
    p.get(0)
    p.set(2, 80)
    p.set(5, 11)
    p.get(5)
    p.set(4, 20)
    p.get(4)
    p.popitem()
    p.popitem()
    p.get(2)
    p.get(3)
    p.get(3)
    p.delete(0)
    p.set(2, 60)
    p.get(2)
    p.delete(3)

def test_contract_lfucache_22():
    m = cachetools.LFUCache(maxsize=3)
    p = _Pol(m, 'lfu')
    p.get(1)
    p.set(2, 22)
    p.popitem()
    p.set(4, 16)
    p.popitem()
    p.get(0)
    p.get(1)
    p.set(1, 83)
    p.get(4)
    p.get(0)
    p.set(5, 55)
    p.set(1, 5)
    p.get(2)
    p.get(1)
    p.get(0)
    p.get(3)
    p.get(3)
    p.get(4)
    p.popitem()
    p.get(4)
    p.set(2, 47)
    p.get(3)
    p.get(3)
    p.delete(5)
    p.delete(3)
    p.popitem()
    p.get(0)
    p.get(1)
    p.get(2)
    p.get(1)
    p.set(1, 33)
    p.get(2)
    p.get(5)
    p.get(3)
    p.popitem()
    p.get(0)
    p.popitem()
    p.get(4)
    p.set(0, 99)
    p.get(5)
    p.delete(3)
    p.set(3, 67)
    p.get(5)
    p.get(3)
    p.get(0)
    p.get(1)
    p.popitem()
    p.get(5)
    p.get(0)
    p.get(4)
    p.set(5, 42)
    p.get(1)
    p.get(5)
    p.popitem()
    p.set(5, 93)
    p.get(4)
    p.set(2, 48)
    p.get(4)
    p.get(4)
    p.set(5, 0)
    p.get(5)
    p.get(2)
    p.popitem()
    p.get(1)
    p.popitem()
    p.get(4)
    p.get(0)
    p.get(0)
    p.delete(0)
    p.delete(0)
    p.set(1, 17)
    p.get(3)
    p.set(4, 61)
    p.popitem()
    p.delete(4)
    p.set(2, 43)

def test_contract_lfucache_23():
    m = cachetools.LFUCache(maxsize=3)
    p = _Pol(m, 'lfu')
    p.get(4)
    p.get(0)
    p.get(1)
    p.get(5)
    p.delete(3)
    p.set(1, 0)
    p.get(0)
    p.set(0, 17)
    p.popitem()
    p.get(1)
    p.delete(4)
    p.get(0)
    p.get(4)
    p.delete(2)
    p.get(1)
    p.get(4)
    p.delete(2)
    p.set(1, 48)
    p.get(0)
    p.get(5)
    p.get(1)
    p.popitem()
    p.get(1)
    p.set(1, 5)
    p.get(2)
    p.get(5)
    p.get(0)
    p.get(1)
    p.delete(2)
    p.get(0)
    p.get(0)
    p.get(5)
    p.set(5, 98)
    p.delete(4)
    p.get(0)
    p.get(4)
    p.popitem()
    p.get(5)
    p.get(5)
    p.get(3)
    p.delete(2)
    p.set(4, 27)
    p.get(2)
    p.delete(0)
    p.get(0)
    p.get(1)
    p.popitem()
    p.set(1, 32)
    p.get(0)
    p.popitem()
    p.set(3, 93)
    p.get(3)
    p.get(1)
    p.set(0, 58)
    p.get(1)
    p.get(0)
    p.get(1)
    p.delete(2)
    p.set(4, 15)
    p.get(4)
    p.set(5, 76)
    p.get(4)
    p.delete(0)
    p.get(2)
    p.get(3)
    p.get(0)
    p.set(3, 75)
    p.delete(0)
    p.get(0)
    p.get(5)
    p.delete(0)
    p.delete(2)
    p.set(5, 81)

def test_contract_tlrucache_60():
    clock = _Clock()
    m = cachetools.TLRUCache(maxsize=3, ttu=_tvar, timer=clock)
    _c_popitem(m, range(8))
    clock.t += 1
    clock.t += 10
    clock.t += 5
    clock.t += 10
    _c_set(m, 7, 26, range(8), strict=False)
    _c_setdefault(m, 0, 43, range(8))
    _c_set(m, 0, 31, range(8), strict=False)
    _outcome(lambda: m.expire())
    _cons_map(m, range(8))
    clock.t += 10
    _c_get(m, 5, range(8))
    clock.t += 10
    _outcome(lambda: m.get())
    _cons_map(m, range(8))
    _c_popitem(m, range(8))
    _c_popitem(m, range(8))
    _c_pop(m, 2, range(8))
    _c_set(m, 6, 82, range(8), strict=False)
    _c_set(m, 4, 57, range(8), strict=False)
    clock.t += 4
    _c_pop(m, 4, range(8))
    _c_set(m, 0, 49, range(8), strict=False)
    _c_popitem(m, range(8))
    clock.t += 1
    _c_popitem(m, range(8))
    _c_get(m, 6, range(8))
    _c_set(m, 6, 76, range(8), strict=False)
    _c_pop(m, 5, range(8))
    _c_popitem(m, range(8))
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_del(m, 1, range(8))
    _c_pop(m, 7, range(8))
    clock.t += 1
    _c_pop(m, 6, range(8))
    _c_popitem(m, range(8))
    _c_get(m, 1, range(8))
    clock.t += 10
    _c_set(m, 3, 42, range(8), strict=False)
    _c_set(m, 4, 18, range(8), strict=False)
    _c_get(m, 5, range(8))
    _outcome(lambda: m.expire())
    _cons_map(m, range(8))
    _c_set(m, 2, 19, range(8), strict=False)
    _c_get(m, 2, range(8))
    _c_pop(m, 1, range(8))
    _c_popitem(m, range(8))
    _c_pop(m, 1, range(8))
    clock.t += 1
    _c_get(m, 3, range(8))
    _c_get(m, 2, range(8))
    _c_pop(m, 5, range(8))
    clock.t += 5
    clock.t += 10
    clock.t += 4
    _c_setdefault(m, 3, 3, range(8))
    clock.t += 1
    _c_pop(m, 6, range(8))
    clock.t += 5
    _c_set(m, 1, 10, range(8), strict=False)
    _c_popitem(m, range(8))
    clock.t += 1
    _c_set(m, 5, 53, range(8), strict=False)
    clock.t += 10
    _c_set(m, 6, 14, range(8), strict=False)
    _c_set(m, 3, 85, range(8), strict=False)
    _c_popitem(m, range(8))
    _c_setdefault(m, 5, 77, range(8))
    clock.t += 10
    _c_pop(m, 2, range(8))
    clock.t += 5
    _c_get(m, 7, range(8))
    _c_setdefault(m, 3, 16, range(8))
    clock.t += 10
    clock.t += 10
    _c_get(m, 7, range(8))
    _c_del(m, 6, range(8))
    _c_pop(m, 7, range(8))
    _c_pop(m, 0, range(8))
    _c_get(m, 6, range(8))
    _c_set(m, 7, 78, range(8), strict=False)
    clock.t += 10
    _c_pop(m, 4, range(8))
    clock.t += 1
    clock.t += 1
    _c_set(m, 5, 40, range(8), strict=False)
    _c_setdefault(m, 0, 12, range(8))
    _c_popitem(m, range(8))
    _c_set(m, 0, 64, range(8), strict=False)

def test_contract_tlrucache_61():
    clock = _Clock()
    m = cachetools.TLRUCache(maxsize=3, ttu=_tvar, timer=clock)
    clock.t += 10
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_popitem(m, range(8))
    _c_get(m, 3, range(8))
    _c_setdefault(m, 1, 47, range(8))
    _c_get(m, 2, range(8))
    _c_set(m, 4, 11, range(8), strict=False)
    clock.t += 5
    _c_get(m, 2, range(8))
    _c_setdefault(m, 6, 86, range(8))
    _c_set(m, 2, 41, range(8), strict=False)
    _c_set(m, 1, 30, range(8), strict=False)
    clock.t += 1
    clock.t += 10
    _c_popitem(m, range(8))
    _c_set(m, 2, 92, range(8), strict=False)
    _c_pop(m, 6, range(8))
    _c_setdefault(m, 7, 98, range(8))
    _c_del(m, 1, range(8))
    _c_del(m, 3, range(8))
    clock.t += 4
    _c_set(m, 0, 42, range(8), strict=False)
    _c_setdefault(m, 5, 55, range(8))
    _c_get(m, 0, range(8))
    _c_pop(m, 1, range(8))
    _c_del(m, 5, range(8))
    clock.t += 10
    _c_get(m, 6, range(8))
    _c_set(m, 6, 45, range(8), strict=False)
    _c_setdefault(m, 1, 90, range(8))
    _c_pop(m, 3, range(8))
    clock.t += 10
    clock.t += 1
    clock.t += 10
    _c_del(m, 0, range(8))
    _c_setdefault(m, 1, 83, range(8))
    _outcome(lambda: m.expire())
    _cons_map(m, range(8))
    clock.t += 4
    clock.t += 5
    _c_popitem(m, range(8))
    _c_popitem(m, range(8))
    clock.t += 5
    _c_popitem(m, range(8))
    _c_del(m, 3, range(8))
    clock.t += 4
    _c_set(m, 2, 55, range(8), strict=False)
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_pop(m, 5, range(8))
    _outcome(lambda: m.get())
    _cons_map(m, range(8))
    _c_set(m, 5, 84, range(8), strict=False)
    _c_popitem(m, range(8))
    clock.t += 10
    clock.t += 1
    _c_setdefault(m, 6, 78, range(8))
    _c_set(m, 6, 93, range(8), strict=False)
    clock.t += 10
    clock.t += 4
    _c_set(m, 5, 44, range(8), strict=False)
    _c_get(m, 5, range(8))
    _c_set(m, 1, 28, range(8), strict=False)
    _c_set(m, 2, 44, range(8), strict=False)
    _c_get(m, 0, range(8))
    _c_set(m, 0, 73, range(8), strict=False)
    _c_clear(m, range(8))
    _c_set(m, 0, 91, range(8), strict=False)
    _c_get(m, 1, range(8))
    _c_set(m, 6, 23, range(8), strict=False)

def test_contract_ttlcache_67():
    clock = _Clock()
    m = cachetools.TTLCache(maxsize=3, ttl=10, timer=clock)
    _c_set(m, 0, 76, range(8))
    clock.t += 4
    _c_del(m, 3, range(8))
    _c_get(m, 2, range(8))
    clock.t += 10
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_get(m, 1, range(8))
    _c_set(m, 6, 75, range(8))
    _c_set(m, 6, 90, range(8))
    _c_set(m, 7, 1, range(8))
    clock.t += 4
    _c_del(m, 0, range(8))
    _c_del(m, 4, range(8))
    clock.t += 10
    clock.t += 4
    clock.t += 10
    clock.t += 10
    _c_pop(m, 5, range(8))
    clock.t += 1
    _c_del(m, 1, range(8))
    clock.t += 1
    _c_setdefault(m, 1, 75, range(8))
    _c_set(m, 7, 39, range(8))
    _outcome(lambda: m.pop())
    _cons_map(m, range(8))
    clock.t += 1
    _c_del(m, 0, range(8))
    _c_get(m, 7, range(8))
    _c_get(m, 7, range(8))
    _c_set(m, 1, 85, range(8))
    clock.t += 1
    _c_pop(m, 1, range(8))
    _c_set(m, 7, 21, range(8))
    clock.t += 10
    _outcome(lambda: m.pop())
    _cons_map(m, range(8))
    _c_get(m, 0, range(8))
    _c_setdefault(m, 2, 55, range(8))
    _c_setdefault(m, 1, 29, range(8))
    _c_del(m, 4, range(8))
    clock.t += 1
    clock.t += 5
    clock.t += 5
    _c_del(m, 1, range(8))
    _outcome(lambda: m.get())
    _cons_map(m, range(8))
    clock.t += 1
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    clock.t += 1
    _c_pop(m, 6, range(8))
    _c_setdefault(m, 7, 80, range(8))
    clock.t += 10
    _c_set(m, 6, 19, range(8))
    _c_pop(m, 1, range(8))
    clock.t += 10
    _c_set(m, 0, 1, range(8))
    _c_popitem(m, range(8))
    _c_del(m, 4, range(8))
    clock.t += 10
    _c_set(m, 5, 27, range(8))
    clock.t += 4
    _c_del(m, 4, range(8))
    _c_popitem(m, range(8))
    _c_popitem(m, range(8))
    _c_get(m, 0, range(8))
    _c_setdefault(m, 3, 97, range(8))
    clock.t += 4
    clock.t += 1

def test_contract_ttlcache_69():
    clock = _Clock()
    m = cachetools.TTLCache(maxsize=3, ttl=10, timer=clock)
    _c_set(m, 1, 76, range(8))
    _c_del(m, 0, range(8))
    _c_del(m, 1, range(8))
    _c_get(m, 4, range(8))
    _outcome(lambda: m.pop())
    _cons_map(m, range(8))
    _c_popitem(m, range(8))
    _c_set(m, 4, 24, range(8))
    _c_setdefault(m, 0, 24, range(8))
    _c_del(m, 7, range(8))
    clock.t += 10
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_get(m, 2, range(8))
    _c_set(m, 4, 6, range(8))
    _c_del(m, 6, range(8))
    clock.t += 10
    _c_get(m, 4, range(8))
    _c_del(m, 3, range(8))
    clock.t += 10
    clock.t += 5
    _c_del(m, 0, range(8))
    _c_setdefault(m, 3, 69, range(8))
    _c_popitem(m, range(8))
    _c_set(m, 5, 33, range(8))
    _c_pop(m, 6, range(8))
    clock.t += 10
    _c_del(m, 7, range(8))
    clock.t += 4
    _c_del(m, 0, range(8))
    clock.t += 1
    _c_pop(m, 7, range(8))
    _c_del(m, 0, range(8))
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_popitem(m, range(8))
    _c_get(m, 7, range(8))
    _c_pop(m, 6, range(8))
    _c_set(m, 0, 81, range(8))
    _c_pop(m, 7, range(8))
    _c_del(m, 0, range(8))
    _c_pop(m, 0, range(8))
    _c_set(m, 6, 57, range(8))
    _c_get(m, 2, range(8))
    clock.t += 1
    clock.t += 10
    clock.t += 1
    _outcome(lambda: m.pop())
    _cons_map(m, range(8))
    _c_set(m, 2, 24, range(8))
    clock.t += 1
    _c_set(m, 4, 99, range(8))
    _c_popitem(m, range(8))
    _c_get(m, 7, range(8))
    _c_setdefault(m, 6, 66, range(8))
    _c_pop(m, 6, range(8))
    _c_set(m, 7, 6, range(8))
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_set(m, 3, 97, range(8))
    _c_set(m, 2, 74, range(8))
    _c_del(m, 2, range(8))
    clock.t += 1
    _c_set(m, 3, 20, range(8))
    _c_pop(m, 7, range(8))
    _c_popitem(m, range(8))
    _c_del(m, 6, range(8))
    _outcome(lambda: m.setdefault())
    _cons_map(m, range(8))
    _c_popitem(m, range(8))
    _c_popitem(m, range(8))
    _c_get(m, 7, range(8))
    _c_del(m, 5, range(8))
    _c_del(m, 7, range(8))
    _c_get(m, 6, range(8))
    _c_set(m, 5, 78, range(8))
    clock.t += 10
    clock.t += 10
    clock.t += 1
    _outcome(lambda: m.pop())
    _cons_map(m, range(8))
    _c_get(m, 7, range(8))
    _c_popitem(m, range(8))
    _outcome(lambda: m.expire())
    _cons_map(m, range(8))
    _c_set(m, 3, 97, range(8))
    clock.t += 5
    _c_setdefault(m, 0, 9, range(8))
    _c_pop(m, 7, range(8))
    _outcome(lambda: m.pop())
    _cons_map(m, range(8))
    _c_set(m, 2, 63, range(8))
    _c_setdefault(m, 0, 6, range(8))
    clock.t += 1
