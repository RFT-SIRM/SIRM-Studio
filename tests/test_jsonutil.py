import pytest

from sirm_studio.jsonutil import JSONInputError, canonical_json_bytes, loads_request


def test_loads_request_accepts_canonical_rational_strings():
    value = loads_request(b'{"numerator":"1","denominator":"3"}')
    assert value == {"numerator": "1", "denominator": "3"}


def test_loads_request_rejects_duplicate_keys():
    with pytest.raises(JSONInputError, match="duplicate"):
        loads_request(b'{"field":"Q","field":"Q(i)"}')


def test_loads_request_rejects_float_literals():
    with pytest.raises(JSONInputError, match="floating-point"):
        loads_request(b'{"value":0.125}')


def test_loads_request_rejects_nonstandard_constants():
    with pytest.raises(JSONInputError, match="forbidden"):
        loads_request(b'{"value":NaN}')


def test_canonical_json_is_deterministic():
    assert canonical_json_bytes({"b": 2, "a": 1}) == b'{"a":1,"b":2}'
