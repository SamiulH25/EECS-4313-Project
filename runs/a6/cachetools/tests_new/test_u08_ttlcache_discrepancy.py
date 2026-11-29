from cachetools import *
import time
from cachetools import TTLCache

def test_contains_and_getitem_agree_at_all_times():
    """Test that __contains__ and __getitem__ always agree."""
    timer = [0]

    def my_timer():
        return timer[0]
    cache = TTLCache(maxsize=10, ttl=5, timer=my_timer)
    cache['key1'] = 'value1'
    cache['key2'] = 'value2'
    for t in range(0, 10):
        timer[0] = t
        contains_result = 'key1' in cache
        try:
            getitem_result = cache['key1']
            getitem_success = True
        except KeyError:
            getitem_success = False
        assert contains_result == getitem_success, f'At t={t}: __contains__={contains_result}, __getitem__={getitem_success}'
