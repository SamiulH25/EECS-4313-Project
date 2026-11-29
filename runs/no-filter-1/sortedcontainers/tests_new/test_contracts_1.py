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

def test_contract_sortedkeylist_00():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update([5]), lambda: _ins(ref, None, *[5]), 'update([5])')
    _check_seq(s, ref, None, range(8))
    _same(lambda: s.update([3]), lambda: _ins(ref, None, *[3]), 'update([3])')
    _check_seq(s, ref, None, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(5, -5, -1), lambda: ref.index(5, -5, -1), 'index(5, -5, -1)')
        _same(lambda: s.index(5, -5), lambda: ref.index(5, -5), 'index(5, -5)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_01():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(27, 2408)), lambda: _ins(ref, None, *range(27, 2408)), 'update(range(27, 2408))')
    for _v in range(27, 2410, 1):
        if hasattr(s, 'index'):
            _same(lambda: s.index(_v, 669, -737), lambda: ref.index(_v, 669, -737), f'index({_v}, 669, -737)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_02():
    s = sortedcontainers.SortedKeyList()
    ref = []
    _same(lambda: s.update(range(37, 2419)), lambda: _ins(ref, None, *range(37, 2419)), 'update(range(37, 2419))')
    for _a in range(249, 2421, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 264)), lambda: [v for v in ref if _a <= v <= _a + 264], f'irange({_a}, {_a + 264})')
            _same(lambda: list(s.irange(_a, _a + 264, (False, False))), lambda: [v for v in ref if _a < v < _a + 264], f'irange({_a}, {_a + 264}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 264, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 264][::-1], f'irange({_a}, {_a + 264}, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_03():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.add(2), lambda: _ins(ref, _half, 2), 'add(2)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_04():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.add(1), lambda: _ins(ref, _half, 1), 'add(1)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_05():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([3, 2]), lambda: _ins(ref, _half, *[3, 2]), 'update([3, 2])')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.update([6, 4]), lambda: _ins(ref, _half, *[6, 4]), 'update([6, 4])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_06():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([1, 0, 2]) is s, lambda: _ins(ref, _half, *[1, 0, 2]) is None, 's += [1, 0, 2]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_07():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update([4]), lambda: _ins(ref, _half, *[4]), 'update([4])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_08():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([3, 2]) is s, lambda: _ins(ref, _half, *[3, 2]) is None, 's += [3, 2]')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.add(5), lambda: _ins(ref, _half, 5), 'add(5)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_09():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update(range(27, 2205)), lambda: _ins(ref, _half, *range(27, 2205)), 'update(range(27, 2205))')
    for _a in range(869, 2207, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 943)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 943)), f'irange_key({_a // 2}, {_a // 2 + 943})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 943)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 943)), f'irange_key({-_a}, {-_a + 943})')
            _same(lambda: sorted(s.irange_key(_a, _a + 943, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 943)), f'irange_key({_a}, {_a + 943}, (False, False))')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_10():
    s = sortedcontainers.SortedKeyList(key=_half)
    ref = []
    _same(lambda: s.update(range(41, 2523)), lambda: _ins(ref, _half, *range(41, 2523)), 'update(range(41, 2523))')
    for _v in range(42, 2525, 3):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_11():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.update(range(15, 1577)), lambda: _ins(ref, None, *range(15, 1577)), 'update(range(15, 1577))')
    for _a in range(706, 1579, 997):
        if hasattr(s, 'irange'):
            _same(lambda: list(s.irange(_a, _a + 1023)), lambda: [v for v in ref if _a <= v <= _a + 1023], f'irange({_a}, {_a + 1023})')
            _same(lambda: list(s.irange(_a, _a + 1023, (False, False))), lambda: [v for v in ref if _a < v < _a + 1023], f'irange({_a}, {_a + 1023}, (False, False))')
            _same(lambda: list(s.irange(_a, _a + 1023, reverse=True)), lambda: [v for v in ref if _a <= v <= _a + 1023][::-1], f'irange({_a}, {_a + 1023}, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedkeylist_12():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = _sorted([5, 1, 4, 1, 3], _neg)
    _same(lambda: s.__delitem__(slice(-5, 1)), lambda: ref.__delitem__(slice(-5, 1)), 'del s[-5:1]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedkeylist_13():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.add(3), lambda: _ins(ref, _half, 3), 'add(3)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_14():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update([2, 6]), lambda: _ins(ref, _half, *[2, 6]), 'update([2, 6])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_15():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(7, 1883)), lambda: _ins(ref, _half, *range(7, 1883)), 'update(range(7, 1883))')
    for _a in range(198, 1885, 997):
        if hasattr(s, 'irange_key'):
            _same(lambda: sorted(s.irange_key(_a // 2, _a // 2 + 1042)), lambda: sorted((v for v in ref if _a // 2 <= _half(v) <= _a // 2 + 1042)), f'irange_key({_a // 2}, {_a // 2 + 1042})')
            _same(lambda: sorted(s.irange_key(-_a, -_a + 1042)), lambda: sorted((v for v in ref if -_a <= _half(v) <= -_a + 1042)), f'irange_key({-_a}, {-_a + 1042})')
            _same(lambda: sorted(s.irange_key(_a, _a + 1042, (False, False))), lambda: sorted((v for v in ref if _a < _half(v) < _a + 1042)), f'irange_key({_a}, {_a + 1042}, (False, False))')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_16():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update([6, 3, 6]), lambda: _ins(ref, _half, *[6, 3, 6]), 'update([6, 3, 6])')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedkeylist_17():
    s = sortedcontainers.SortedKeyList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(38, 2089)), lambda: _ins(ref, _half, *range(38, 2089)), 'update(range(38, 2089))')
    for _v in range(38, 2091, 1):
        _same(lambda: s.remove(_v), lambda: _rem(ref, _v), f'remove({_v})')
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after remove sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_18():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.pop(-1), lambda: ref.pop(-1), 'pop(-1)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_19():
    s = sortedcontainers.SortedList()
    ref = []
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(1, 5)), lambda: ref[1:5], 'islice(1, 5)')
        _same(lambda: list(s.islice(1, 5, reverse=True)), lambda: ref[1:5][::-1], 'islice(1, 5, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_20():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: list(s + [3, 0, 6]), lambda: _sorted(ref + [3, 0, 6], None), 's + [3, 0, 6]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_21():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: list(s * 2), lambda: _sorted(ref * 2, None), 's * 2')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_22():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.add(1), lambda: _ins(ref, None, 1), 'add(1)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_23():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.discard(4), lambda: _disc(ref, 4), 'discard(4)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_24():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.pop(2), lambda: ref.pop(2), 'pop(2)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_25():
    s = sortedcontainers.SortedList()
    ref = []
    if hasattr(s, 'islice'):
        _same(lambda: list(s.islice(1, 6)), lambda: ref[1:6], 'islice(1, 6)')
        _same(lambda: list(s.islice(1, 6, reverse=True)), lambda: ref[1:6][::-1], 'islice(1, 6, reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_26():
    s = sortedcontainers.SortedList()
    ref = []
    if hasattr(s, 'irange'):
        _same(lambda: list(s.irange()), lambda: list(ref), 'irange()')
        _same(lambda: list(s.irange(reverse=True)), lambda: ref[::-1], 'irange(reverse=True)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_27():
    s = sortedcontainers.SortedList()
    ref = []
    _same(lambda: s.update([6, 3]), lambda: _ins(ref, None, *[6, 3]), 'update([6, 3])')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_28():
    s = sortedcontainers.SortedList(key=_neg)
    ref = []
    _same(lambda: s.update(range(33, 1750)), lambda: _ins(ref, _neg, *range(33, 1750)), 'update(range(33, 1750))')
    for _v in range(33, 1752, 1):
        if hasattr(s, 'count'):
            assert s.count(_v) == ref.count(_v), f'count({_v})'
        assert (_v in s) == (_v in ref), f'{_v} in s'
    _check_seq(s, ref, _neg, range(8))
    _same(lambda: s.__delitem__(slice(0, -3)), lambda: ref.__delitem__(slice(0, -3)), 'del s[0:-3]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedlist_29():
    s = sortedcontainers.SortedList(key=_neg)
    ref = []
    _same(lambda: s.update([7, 6]), lambda: _ins(ref, _neg, *[7, 6]), 'update([7, 6])')
    _check_seq(s, ref, _neg, range(8))
    _same(lambda: s.__delitem__(slice(1, 5)), lambda: ref.__delitem__(slice(1, 5)), 'del s[1:5]')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedlist_30():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.add(7), lambda: _ins(ref, _half, 7), 'add(7)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_31():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([0, 7, 6]) is s, lambda: _ins(ref, _half, *[0, 7, 6]) is None, 's += [0, 7, 6]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_32():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.add(7), lambda: _ins(ref, _half, 7), 'add(7)')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_33():
    s = sortedcontainers.SortedList(key=_half)
    ref = []
    _same(lambda: s.__iadd__([3, 3, 7]) is s, lambda: _ins(ref, _half, *[3, 3, 7]) is None, 's += [3, 3, 7]')
    _check_seq(s, ref, _half, range(8))
    _same(lambda: s.__iadd__([7, 1, 2]) is s, lambda: _ins(ref, _half, *[7, 1, 2]) is None, 's += [7, 1, 2]')
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedlist_34():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.__delitem__(slice(0, -5)), lambda: ref.__delitem__(slice(0, -5)), 'del s[0:-5]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_35():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: s.pop(-3), lambda: ref.pop(-3), 'pop(-3)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_36():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    if hasattr(s, 'index'):
        _same(lambda: s.index(3, 0, 3), lambda: ref.index(3, 0, 3), 'index(3, 0, 3)')
        _same(lambda: s.index(3, 0), lambda: ref.index(3, 0), 'index(3, 0)')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_37():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3])
    ref = _sorted([5, 1, 4, 1, 3], None)
    _same(lambda: list(s + [1]), lambda: _sorted(ref + [1], None), 's + [1]')
    _check_seq(s, ref, None, range(8))

