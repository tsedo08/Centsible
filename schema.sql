-- Creates every table, constraint, and index. Safe to run on an empty database.
CREATE TABLE IF NOT EXISTS users (
  id BIGSERIAL PRIMARY KEY,
  email VARCHAR(255) NOT NULL UNIQUE CHECK (position('@' IN email) > 1),
  password_hash TEXT NOT NULL,
  tz VARCHAR(64) NOT NULL DEFAULT 'Asia/Seoul',
  popup SMALLINT NOT NULL DEFAULT 1 CHECK (popup IN (0, 1))
);
CREATE TABLE IF NOT EXISTS accounts (
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  currency CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  balance DOUBLE PRECISION NOT NULL DEFAULT 0,
  PRIMARY KEY (user_id, currency)
);
CREATE TABLE IF NOT EXISTS transactions (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date DATE NOT NULL,
  type VARCHAR(10) NOT NULL CHECK (type IN ('income', 'expense')),
  currency CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  amount DOUBLE PRECISION NOT NULL CHECK (amount > 0),
  category VARCHAR(40) NOT NULL,
  note VARCHAR(120) NOT NULL DEFAULT '',
  created_at TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'UTC')
);
CREATE INDEX IF NOT EXISTS idx_transactions_user_date ON transactions (user_id, date);
CREATE INDEX IF NOT EXISTS idx_transactions_user_category ON transactions (user_id, category, currency);
CREATE TABLE IF NOT EXISTS budgets (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  month CHAR(7) NOT NULL CHECK (month ~ '^[0-9]{4}-[0-9]{2}$'),
  category VARCHAR(40) NOT NULL,
  currency CHAR(3) NOT NULL CHECK (currency ~ '^[A-Z]{3}$'),
  limit_amount DOUBLE PRECISION NOT NULL CHECK (limit_amount > 0),
  UNIQUE (user_id, month, category, currency)
);
CREATE TABLE IF NOT EXISTS transfers (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  date DATE NOT NULL,
  mnt_amount DOUBLE PRECISION NOT NULL CHECK (mnt_amount > 0),
  rate DOUBLE PRECISION NOT NULL CHECK (rate > 0),
  krw_amount DOUBLE PRECISION NOT NULL CHECK (krw_amount > 0),
  note VARCHAR(120) NOT NULL DEFAULT '',
  created_at TIMESTAMP NOT NULL DEFAULT (now() AT TIME ZONE 'UTC')
);
CREATE TABLE IF NOT EXISTS custom_categories (
  id BIGSERIAL PRIMARY KEY,
  user_id BIGINT NOT NULL REFERENCES users(id) ON DELETE CASCADE,
  name VARCHAR(40) NOT NULL,
  UNIQUE (user_id, name)
);
