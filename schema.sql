-- Wiremit transfers service: database schema and sample data (PostgreSQL)

DROP TABLE IF EXISTS transfers;
DROP TABLE IF EXISTS recipients;
DROP TABLE IF EXISTS customers;

CREATE TABLE customers (
    id         SERIAL PRIMARY KEY,
    full_name  VARCHAR(100) NOT NULL,
    email      VARCHAR(150) NOT NULL UNIQUE,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE recipients (
    id          SERIAL PRIMARY KEY,
    customer_id INTEGER      NOT NULL REFERENCES customers(id) ON DELETE CASCADE,
    full_name   VARCHAR(100) NOT NULL,
    phone       VARCHAR(30),
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT now()
);

CREATE TABLE transfers (
    id           SERIAL PRIMARY KEY,
    customer_id  INTEGER       NOT NULL REFERENCES customers(id),
    recipient_id INTEGER       NOT NULL REFERENCES recipients(id),
    amount       NUMERIC(12,2) NOT NULL CHECK (amount BETWEEN 10 AND 1000),
    fee          NUMERIC(12,2) NOT NULL CHECK (fee >= 2),
    total        NUMERIC(12,2) NOT NULL,
    status       VARCHAR(10)   NOT NULL DEFAULT 'PENDING'
                 CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED')),
    created_at   TIMESTAMPTZ   NOT NULL DEFAULT now(),
    CHECK (total = amount + fee)
);

CREATE INDEX idx_recipients_customer ON recipients(customer_id);
CREATE INDEX idx_transfers_customer_created ON transfers(customer_id, created_at DESC);
CREATE INDEX idx_transfers_status ON transfers(status);

-- Sample data (fake people only)
INSERT INTO customers (full_name, email) VALUES
    ('Tendai Moyo',    'tendai.moyo@example.com'),
    ('Rudo Chikwanha', 'rudo.chikwanha@example.com'),
    ('Farai Ncube',    'farai.ncube@example.com'),
    ('Nyasha Dube',    'nyasha.dube@example.com');

INSERT INTO recipients (customer_id, full_name, phone) VALUES
    (1, 'Tariro Moyo',     '+263771000001'),
    (1, 'Blessing Moyo',   '+263771000002'),
    (2, 'Chipo Chikwanha', '+263771000003'),
    (3, 'Tapiwa Ncube',    '+263771000004'),
    (3, 'Memory Ncube',    '+263771000005');

INSERT INTO transfers (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  10.00, 2.00,  12.00, 'PAID',      now() - interval '20 days'),
    (1, 1,  50.00, 2.00,  52.00, 'PAID',      now() - interval '5 days'),
    (1, 2, 100.00, 3.00, 103.00, 'PENDING',   now() - interval '3 hours'),
    (1, 2, 250.00, 7.50, 257.50, 'FAILED',    now() - interval '2 days'),
    (2, 3, 500.00, 15.00, 515.00, 'PAID',     now() - interval '1 day'),
    (2, 3,  75.00, 2.25,  77.25, 'PENDING',   now() - interval '30 minutes'),
    (2, 3,  20.00, 2.00,  22.00, 'CANCELLED', now() - interval '10 days'),
    (3, 4, 1000.00, 30.00, 1030.00, 'PAID',   now() - interval '2 hours'),
    (3, 5, 150.00, 4.50, 154.50, 'PENDING',   now() - interval '26 hours'),
    (3, 4,  60.00, 2.00,  62.00, 'PAID',      now() - interval '40 days'),
    (2, 3, 300.00, 9.00, 309.00, 'PAID',      now() - interval '60 days');