def test_contract_sortedlist_38():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = _sorted([5, 1, 4, 1, 3], _neg)
    _same(lambda: s.update(range(1, 1574)), lambda: _ins(ref, _neg, *range(1, 1574)), 'update(range(1, 1574))')
    _n = len(ref)
    for _i in range(-_n, _n, 1):
        assert _neg(s[_i]) == _neg(sorted(ref, key=_neg)[_i]), f's[{_i}]'
    for _a, _b in ((5, -5), (-1500, None), (999, 2001), (-2001, -999)):
        assert [_neg(v) for v in s[_a:_b]] == [_neg(v) for v in sorted(ref, key=_neg)[_a:_b]], f's[{_a}:{_b}]'
    _check_seq(s, ref, _neg, range(8))
    if hasattr(s, 'index'):
        _same(lambda: s.index(1, 4, -3), lambda: ref.index(1, 4, -3), 'index(1, 4, -3)')
        _same(lambda: s.index(1, 4), lambda: ref.index(1, 4), 'index(1, 4)')
    _check_seq(s, ref, _neg, range(8))

def test_contract_sortedlist_39():
    s = sortedcontainers.SortedList(iterable=[5, 1, 4, 1, 3], key=_half)
    ref = _sorted([5, 1, 4, 1, 3], _half)
    _same(lambda: s.update(range(0, 1865)), lambda: _ins(ref, _half, *range(0, 1865)), 'update(range(0, 1865))')
    for _v in range(0, 1867, 1):
        s.discard(_v)
        _disc(ref, _v)
    assert sorted(s) == sorted(ref) and len(s) == len(ref), f'after discard sweep: len {len(s)} != {len(ref)}'
    _check_seq(s, ref, _half, range(8))

