import cachetools
import cachetools.func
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

def test_contract_tlrucache_05():
    clock = _Clock()
    m = cachetools.TLRUCache(maxsize=3, ttu=_far, timer=clock)
    _c_setdefault(m, 6, 74, range(8))
    _c_set(m, 7, 42, range(8))
    _c_set(m, 3, 4, range(8))
    _c_set(m, 5, 90, range(8))

def test_contract_cached_09():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.cached({}, info=True)(_f)
    h = functools.lru_cache(maxsize=None)(_g)
    assert g(4) == h(4), 'g(4)'
    assert _memo_info(g) == _memo_info(h), f'after g(4): {_memo_info(g)} != {_memo_info(h)}'
    assert len(calls) == len(calls2), f'function ran {len(calls)} times, expected {len(calls2)}'
    assert g(4) == h(4), 'g(4)'
    assert _memo_info(g) == _memo_info(h), f'after g(4): {_memo_info(g)} != {_memo_info(h)}'
    assert len(calls) == len(calls2), f'function ran {len(calls)} times, expected {len(calls2)}'

def test_contract_fifo_cache_11():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.fifo_cache(_f)
    h = functools.lru_cache(_g)
    if hasattr(g, 'cache_parameters'):
        p = g.cache_parameters()
        assert p.get('maxsize') == g.cache_info().maxsize, f'cache_parameters() says maxsize {p.get('maxsize')}, cache_info() says {g.cache_info().maxsize}'
        assert p == h.cache_parameters(), f'cache_parameters() {p} != {h.cache_parameters()}'

def test_contract_lfu_cache_15():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.lfu_cache(_f)
    h = functools.lru_cache(_g)
    if hasattr(g, 'cache_parameters'):
        p = g.cache_parameters()
        assert p.get('maxsize') == g.cache_info().maxsize, f'cache_parameters() says maxsize {p.get('maxsize')}, cache_info() says {g.cache_info().maxsize}'
        assert p == h.cache_parameters(), f'cache_parameters() {p} != {h.cache_parameters()}'

def test_contract_mru_cache_18():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.mru_cache(_f)
    h = functools.lru_cache(_g)
    if hasattr(g, 'cache_parameters'):
        p = g.cache_parameters()
        assert p.get('maxsize') == g.cache_info().maxsize, f'cache_parameters() says maxsize {p.get('maxsize')}, cache_info() says {g.cache_info().maxsize}'
        assert p == h.cache_parameters(), f'cache_parameters() {p} != {h.cache_parameters()}'

def test_contract_rr_cache_22():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.rr_cache(_f)
    h = functools.lru_cache(_g)
    assert g.cache_info().maxsize == h.cache_info().maxsize, f'maxsize {g.cache_info().maxsize} != {h.cache_info().maxsize}'

def test_contract_ttl_cache_23():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.ttl_cache(_f)
    h = functools.lru_cache(_g)
    if hasattr(g, 'cache_parameters'):
        p = g.cache_parameters()
        assert p.get('maxsize') == g.cache_info().maxsize, f'cache_parameters() says maxsize {p.get('maxsize')}, cache_info() says {g.cache_info().maxsize}'
        assert p == h.cache_parameters(), f'cache_parameters() {p} != {h.cache_parameters()}'

def test_contract_tlrucache_26():
    clock = _Clock()
    m = cachetools.TLRUCache(maxsize=100, ttu=_far, timer=clock)
    ref = {}
    _same(lambda: m.__setitem__(6, 36), lambda: ref.__setitem__(6, 36), 'm[6] = 36')
    _check_map(m, ref, None, False, range(8))
    _same(lambda: m.__setitem__(7, 30), lambda: ref.__setitem__(7, 30), 'm[7] = 30')
    _check_map(m, ref, None, False, range(8))
    _same(lambda: m.update({7: 78, 1: 95}), lambda: ref.update({7: 78, 1: 95}), 'update')
    _check_map(m, ref, None, False, range(8))

def test_contract_lfu_cache_34():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.lfu_cache(_f)
    h = functools.lru_cache(_g)
    assert g.cache_info().maxsize == h.cache_info().maxsize, f'maxsize {g.cache_info().maxsize} != {h.cache_info().maxsize}'

def test_contract_rr_cache_35():
    calls, calls2 = ([], [])

    def _f(x):
        calls.append(x)
        return x * 10

    def _g(x):
        calls2.append(x)
        return x * 10
    g = cachetools.func.rr_cache(_f)
    h = functools.lru_cache(_g)
    if hasattr(g, 'cache_parameters'):
        p = g.cache_parameters()
        assert p.get('maxsize') == g.cache_info().maxsize, f'cache_parameters() says maxsize {p.get('maxsize')}, cache_info() says {g.cache_info().maxsize}'
        assert p == h.cache_parameters(), f'cache_parameters() {p} != {h.cache_parameters()}'

def test_contract_ttlcache_37():
    clock = _Clock()
    m = cachetools.TTLCache(maxsize=3, ttl=10, timer=clock)
    _c_set(m, 1, 65, range(8))
    clock.t += 10
    _c_del(m, 2, range(8))

def test_contract_tlrucache_43():
    clock = _Clock()
    m = cachetools.TLRUCache(maxsize=3, ttu=_far, timer=clock)
    _c_setdefault(m, 0, 2, range(8))
    clock.t += 10
    _c_get(m, 4, range(8))

def test_contract_ttlcache_53():
    clock = _Clock()
    m = cachetools.TTLCache(maxsize=3, ttl=10, timer=clock)
    _c_set(m, 7, 53, range(8))
    clock.t += 10
    _c_del(m, 7, range(8))

def test_contract_ttlcache_57():
    clock = _Clock()
    m = cachetools.TTLCache(maxsize=3, ttl=10, timer=clock)
    _c_set(m, 4, 68, range(8))
    clock.t += 10
    _c_get(m, 4, range(8))

def test_contract_tlrucache_59():
    clock = _Clock()
    m = cachetools.TLRUCache(maxsize=3, ttu=_far, timer=clock)
    _c_set(m, 6, 62, range(8))
    clock.t += 10
    _c_get(m, 6, range(8))
