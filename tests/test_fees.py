from decimal import Decimal

import pytest

from app.fees import calculate_fee

@pytest.mark.parametrize(
    "amount, expected_fee",
    [
        ("10.00", "2.00"),
        ("50.00", "2.00"),
        ("66.67", "2.00"),
        ("100.00", "3.00"),
        ("1000.00", "30.00"),


   ],

)

def test_fee_matches_brief(amount, expected_fee):
    assert calculate_fee(amount) ==Decimal (expected_fee)


def test_minimum_fee_applies_below_66_67():
    assert calculate_fee("20.00") == Decimal ("2.00")


def test_fee_is_rounded_to_two_decimals():
    assert calculate_fee("123.45") == Decimal ("3.70")