def test_contract_sortedset_40():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s.isdisjoint([0, 3]), lambda: ref.isdisjoint([0, 3]), 'isdisjoint')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_41():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([0, 1]), lambda: ref.symmetric_difference_update([0, 1]), 'symmetric_difference_update([0, 1])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_42():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(2), lambda: 1 if 2 in ref else 0, 'count(2)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_43():
    s = sortedcontainers.SortedSet()
    ref = set()
    if hasattr(s, 'issubset'):
        _same(lambda: s.issubset([2, 3]), lambda: ref.issubset([2, 3]), 'issubset([2, 3])')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_44():
    s = sortedcontainers.SortedSet()
    ref = set()
    s_before, ref_before = (s, ref)
    s &= {5}
    ref &= {5}
    assert s is s_before, 's &= {5} rebinds s'
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_45():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: (lambda z: sorted(z, key=None))(s | {3, 5}), lambda: (lambda z: sorted(z, key=None))(ref | {3, 5}), 's | {3, 5}')
    _same(lambda: list(s | {3, 5}), lambda: sorted(ref | {3, 5}, key=None), 'order of s | {3, 5}')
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
    _same(lambda: s.remove(1), lambda: ref.remove(1), 'remove(1)')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_48():
    s = sortedcontainers.SortedSet()
    ref = set()
    _same(lambda: s.clear(), lambda: ref.clear(), 'clear()')
    _check_set(s, ref, None, True, range(8))

