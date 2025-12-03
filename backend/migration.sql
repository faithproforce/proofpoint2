-- Migration script to update transactions table for multi-bank support
-- Run this in sqlite3: sqlite3 bank_statements.db < migration.sql

-- 1. Add bank_type column to statements table if it doesn't exist
ALTER TABLE statements ADD COLUMN bank_type TEXT;

-- 2. Create new transactions table with flexible schema
CREATE TABLE IF NOT EXISTS transactions_new (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id TEXT NOT NULL,
    transaction_date TEXT NOT NULL,
    value_date TEXT,
    channel TEXT,
    reference TEXT,
    details TEXT,
    credit REAL DEFAULT 0,
    debit REAL DEFAULT 0,
    balance REAL,
    label TEXT,
    merchant_beneficiary TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES statements(session_id) ON DELETE CASCADE
);

-- 3. Copy existing data from old table to new table
INSERT INTO transactions_new (
    id, session_id, transaction_date, value_date, channel,
    details, credit, debit, balance, label, merchant_beneficiary, created_at
)
SELECT
    id, session_id, transaction_date, value_date, channel,
    details, credit, debit, balance, label, merchant_beneficiary, created_at
FROM transactions;

-- 4. Drop old table
DROP TABLE transactions;

-- 5. Rename new table to original name
ALTER TABLE transactions_new RENAME TO transactions;

-- 6. Recreate indexes
CREATE INDEX idx_transactions_session_id ON transactions(session_id);
CREATE INDEX idx_transactions_date ON transactions(transaction_date);
CREATE INDEX idx_transactions_label ON transactions(label);
CREATE INDEX idx_transactions_merchant ON transactions(merchant_beneficiary);
CREATE INDEX idx_transactions_reference ON transactions(reference);

-- 7. Verify migration
SELECT 'Migration completed successfully!' as status;
SELECT COUNT(*) as total_transactions FROM transactions;
