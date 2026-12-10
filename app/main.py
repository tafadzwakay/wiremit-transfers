from decimal import Decimal

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from app.db import get_connection
from app.fees import calculate_fee

# ---------- Setup: settings, input model and helpers ----------

MIN_AMOUNT = Decimal("10")
MAX_AMOUNT = Decimal("1000")

app = FastAPI(title="Wiremit Transfers")


class TransferCreate(BaseModel):
    customerId: int = Field(gt=0, lt=2**31)
    recipientId: int = Field(gt=0, lt=2**31)
    amount: Decimal


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    """Return 400 (not FastAPI's default 422) with a readable message."""
    problems = []
    for err in exc.errors():
        field = ".".join(str(p) for p in err["loc"] if p != "body" and not isinstance(p, int)) or "body"
        problems.append(f"{field}: {err['msg']}")
    return JSONResponse(status_code=400, content={"detail": "; ".join(problems)})


def transfer_to_json(row):
    return {
        "id": row["id"],
        "customerId": row["customer_id"],
        "recipientId": row["recipient_id"],
        "amount": row["amount"],
        "fee": row["fee"],
        "total": row["total"],
        "status": row["status"],
        "createdAt": row["created_at"],
    }


# ---------- Step 2: health check (database connection) ----------

@app.get("/health")
def health():
    try:
        with get_connection() as conn:
            conn.execute("SELECT 1")
    except Exception:
        raise HTTPException(status_code=503, detail="Database unreachable")
    return {"status": "ok"}


# ---------- Step 3: create a transfer ----------

@app.post("/transfers", status_code=201)
def create_transfer(body: TransferCreate):
    if body.amount < MIN_AMOUNT or body.amount > MAX_AMOUNT:
        raise HTTPException(status_code=400, detail="Amount must be between 10 and 1000")
    if body.amount.as_tuple().exponent < -2:
        raise HTTPException(status_code=400, detail="Amount can have at most 2 decimal places")

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (body.customerId,)
        ).fetchone()
        if customer is None:
            raise HTTPException(status_code=400, detail="Customer not found")

        recipient = conn.execute(
            "SELECT id FROM recipients WHERE id = %s AND customer_id = %s",
            (body.recipientId, body.customerId),
        ).fetchone()
        if recipient is None:
            raise HTTPException(
                status_code=400, detail="Recipient not found for this customer"
            )

        fee = calculate_fee(body.amount)
        total = body.amount + fee
        row = conn.execute(
            """
            INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status)
            VALUES (%s, %s, %s, %s, %s, 'PENDING')
            RETURNING *
            """,
            (body.customerId, body.recipientId, body.amount, fee, total),
        ).fetchone()
    return transfer_to_json(row)




# ---------- Step 4: get one transfer, cancel a transfer ----------


@app.get("/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT * FROM transfers WHERE id = %s", (transfer_id,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return transfer_to_json(row)


@app.patch("/transfers/{transfer_id}/cancel")
def cancel_transfer(transfer_id: int):
    with get_connection() as conn:
        # Only a PENDING transfer can be changed to CANCELLED.
        row = conn.execute(
            """
            UPDATE transfers SET status = 'CANCELLED'
            WHERE id = %s AND status = 'PENDING'
            RETURNING *
            """,
            (transfer_id,),
        ).fetchone()
        if row is None:
            existing = conn.execute(
                "SELECT status FROM transfers WHERE id = %s", (transfer_id,)
            ).fetchone()
            if existing is None:
                raise HTTPException(status_code=404, detail="Transfer not found")
            raise HTTPException(
                status_code=409,
                detail=f"Only PENDING transfers can be cancelled (current status: {existing['status']})",
            )
    return transfer_to_json(row)


# ---------- Step 5: list a customer's transfers ----------

VALID_STATUSES = ("PENDING", "PAID", "FAILED", "CANCELLED")


@app.get("/customers/{customer_id}/transfers")
def list_customer_transfers(customer_id: int, status: str | None = None):
    if status is not None:
        status = status.upper()
        if status not in VALID_STATUSES:
            raise HTTPException(
                status_code=400,
                detail="status must be one of: " + ", ".join(VALID_STATUSES),
            )

    with get_connection() as conn:
        customer = conn.execute(
            "SELECT id FROM customers WHERE id = %s", (customer_id,)
        ).fetchone()
        if customer is None:
            raise HTTPException(status_code=404, detail="Customer not found")

        if status is None:
            rows = conn.execute(
                "SELECT * FROM transfers WHERE customer_id = %s ORDER BY created_at DESC, id DESC",
                (customer_id,),
            ).fetchall()
        else:
            rows = conn.execute(
                """
                SELECT * FROM transfers
                WHERE customer_id = %s AND status = %s
                ORDER BY created_at DESC, id DESC
                """,
                (customer_id, status),
            ).fetchall()
    return [transfer_to_json(r) for r in rows]




