# Wiremit Transfers Service

A small transfers service: customers send money in USD to recipients they have saved.
The fee is 3% of the amount with a minimum of USD 2.00. The customer pays amount + fee.
Amounts must be between USD 10 and USD 1,000.

Built with Python, FastAPI and PostgreSQL. Runs with Docker, and tests run on every push
with GitHub Actions.

## Where I focused and why

I focused on the **backend and the database**: input validation, clear error messages,
and automated tests for every endpoint. The database rules (status values, amount range,
`total = amount + fee`, foreign keys) are enforced in `schema.sql` as well as in the API,
so bad data is rejected even if one layer has a bug. Money is handled with `Decimal` and
`NUMERIC(12,2)`, never floats.

## Quick start with Docker

1. Copy `.env.example` to `.env` and choose your own password (letters and numbers only).
2. Start everything:

```
docker compose up --build
```

3. Open http://localhost:8000/docs to try the API.

What happens: the database starts, loads `schema.sql` (tables and sample data) the first
time, and then the API starts. The database is also available on port 5433 of your
computer (5433 so it does not clash with a local PostgreSQL on 5432).

Notes:

- To reset the data, run `docker compose down -v` and start again.
- The Dockerfile gives `pip` a long timeout and 10 retries, so the build still works on a
  slow connection. The first build downloads images and can take a few minutes.
- `.env` holds your real password and is ignored by Git. Only `.env.example` is committed.

## Run it without Docker

You need Python 3.10+ and PostgreSQL.

```
pip install -r requirements.txt
createdb wiremit
psql -d wiremit -f schema.sql
```

Set the database address, then start the API (example for PowerShell):

```
$env:DATABASE_URL="postgresql://postgres:YOURPASSWORD@localhost:5432/wiremit"
python -m uvicorn app.main:app --reload
```

## Run the tests

The API tests use a real PostgreSQL database with `schema.sql` loaded, so set
`DATABASE_URL` first (see above), then run:

```
python -m pytest
```

There are 29 tests: 7 for the fee calculation and 22 for the API. Without `DATABASE_URL`,
only the fee tests run and the API tests are skipped. The same tests run automatically on
every push with GitHub Actions (`.github/workflows/ci.yml`), using a fresh PostgreSQL
database.

## Endpoints

| Method and path | What it does |
|---|---|
| `GET /health` | Returns `{"status": "ok"}`, or 503 if the database cannot be reached |
| `POST /transfers` | Creates a PENDING transfer. Body: `customerId`, `recipientId`, `amount`. Returns 201 |
| `GET /transfers/{id}` | Returns one transfer, or 404 |
| `PATCH /transfers/{id}/cancel` | Cancels a PENDING transfer. 409 if it is not PENDING, 404 if missing |
| `GET /customers/{id}/transfers` | A customer's transfers, newest first. Optional `?status=` filter |

Example request body for `POST /transfers`:

```json
{"customerId": 1, "recipientId": 1, "amount": 100}
```

This returns 201 with `fee` 3.0, `total` 103.0 and `status` "PENDING". The interactive
page at `/docs` lets you try every endpoint in the browser.

Fee examples: 10 gives 2.00, 50 gives 2.00, 100 gives 3.00, 1000 gives 30.00.

## Database

`schema.sql` creates three tables (`customers`, `recipients`, `transfers`) with primary
keys, foreign keys and constraints, and adds sample data: 4 customers, 5 recipients and
11 transfers with a mix of statuses and dates. One customer has no transfers.

`queries.sql` has the three queries: pending transfers older than 1 hour, totals per
customer this month, and customers who have never sent a transfer.

## Project layout

```
app/main.py        API endpoints
app/fees.py        fee calculation
app/db.py          database connection (reads DATABASE_URL)
tests/             fee tests and API tests
schema.sql         tables and sample data
queries.sql        the three SQL queries
Dockerfile, docker-compose.yml, .env.example
.github/workflows/ci.yml
```

## Assumptions

- The fee is calculated with `Decimal` (not floats) and rounded half-up to 2 decimals.
  Fee = 3% of the amount, minimum USD 2.00. Total = amount + fee.
- The amount is between 10 and 1000 inclusive, with at most 2 decimal places.
- Invalid input returns 400 with a clear message. FastAPI's default 422 is changed to 400
  because the brief asks for 400. I also return 400 (not 404) when the customer does not
  exist or the recipient does not belong to that customer in `POST /transfers`, because
  the request body is what is invalid.
- Unknown transfer or customer ids in the URL return 404.
- Only PENDING transfers can be cancelled. The API has no endpoint to mark a transfer
  PAID or FAILED, because the brief did not ask for one.
- The `?status=` filter is not case-sensitive. An unknown status returns 400.
- Money is returned as JSON numbers.
- There is no authentication, because the brief did not ask for it.
- Sample data dates are relative to the time the database is created, so the queries
  always have something to show.

## What I did not finish

Everything in the brief is done. I did not build the optional web page or Flutter screen.
The Docker setup was tested on my machine with `docker compose up --build`: the image
builds, the database loads `schema.sql`, and the API starts.

## What I would do next

- Add authentication, so a customer can only see their own transfers.
- Add pagination to the transfers list.
- Add an endpoint or background job that moves transfers to PAID or FAILED.
- Use database migrations (for example Alembic) instead of one `schema.sql`.
- Prevent duplicate transfers if a request is sent twice (an idempotency key).
- Make each API test clean up after itself, and add logging.