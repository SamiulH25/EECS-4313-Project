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

def test_contract_sorteddict_02():
    m = sortedcontainers.SortedDict()
    ref = {}
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(3), lambda: _bis(sorted(ref, key=None), None, 3, 'left'), 'bisect_left(3)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sortedkeylist_05():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(21, 1529)), lambda: _ins(ref, None, *range(21, 1529)), 'update(range(21, 1529))')
    for _a in range(888, 1531, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 884)), lambda: [v for v in ref if _a <= v <= _a + 884], f'irange({_a}, {_a + 884})')
            _same(lambda: list(s.irange(_a, _a + 884, (False, False))), lambda: [v for v in ref if _a < v < _a + 884], f'irange({_a}, {_a + 884}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 884, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 884][::-1], f'irange({_a}, {_a + 884}, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_09():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([6]), lambda: _ins(ref, _half, *[6]), 'update([6])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_19():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.remove(6), lambda: _rem(ref, 6), 'remove(6)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_23():
    s = sortedcontainers.SortedList()
    ref = []
    _SELF[:] = ['_check']
    for _n in range(0, 12000, 101):
        _outcome(lambda: s.update(range(_n, _n + 101)))
        _outcome(lambda: s[len(s) // 2])
        _self_check(s)

def test_contract_sortedlist_26():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.add(5), lambda: _ins(ref, None, 5), 'add(5)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_33():
    s = sortedcontainers.SortedList(key=_neg)
    ref = []
    _same(lambda: s.update([3, 1, 4]), lambda: _ins(ref, _neg, *[3, 1, 4]), 'update([3, 1, 4])')
    _check_seq(s, ref, _neg, range(8))
    _same(lambda: s.update([7, 7, 2]), lambda: _ins(ref, _neg, *[7, 7, 2]), 'update([7, 7, 2])')
    _check_seq(s, ref, _neg, range(8))
    _same(lambda: s.update([4, 2, 6]), lambda: _ins(ref, _neg, *[4, 2, 6]), 'update([4, 2, 6])')
    _check_seq(s, ref, _neg, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(3, 3, 5), lambda: ref.index(3, 3, 5), 'index(3, 3, 5)')
        _same(lambda: s.index(3, 3), lambda: ref.index(3, 3), 'index(3, 3)')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedlist_35():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([0]) is s, lambda: _ins(ref, _half, *[0]) is None, 's += [0]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_43():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(47, 2341)), lambda: _ins(ref, _half, *range(47, 2341)), 'update(range(47, 2341))')
    _n = len(ref)
    for _i in range(-_n, _n, 13):
        assert _half(s[_i]) == _half(sorted(ref, key=_half)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [_half(v) for v in s[_a:_b]] == [_half(v) for v in sorted(ref, key=_half)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_45():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(13, 1661)), lambda: _ins(ref, _half, *range(13, 1661)), 'update(range(13, 1661))')
    for _a in range(825, 1663, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 62)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 62)), f'irange_key({_a // 2}, {_a // 2 + 62})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 62)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 62)), f'irange_key({-_a}, {-_a + 62})')
            _same(lambda: sorted(s.irange_key(_a, _a + 62, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 62)), f'irange_key({_a}, {_a + 62}, (False, False))')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedset_47():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(5), lambda: 1 if 5 in ref else 0, 'count(5)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_50():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(3), lambda: 1 if 3 in ref else 0, 'count(3)')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedkeylist_57():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = _sorted([5, 1, 4, 1, 3], _neg)
    _same(lambda: s.__delitem__(slice(-5, -4)), lambda: ref.__delitem__(slice(-5, -4)), 'del s[-5:-4]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedkeylist_59():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(39, 2263)), lambda: _ins(ref, _half, *range(39, 2263)), 'update(range(39, 2263))')
    for _a in range(20, 2265, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 237)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 237)), f'irange_key({_a // 2}, {_a // 2 + 237})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 237)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 237)), f'irange_key({-_a}, {-_a + 237})')
            _same(lambda: sorted(s.irange_key(_a, _a + 237, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 237)), f'irange_key({_a}, {_a + 237}, (False, False))')
    _check_seq(s, ref, _half, range(8))
