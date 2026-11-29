from sortedcontainers import *  # noqa: F401,F403
# -*- coding: utf-8 -*-

from sortedcontainers import SortedDict
import pytest
from hypothesis import given, strategies as st


def test_setitem_new_key():
    sd = SortedDict()
    sd['c'] = 3
    assert 'c' in sd
    assert sd['c'] == 3


def test_setitem_existing_key():
    sd = SortedDict({'a': 1})
    sd['a'] = 2
    assert sd['a'] == 2
    assert len(sd) == 1


def test_setitem_order_preserved():
    sd = SortedDict()
    sd['c'] = 3
    sd['a'] = 1
    sd['b'] = 2
    keys = list(sd.keys())
    assert keys == ['a', 'b', 'c']


def test_or_with_mapping():
    d1 = SortedDict({'a': 1, 'b': 2})
    d2 = {'c': 3}
    result = d1 | d2
    assert isinstance(result, SortedDict)
    assert 'a' in result
    assert 'b' in result
    assert 'c' in result


def test_or_with_sorteddict():
    d1 = SortedDict({'a': 1})
    d2 = SortedDict({'b': 2})
    result = d1 | d2
    assert isinstance(result, SortedDict)
    keys = list(result.keys())
    assert keys == ['a', 'b']


def test_ror_with_non_mapping():
    sd = SortedDict({'a': 1})
    result = sd | 'not a mapping'
    assert result is NotImplemented


def test_ror_with_mapping():
    other = {'b': 2}
    sd = SortedDict({'a': 1})
    result = other | sd
    assert isinstance(result, SortedDict)
    assert 'a' in result
    assert 'b' in result


def test_ior_update_self():
    sd = SortedDict({'a': 1})
    sd |= {'b': 2}
    assert 'a' in sd
    assert 'b' in sd
    assert sd['a'] == 1
    assert sd['b'] == 2


def test_copy_returns_sorted_dict():
    sd = SortedDict({'c': 3, 'a': 1, 'b': 2})
    copied = sd.copy()
    assert isinstance(copied, SortedDict)
    assert copied['a'] == 1
    assert copied['b'] == 2
    assert copied['c'] == 3
    keys = list(copied.keys())
    assert keys == ['a', 'b', 'c']


def test_fromkeys_creates_sorted_keys():
    sd = SortedDict.fromkeys(['c', 'a', 'b'], 99)
    assert len(sd) == 3
    keys = list(sd.keys())
    assert keys == ['a', 'b', 'c']
    for k in keys:
        assert sd[k] == 99


def test_pop_present_key():
    sd = SortedDict({'a': 1, 'b': 2})
    val = sd.pop('a')
    assert val == 1
    assert 'a' not in sd
    assert 'b' in sd


def test_pop_absent_key_no_default():
    sd = SortedDict({'a': 1})
    with pytest.raises(KeyError):
        sd.pop('z')


def test_pop_absent_key_with_default():
    sd = SortedDict({'a': 1})
    val = sd.pop('z', 42)
    assert val == 42
    assert 'z' not in sd
    assert 'a' in sd


def test_popitem_empty_raises_keyerror():
    sd = SortedDict()
    with pytest.raises(KeyError):
        sd.popitem()


def test_popitem_last_by_default():
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    key, value = sd.popitem()
    assert key == 'c'
    assert value == 3
    assert 'c' not in sd


def test_popitem_first_with_index_zero():
    sd = SortedDict({'a': 1, 'b': 2, 'c': 3})
    key, value = sd.popitem(0)
    assert key == 'a'
    assert value == 1
    assert 'a' not in sd


def test_popitem_out_of_range_raises_indexerror():
    sd = SortedDict({'a': 1})
    with pytest.raises(IndexError):
        sd.popitem(100)


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=15))
def test_differential_setitem_popitem(model_list):
    model = {}
    sd = SortedDict()
    for i, (key, value) in enumerate(model_list):
        sd[key] = value
        model[key] = value
    
    keys_model = sorted(model.keys())
    keys_sd = list(sd.keys())
    assert keys_model == keys_sd
    
    for key in list(model.keys()):
        del model[key]
        sd.pop(key)
    
    assert model == dict(sd)


@given(st.lists(st.integers(min_value=-10, max_value=10), min_size=0, max_size=10))
def test_differential_popitem(model_list):
    model = {}
    sd = SortedDict()
    for i, key in enumerate(model_list):
        if key not in model:
            model[key] = i
            sd[key] = i
    
    while sd:
        key_model, value_model = next(iter(model.items()))
        key_sd, value_sd = sd.popitem()
        assert key_model == key_sd
        assert value_model == value_sd
        del model[key_model]
    
    assert model == {}
    assert len(sd) == 0


@given(st.lists(st.text(), min_size=1, max_size=5))
def test_differential_popitem_strings(model_list):
    model = {}
    sd = SortedDict()
    for i, key in enumerate(model_list):
        if key not in model:
            model[key] = i
            sd[key] = i
    
    while sd:
        key_model, value_model = next(iter(model.items()))
        key_sd, value_sd = sd.popitem()
        assert key_model == key_sd
        assert value_model == value_sd
        del model[key_model]
    
    assert model == {}
    assert len(sd) == 0


@given(st.lists(st.integers(min_value=-5, max_value=5), min_size=0, max_size=20))
def test_differential_popitem_absent(model_list):
    sd = SortedDict([(i, i * 2) for i in range(10)])
    original_keys = set(sd.keys())
    
    for key in model_list:
        if key in sd:
            sd.pop(key)
    
    expected_keys = original_keys - set(model_list)
    actual_keys = set(sd.keys())
    assert expected_keys == actual_keys


@given(st.lists(st.text(), min_size=1, max_size=10))
def test_differential_popitem_absent_strings(model_list):
    sd = SortedDict([('char', i) for i, char in enumerate("abcdefghij")])
    original_keys = set(sd.keys())
    
    for key in model_list:
        if key in sd:
            sd.pop(key)
    
    expected_keys = original_keys - set(model_list)
    actual_keys = set(sd.keys())
    assert expected_keys == actual_keys