def test_contract_sortedset_49():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([])), lambda: (lambda z: sorted(z))(ref.difference([])), 'difference([])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_50():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'symmetric_difference_update'):
        _same_effect(lambda: s.symmetric_difference_update([4, 5]), lambda: ref.symmetric_difference_update([4, 5]), 'symmetric_difference_update([4, 5])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_51():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: s.add(3), lambda: ref.add(3), 'add(3)')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_52():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: s.add(2), lambda: ref.add(2), 'add(2)')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_53():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: (lambda z: sorted(z))(s | {5}), lambda: (lambda z: sorted(z))(ref | {5}), 's | {5}')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_54():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'symmetric_difference'):
        _same(lambda: (lambda z: sorted(z))(s.symmetric_difference([])), lambda: (lambda z: sorted(z))(ref.symmetric_difference([])), 'symmetric_difference([])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_55():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    _same(lambda: (lambda z: sorted(z))(s ^ {2, 7}), lambda: (lambda z: sorted(z))(ref ^ {2, 7}), 's ^ {2, 7}')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_56():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'difference'):
        _same(lambda: (lambda z: sorted(z))(s.difference([0, 1, 5])), lambda: (lambda z: sorted(z))(ref.difference([0, 1, 5])), 'difference([0, 1, 5])')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_57():
    s = sortedcontainers.SortedSet(key=_half)
    ref = set()
    if hasattr(s, 'count'):
        _same(lambda: s.count(4), lambda: 1 if 4 in ref else 0, 'count(4)')
    _check_set(s, ref, None, False, range(8))

def test_contract_sortedset_58():
    s = sortedcontainers.SortedSet(iterable=[5, 1, 4, 1, 3], key=_neg)
    ref = set([5, 1, 4, 1, 3])
    if hasattr(s, 'count'):
        _same(lambda: s.count(0), lambda: 1 if 0 in ref else 0, 'count(0)')
    _check_set(s, ref, _neg, True, range(8))

def test_contract_sorteddict_59():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m.clear(), lambda: ref.clear(), 'clear()')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_60():
    m = sortedcontainers.SortedDict()
    ref = {}
    _same(lambda: m[4], lambda: ref[4], 'm[4]')
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(4), lambda: _bis(sorted(ref, key=None), None, 4, 'left'), 'bisect_left(4)')
    _check_map(m, ref, None, True, range(8))

def test_contract_sorteddict_61():
    m = sortedcontainers.SortedDict()
    ref = {}
    r = _outcome(m.popitem)
    if r[0] == 'ok':
        assert ref.pop(r[1][0]) == r[1][1], f'popitem gave {r}'
    else:
        assert not ref, f'popitem raised {r}'
    if hasattr(m, 'bisect_left'):
        _same(lambda: m.bisect_left(0), lambda: _bis(sorted(ref, key=None), None, 0, 'left'), 'bisect_left(0)')
    _check_map(m, ref, None, True, range(8))
