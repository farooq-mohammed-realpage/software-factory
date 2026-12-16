import pytest

from pricing.discount import percent_off


def test_percent_off():
    assert percent_off(1000, 15) == 850


def test_percent_off_rejects_out_of_range():
    with pytest.raises(ValueError):
        percent_off(1000, 120)
