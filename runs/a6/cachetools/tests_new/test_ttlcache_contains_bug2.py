from cachetools import TTLCache

def test_contains_getitem_consistency_at_exact_expiry():
    """
    Bug: __contains__ uses < while __getitem__ uses <= for expiry comparison.
    At exact expiry time, __contains__ returns False but __getitem__ succeeds.
    """
    cache = TTLCache(maxsize=128, ttl=10)
    cache[1] = 'value1'
    now = cache.timer()
    expires = now + 10
    cache2 = TTLCache(maxsize=128, ttl=10, timer=lambda: 10.0)
    cache2[1] = 'value1'
    cache3 = TTLCache(maxsize=128, ttl=0, timer=lambda: 100.0)
    cache3[1] = 'value1'
    contains = 1 in cache3
    try:
        val = cache3[1]
        getitem_success = True
    except KeyError:
        getitem_success = False
    print(f'timer() = 100.0, expires = 100.0')
    print(f'__contains__: 1 in cache = {contains}')
    print(f'__getitem__: cache[1] succeeded = {getitem_success}')
    print(f'100 < 100 = {100 < 100}')
    print(f'100 <= 100 = {100 <= 100}')
    assert contains == getitem_success, f'__contains__ and __getitem__ disagree at exact expiry: contains={contains}, getitem_success={getitem_success}'
