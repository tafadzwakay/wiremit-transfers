from decimal import Decimal, ROUND_HALF_UP

FEE_RATE = Decimal("0.03")   #3 percent
MIN_FEE = Decimal("2.00")  # minimum fee of $2.00


def calculate_fee(amount):
    amount =Decimal(str(amount))
    fee = amount * FEE_RATE
    if fee< MIN_FEE:
        fee = MIN_FEE
    return fee.quantize(Decimal("0.01") , rounding=ROUND_HALF_UP)
