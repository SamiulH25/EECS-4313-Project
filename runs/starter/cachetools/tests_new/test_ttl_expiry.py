"""Tests for TTLCache expiration behavior."""
import unittest
import math
from cachetools import TTLCache


class Timer:
    def __init__(self, auto=False):
        self.auto = auto
        self.time = 0

    def __call__(self):
        if self.auto:
            self.time += 1
        return self.time

    def tick(self):
        self.time += 1


class TTLTestCache(TTLCache):
    def __init__(self, maxsize, ttl=math.inf, timer=None, **kwargs):
        if timer is None:
            timer = Timer()
        TTLCache.__init__(self, maxsize, ttl=ttl, timer=timer, **kwargs)


class TTLCacheExpiryTest(unittest.TestCase):
    def test_contains_before_expiry(self):
        """Key should be in cache before expiry."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        self.assertIn(1, cache)

    def test_contains_at_expiry(self):
        """Key should be in cache at exact expiry time (time == expires)."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # At time 1, expires = 1 + 2 = 3
        # time == 2, which is < 3, so should be in cache
        self.assertIn(1, cache)
        # Advance time to 3 (time == expires)
        cache.timer.tick()
        # At time 3, time == expires, so should still be in cache
        self.assertIn(1, cache)
        # Advance time to 4 (time > expires)
        cache.timer.tick()
        # At time 4, time > expires, so should NOT be in cache
        self.assertNotIn(1, cache)

    def test_getitem_before_expiry(self):
        """Key should be accessible before expiry."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        self.assertEqual(cache[1], 1)

    def test_getitem_at_expiry(self):
        """Key should be accessible at exact expiry time."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # Advance time to 3 (time == expires)
        for _ in range(2):
            cache.timer.tick()
        # At time 3, time == expires, so should still be accessible
        self.assertEqual(cache[1], 1)

    def test_getitem_after_expiry(self):
        """Key should not be accessible after expiry."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # Advance time to 4 (time > expires)
        for _ in range(3):
            cache.timer.tick()
        # At time 4, time > expires, so should raise KeyError
        with self.assertRaises(KeyError):
            cache[1]

    def test_iter_before_expiry(self):
        """Iterator should yield key before expiry."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        keys = list(cache)
        self.assertIn(1, keys)

    def test_iter_at_expiry(self):
        """Iterator should yield key at exact expiry time."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # Advance time to 3 (time == expires)
        for _ in range(2):
            cache.timer.tick()
        keys = list(cache)
        self.assertIn(1, keys)

    def test_iter_after_expiry(self):
        """Iterator should not yield key after expiry."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # Advance time to 4 (time > expires)
        for _ in range(3):
            cache.timer.tick()
        keys = list(cache)
        self.assertNotIn(1, keys)

    def test_expire_at_exact_time(self):
        """expire() should not remove items at exact expiry time."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # Advance time to 3 (time == expires)
        for _ in range(2):
            cache.timer.tick()
        # At time 3, time == expires, so should not be expired
        items = cache.expire()
        self.assertEqual(len(items), 0)
        self.assertIn(1, cache)

    def test_expire_after_exact_time(self):
        """expire() should remove items after exact expiry time."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # Advance time to 4 (time > expires)
        for _ in range(3):
            cache.timer.tick()
        # At time 4, time > expires, so should be expired
        items = cache.expire()
        self.assertEqual(len(items), 1)
        self.assertEqual(items, [(1, 1)])
        self.assertNotIn(1, cache)

    def test_setitem_updates_expiry(self):
        """Setting a key should update its expiry time."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # At time 1, expires = 3
        self.assertIn(1, cache)
        # Advance time to 4 (time > expires)
        for _ in range(3):
            cache.timer.tick()
        # Key should be expired
        self.assertNotIn(1, cache)
        # Update the key
        cache[1] = 2
        # At time 4, new expires = 6
        self.assertIn(1, cache)

    def test_setitem_with_existing_key(self):
        """Setting an existing key should update its expiry."""
        cache = TTLTestCache(maxsize=2, ttl=2)
        cache[1] = 1
        # At time 1, expires = 3
        self.assertIn(1, cache)
        # Advance time to 2
        cache.timer.tick()
        # Update the key
        cache[1] = 2
        # At time 3, new expires = 5
        self.assertIn(1, cache)
        # Advance time to 5 (time == expires)
        for _ in range(2):
            cache.timer.tick()
        # At time 5, time == expires, should still be in cache
        self.assertIn(1, cache)

    def test_setitem_with_new_key_evicts_expired(self):
        """Adding a new key should not evict expired items."""
        cache = TTLTestCache(maxsize=2, ttl=1)
        cache[1] = 1
        # At time 1, expires = 2
        # Advance time to 3 (time > expires)
        for _ in range(2):
            cache.timer.tick()
        # Key 1 should be expired
        self.assertNotIn(1, cache)
        # Add new key
        cache[2] = 2
        # Key 2 should be in cache
        self.assertIn(2, cache)
        # Key 1 should still not be in cache
        self.assertNotIn(1, cache)


if __name__ == '__main__':
    unittest.main()
