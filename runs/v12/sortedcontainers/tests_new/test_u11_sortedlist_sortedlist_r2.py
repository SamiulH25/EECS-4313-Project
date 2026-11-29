"""Tests for SortedList __delitem__, __getitem__, __iter__, __reversed__."""
from sortedcontainers import *
import pytest
from sortedcontainers import SortedList

class TestDelitemEdgeCases:
    """Test __delitem__ edge cases and boundary conditions."""

    def test_delitem_slice_at_stop_boundary(self):
        """Test L793: stop < self._len - when stop equals self._len."""
        sl = SortedList(range(10))
        del sl[5:10]
        expected = list(range(5))
        assert list(sl) == expected

class TestDifferential:
    """Differential tests comparing to reference implementation."""

    def test_delitem_vs_reference(self):
        """Test __delitem__ against reference list."""
        for n in range(1, 20):
            for start in range(-n, n):
                for stop in range(-n, n):
                    sl = SortedList(range(n))
                    ref = list(sl)
                    try:
                        del sl[start:stop]
                    except IndexError:
                        continue
                    expected = list(range(n))[start:stop]
                    del ref[start:stop]
                    assert list(sl) == ref, f'Failed for n={n}, start={start}, stop={stop}'
